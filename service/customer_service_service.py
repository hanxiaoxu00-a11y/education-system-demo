# -*- coding: utf-8 -*-
"""
客服 Agent 的业务逻辑层（Service）

负责：
    1. 参数处理和业务规则校验
    2. 调用 dao 操作数据库
    3. 自然语言转 SQL（NL2SQL）的提示词、调用大模型、SQL 安全校验

三张表：
    course_project      课程与项目表
    event_lecture       活动与讲座表
    event_registration  活动报名表
"""
import datetime
import re

from dao import customer_service_dao as dao
from utils.llm import ask_deepseek


# ============================================================
# 公共小工具
# ============================================================
def _parse_time(time_str):
    """
    把字符串时间转成 datetime 对象
    支持 2026-01-01 10:00:00 和 2026-01-01T10:00:00 两种写法
    """
    if isinstance(time_str, datetime.datetime):
        return time_str

    text_value = time_str.strip().replace('T', ' ')
    # 尝试几种常见格式
    formats = [
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%d %H:%M',
        '%Y-%m-%d',
    ]
    for fmt in formats:
        try:
            return datetime.datetime.strptime(text_value, fmt)
        except ValueError:
            continue
    raise ValueError('时间格式不正确，请使用 2026-01-01 10:00:00 这种格式')


# ============================================================
# 1. 课程与项目表 course_project
# ============================================================
def course_project_add(db, body):
    """新增课程与项目"""
    row = dao.course_project_add(
        db,
        project_name=body.project_name,
        category=body.category,
        description=body.description,
        target_audience=body.target_audience,
        tuition_range=body.tuition_range,
    )
    return row.to_dict()


def course_project_update(db, project_id, body):
    """修改课程与项目，返回 (结果, 提示信息)"""
    # 只把用户真正传了的字段拿去修改
    update_dict = body.model_dump(exclude_unset=True)
    if not update_dict:
        return None, '没有需要修改的字段'

    row = dao.course_project_update(db, project_id, update_dict)
    if row is None:
        return None, '记录不存在'
    return row.to_dict(), 'success'


def course_project_delete(db, project_id):
    """删除课程与项目，返回 (是否成功, 提示信息)"""
    ok = dao.course_project_delete(db, project_id)
    if not ok:
        return False, '记录不存在'
    return True, 'success'


def course_project_list(db, skip, limit):
    """分页查询课程与项目"""
    rows = dao.course_project_list(db, skip, limit)
    return [row.to_dict() for row in rows]


# ============================================================
# 2. 活动与讲座表 event_lecture
# ============================================================
def event_lecture_add(db, body):
    """新增活动与讲座"""
    start_time = _parse_time(body.start_time)
    row = dao.event_lecture_add(
        db,
        event_name=body.event_name,
        start_time=start_time,
        event_type=body.event_type,
        location=body.location,
        max_participants=body.max_participants,
        current_participants=body.current_participants or 0,
    )
    return row.to_dict()


def event_lecture_update(db, event_id, body):
    """修改活动与讲座，返回 (结果, 提示信息)"""
    update_dict = body.model_dump(exclude_unset=True)
    if not update_dict:
        return None, '没有需要修改的字段'

    # 如果改了开始时间，先把字符串转成 datetime
    if update_dict.get('start_time') is not None:
        update_dict['start_time'] = _parse_time(update_dict['start_time'])

    row = dao.event_lecture_update(db, event_id, update_dict)
    if row is None:
        return None, '记录不存在'
    return row.to_dict(), 'success'


def event_lecture_delete(db, event_id):
    """删除活动与讲座，返回 (是否成功, 提示信息)"""
    # 活动下面还有报名记录时，不允许直接删，避免留下孤儿数据
    count = dao.event_lecture_has_registration(db, event_id)
    if count > 0:
        return False, f'该活动下还有 {count} 条报名记录，请先删除报名记录'

    ok = dao.event_lecture_delete(db, event_id)
    if not ok:
        return False, '记录不存在'
    return True, 'success'


def event_lecture_list(db, skip, limit):
    """分页查询活动与讲座"""
    rows = dao.event_lecture_list(db, skip, limit)
    return [row.to_dict() for row in rows]


# ============================================================
# 3. 活动报名表 event_registration
# ============================================================
def event_registration_add(db, body):
    """
    新增活动报名
    报名成功后，把对应活动的当前报名人数 +1
    """
    # 先检查活动是否存在
    event = dao.event_lecture_get_by_id(db, body.event_id)
    if event is None:
        raise ValueError('报名失败：活动不存在')

    # 检查人数是否已满
    if event.max_participants is not None and event.current_participants >= event.max_participants:
        raise ValueError('报名失败：该活动报名人数已满')

    row = dao.event_registration_add(
        db,
        event_id=body.event_id,
        customer_id_card=body.customer_id_card,
        customer_name=body.customer_name,
        customer_phone=body.customer_phone,
        status=body.status or '已报名',
    )

    # 报名人数 +1
    dao.event_lecture_update(db, body.event_id, {'current_participants': event.current_participants + 1})

    return row.to_dict()


def event_registration_add_by_name(db, body):
    """
    按活动名称报名（供 Dify 等 AI 工作流调用）

    业务逻辑：
        1. 用活动名称模糊匹配 event_lecture 表
        2. 匹配到多条时，优先选未满员的、时间最近的
        3. 检查是否重复报名（同一身份证 + 同一活动）
        4. 复用已有的人数检查与写入逻辑

    返回：报名记录的字典，并在其中附带活动名称便于前端展示
    """
    # 1. 按名称模糊匹配活动
    keyword = (body.event_name or '').strip()
    if not keyword:
        raise ValueError('报名失败：请提供活动名称')

    event = dao.event_lecture_find_by_name(db, keyword)
    if event is None:
        raise ValueError(f'报名失败：找不到名称为「{keyword}」的活动')

    # 2. 检查是否重复报名（同一个身份证报同一个活动）
    exists = dao.event_registration_check_exists(
        db, event_id=event.id, customer_id_card=body.customer_id_card
    )
    if exists:
        raise ValueError(f'您已报名过「{event.event_name}」，无需重复报名')

    # 3. 检查人数是否已满
    if event.max_participants is not None and event.current_participants >= event.max_participants:
        raise ValueError(f'报名失败：「{event.event_name}」名额已满')

    # 4. 写入报名记录
    row = dao.event_registration_add(
        db,
        event_id=event.id,
        customer_id_card=body.customer_id_card,
        customer_name=body.customer_name,
        customer_phone=body.customer_phone,
        status='已报名',
    )

    # 5. 活动报名人数 +1
    dao.event_lecture_update(db, event.id, {
        'current_participants': event.current_participants + 1
    })

    # 6. 返回结果，附带活动信息
    result = row.to_dict()
    result['event_name'] = event.event_name
    result['event_type'] = event.event_type
    result['start_time'] = (event.start_time.strftime('%Y-%m-%d %H:%M:%S')
                            if event.start_time else None)
    result['location'] = event.location
    result['max_participants'] = event.max_participants
    result['current_participants'] = event.current_participants + 1
    return result


def event_registration_update(db, registration_id, body):
    """修改活动报名，返回 (结果, 提示信息)"""
    update_dict = body.model_dump(exclude_unset=True)
    if not update_dict:
        return None, '没有需要修改的字段'

    row = dao.event_registration_update(db, registration_id, update_dict)
    if row is None:
        return None, '记录不存在'
    return row.to_dict(), 'success'


def event_registration_delete(db, registration_id):
    """
    删除活动报名
    删除成功后，把对应活动的当前报名人数 -1
    """
    # 先查出这条报名的信息，记下活动 id
    row = dao.event_registration_get_by_id(db, registration_id)
    if row is None:
        return False, '记录不存在'

    event_id = row.event_id
    ok = dao.event_registration_delete(db, registration_id)
    if not ok:
        return False, '记录不存在'

    # 报名人数 -1，最小不能小于 0
    event = dao.event_lecture_get_by_id(db, event_id)
    if event is not None:
        new_count = event.current_participants - 1
        if new_count < 0:
            new_count = 0
        dao.event_lecture_update(db, event_id, {'current_participants': new_count})

    return True, 'success'


def event_registration_list(db, skip, limit):
    """分页查询活动报名"""
    rows = dao.event_registration_list(db, skip, limit)
    return [row.to_dict() for row in rows]


# ============================================================
# 4. 自然语言转 SQL（NL2SQL）动态查询
# ============================================================
# 每张表给大模型看的说明，包括表名、字段和筛选规则
TABLE_INFO = {
    'course_project': {
        'columns': 'id, project_name, category, description, target_audience, tuition_range',
        'desc': '课程与项目表。category 是类别（学历提升/职业教育/语言培训/背景提升），'
                'target_audience 是适合人群/学历要求/年龄区间，tuition_range 是学费区间',
    },
    'event_lecture': {
        'columns': 'id, event_name, event_type, start_time, location, max_participants, current_participants',
        'desc': '活动与讲座表。event_type 是类型（线上/线下），start_time 是开始时间，'
                'location 是地点或线上链接，max_participants 是最大报名人数，'
                'current_participants 是当前报名人数',
    },
    'event_registration': {
        'columns': 'id, event_id, customer_id_card, customer_name, customer_phone, status, create_time',
        'desc': '活动报名表。event_id 关联 event_lecture.id，customer_id_card 是客户身份证号，'
                'customer_name 是客户姓名，customer_phone 是客户电话，'
                'status 是报名状态（已报名/已签到/已取消），create_time 是报名时间',
    },
}

# 三张表都有逻辑删除字段，查询时必须过滤已删除的数据。
# 提示词里告诉大模型，执行前还会再兜底注入一次（见 _force_exclude_deleted）。
DELETED_FILTER = 'is_deleted = 0'


def _build_sys_tip(table_name, today):
    """
    拼出给大模型看的系统提示词
    告诉它：有哪些字段、只能写 SELECT、要用 MySQL 语法
    """
    info = TABLE_INFO[table_name]
    return f"""你是一个 MySQL 查询语句生成助手。请根据用户的自然语言问题，生成一条查询 SQL。

【必须严格遵守的规则】
1. 只能查询表 `{table_name}`，表结构如下：
   字段：{info['columns']}
   说明：{info['desc']}
2. 只能生成 SELECT 查询语句，绝对不能生成 INSERT、UPDATE、DELETE、DROP、ALTER、TRUNCATE 等修改数据的语句。
3. 只能写一条 SQL，不要写分号结尾，不要写注释，不要用 markdown 代码块包裹。
4. 数据库是 MySQL，今天是 {today}。
5. 用户问"最近""近期"时，请以今天为基准，用 start_time/create_time 做时间过滤，例如 >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)。
6. 【必加条件】表里有一个隐藏字段 is_deleted（0=正常，1=已删除）。
   你的 SQL 必须在 WHERE 里包含 `is_deleted = 0`，只查未删除的数据。
   如果已经有其他 WHERE 条件，用 AND 连接，例如：
   SELECT {info['columns']} FROM {table_name} WHERE category = '语言培训' AND is_deleted = 0 LIMIT 5
7. 如果不确定用户想查什么，就返回简单的全量查询，例如：
   SELECT {info['columns']} FROM {table_name} WHERE is_deleted = 0 LIMIT 5
8. 直接输出 SQL 本身，不要输出任何解释文字。
"""


def _force_exclude_deleted(sql, table_name):
    """
    兜底：确保生成的 SQL 一定带 is_deleted = 0 过滤

    大模型可能忘记写这个条件，这里做一层强制补偿：
        - 如果 SQL 里已经有 is_deleted 条件，原样返回
        - 如果有 WHERE，用 AND 追加
        - 如果没有 WHERE，插入一个 WHERE is_deleted = 0
    """
    sql_lower = sql.lower()
    if 'is_deleted' in sql_lower:
        # 模型已经写了，不再处理
        return sql

    # 找到 LIMIT 的位置（如果有），在它前面插入条件
    limit_pos = sql_lower.find(' limit ')
    head = sql if limit_pos == -1 else sql[:limit_pos]
    tail = '' if limit_pos == -1 else sql[limit_pos:]

    if ' where ' in head.lower():
        # 已有 WHERE，用 AND 追加
        new_head = head + ' AND is_deleted = 0'
    else:
        # 没有 WHERE，加一个
        new_head = head + ' WHERE is_deleted = 0'

    return new_head + tail


def _remove_string_literals(sql_upper):
    """
    把 SQL 里引号中的字符串内容替换成空字符串 ''，
    这样校验危险关键字时就不会误伤
    description LIKE '%update%' 这种正常的查询条件。

    例如：WHERE NAME = 'DROP' 会变成 WHERE NAME = ''
    """
    # 去掉单引号包裹的内容（包括转义写法 '' 和 \'）
    sql_upper = re.sub(r"'(?:[^'\\]|\\.|'')*'", "''", sql_upper)
    # 去掉双引号包裹的内容
    sql_upper = re.sub(r'"(?:[^"\\]|\\.)*"', '""', sql_upper)
    return sql_upper


def _check_sql_safe(sql, table_name):
    """
    检查大模型生成的 SQL 是否安全

    返回 (是否安全, 原因)
    只允许查指定那张表的 SELECT 语句
    """
    if not sql:
        return False, '没有生成 SQL'

    sql_upper = sql.upper().strip()

    # 必须是以 SELECT 开头
    if not sql_upper.startswith('SELECT'):
        return False, '只能执行 SELECT 查询语句'

    # 先把引号里的字符串内容去掉，避免把查询条件里的普通单词当成危险关键字
    check_sql = _remove_string_literals(sql_upper)

    # 不能出现修改数据的危险关键字
    # 注意：这里查的是"去掉字符串内容后"的 SQL，
    # 并且要求关键字前后不是字母数字，避免误伤 updated_at 这种字段名
    danger_words = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'TRUNCATE',
                    'CREATE', 'REPLACE', 'GRANT', 'REVOKE', 'INTO OUTFILE', 'LOAD_FILE']
    for word in danger_words:
        if re.search(r'(?<![A-Z0-9_])' + word + r'(?![A-Z0-9_])', check_sql):
            return False, f'SQL 中含有不允许的关键字：{word}'

    # 用同一份处理过的 SQL 继续检查表名，同样避免误伤
    sql_upper = check_sql

    # ---- 只能查这一张表（白名单方式）----
    # 做法：把 SQL 里所有 `反引号标识符` 都去掉，再把合法的那张表名也替换掉，
    # 如果还有别的名字出现在 FROM / JOIN / INTO / UPDATE 后面，说明想查别的表，直接拦截。
    # 这样数据库里任何其他表（sys_user、crm_lead 等）都查不到，比黑名单安全得多。

    # 1. 去掉反引号（`course_project` -> course_project），方便统一判断
    no_backtick = sql_upper.replace('`', '')

    # 2. 把合法的目标表名先替换成占位符，避免下面误判
    placeholder = '__TARGET_TABLE__'
    no_backtick = re.sub(r'(?<![A-Z0-9_])' + table_name.upper() + r'(?![A-Z0-9_])',
                         placeholder, no_backtick)

    # 3. 检查 FROM / JOIN / INTO / UPDATE 后面紧跟的名字
    #    只允许出现占位符，或者子查询的 "("
    table_refs = re.findall(
        r'\b(?:FROM|JOIN|INTO|UPDATE)\s+([A-Z0-9_]+)',
        no_backtick
    )
    for ref in table_refs:
        if ref != placeholder:
            return False, f'只能查询 {table_name} 表，SQL 中试图访问其他表：{ref}'

    # 4. 保证查询的确实是目标表（SQL 里必须出现过目标表名）
    if placeholder not in no_backtick:
        return False, f'SQL 中必须使用 {table_name} 表'

    return True, ''


def _clean_sql(sql):
    """把大模型返回的 SQL 清理干净：去掉 markdown 代码块、分号、多余空白"""
    sql = sql.strip()
    # 去掉 ```sql ... ``` 或 ``` ... ```
    sql = re.sub(r'^```[a-zA-Z]*\s*', '', sql)
    sql = re.sub(r'\s*```$', '', sql)
    # 去掉结尾分号
    sql = sql.strip().rstrip(';').strip()
    return sql


def nl2sql_query(db, table_name, question):
    """
    自然语言转 SQL 动态查询（三张表通用）

    步骤：
        1. 拼提示词
        2. 调用 DeepSeek 生成 SQL
        3. 校验 SQL 是否安全
        4. 执行 SQL 并把结果返回
    """
    if table_name not in TABLE_INFO:
        raise ValueError(f'不支持的查询表：{table_name}')

    if not question or not question.strip():
        raise ValueError('查询问题不能为空')

    # 今天日期给大模型做时间参考
    today = datetime.date.today().strftime('%Y-%m-%d')

    # 1. 拼提示词
    sys_tip = _build_sys_tip(table_name, today)

    # 2. 调大模型
    try:
        response = ask_deepseek(user_question=question, sys_tip=sys_tip)
    except Exception as exc:
        # 常见原因：.env 里没填 DEEPSEEK_KEY，或者网络不通
        raise RuntimeError(f'调用大模型失败，请检查 .env 里的 DEEPSEEK_KEY 是否填写：{exc}')

    raw_sql = response.choices[0].message.content or ''

    # 3. 清理并校验 SQL
    sql = _clean_sql(raw_sql)
    safe, reason = _check_sql_safe(sql, table_name)
    if not safe:
        raise ValueError(f'生成的 SQL 未通过安全校验：{reason}。原始 SQL：{sql}')

    # 3.1 兜底：强制排除已逻辑删除的数据
    #     大模型有时会忘记写 is_deleted = 0，这里再补一层
    sql = _force_exclude_deleted(sql, table_name)

    # 4. 执行查询
    rows = dao.run_select_sql(db, sql)

    return {
        'question': question,
        'sql': sql,
        'rows': rows,
        'total': len(rows),
    }
