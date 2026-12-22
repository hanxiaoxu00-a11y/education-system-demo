# ==================================================================
# services/customer_service_service.py — 课程活动服务
# ==================================================================
# 用途：维护课程、活动、报名人数并支持自然语言查表。
# 难度：⭐⭐⭐⭐⭐（5 星）
# ==================================================================
# 核心概念：
#   - 报名容量、事务、自然语言转 SQL
# 工作原理：
#   1. 常规操作检查关联记录、重复报名和活动人数。
#   2. 问答路径生成 SQL，检查查询类型和目标表后执行。
# ==================================================================

from pathlib import Path

"""客服 Agent 的业务逻辑层（Service）"""
import datetime
import re
from core.transactions import transactional
from dao import customer_service_dao as dao
from core.utils.llm import ask_deepseek

def _parse_time(time_str):
    """把字符串时间转成 datetime 对象"""
    if isinstance(time_str, datetime.datetime):
        return time_str
    text_value = time_str.strip().replace('T', ' ')
    formats = ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d',]
    for fmt in formats:
        try:
            return datetime.datetime.strptime(text_value, fmt)
        except ValueError:
            continue
    raise ValueError('时间格式不正确，请使用 2026-01-01 10:00:00 这种格式')
def _update(db, table, key, body):
    fields = body.model_dump(exclude_unset=True)
    if not fields:
        return None, '没有需要修改的字段'
    if fields.get('start_time') is not None:
        fields['start_time'] = _parse_time(fields['start_time'])
    row = table.update(db, key, fields)
    return (row.to_dict(), 'success') if row is not None else (None, '记录不存在')

def _delete(db, table, key):
    return (True, 'success') if table.delete(db, key) else (False, '记录不存在')

@transactional
def course_project_add(db, body):
    return dao.projects.add(db, **body.model_dump()).to_dict()

@transactional
def course_project_update(db, project_id, body):
    return _update(db, dao.projects, project_id, body)

@transactional
def course_project_delete(db, project_id):
    return _delete(db, dao.projects, project_id)

def course_project_list(db, skip, limit):
    return [row.to_dict() for row in dao.projects.page(db, skip, limit)]

@transactional
def event_lecture_add(db, body):
    """新增活动与讲座"""
    start_time = _parse_time(body.start_time)
    row = dao.events.add(db, event_name=body.event_name, start_time=start_time, event_type=body.event_type,
        location=body.location, max_participants=body.max_participants,
        current_participants=body.current_participants or 0,)
    return row.to_dict()

@transactional
def event_lecture_update(db, event_id, body):
    return _update(db, dao.events, event_id, body)

@transactional
def event_lecture_delete(db, event_id):
    """删除活动与讲座，返回 (是否成功, 提示信息)"""
    # 活动下面还有报名记录时，不允许直接删，避免留下孤儿数据
    count = dao.event_lecture_has_registration(db, event_id)
    if count > 0:
        return False, f'该活动下还有 {count} 条报名记录，请先删除报名记录'
    return _delete(db, dao.events, event_id)

def event_lecture_list(db, skip, limit):
    return [row.to_dict() for row in dao.events.page(db, skip, limit)]

@transactional
def event_registration_add(db, body):
    """新增活动报名"""
    event = dao.events.get(db, body.event_id)
    if event is None:
        raise ValueError('报名失败：活动不存在')
    if event.max_participants is not None and event.current_participants >= event.max_participants:
        raise ValueError('报名失败：该活动报名人数已满')
    row = dao.registrations.add(db, event_id=body.event_id, customer_id_card=body.customer_id_card,
        customer_name=body.customer_name, customer_phone=body.customer_phone, status=body.status or '已报名',)
    dao.events.update(db, body.event_id, {'current_participants': event.current_participants + 1})
    return row.to_dict()

@transactional
def event_registration_add_by_name(db, body):
    """按活动名称报名（供 Dify 等 AI 工作流调用）"""
    keyword = (body.event_name or '').strip()
    if not keyword:
        raise ValueError('报名失败：请提供活动名称')
    event = event_lecture_find_by_name(db, keyword)
    if event is None:
        raise ValueError(f'报名失败：找不到名称为「{keyword}」的活动')
    # 2. 检查是否重复报名（同一个身份证报同一个活动）
    exists = dao.event_registration_check_exists(db, event_id=event.id, customer_id_card=body.customer_id_card)
    if exists:
        raise ValueError(f'您已报名过「{event.event_name}」，无需重复报名')
    if event.max_participants is not None and event.current_participants >= event.max_participants:
        raise ValueError(f'报名失败：「{event.event_name}」名额已满')
    row = dao.registrations.add(db, event_id=event.id, customer_id_card=body.customer_id_card,
        customer_name=body.customer_name, customer_phone=body.customer_phone, status='已报名',)
    dao.events.update(db, event.id, {'current_participants': event.current_participants + 1})
    result = row.to_dict()
    result['event_name'] = event.event_name
    result['event_type'] = event.event_type
    result['start_time'] = (event.start_time.strftime('%Y-%m-%d %H:%M:%S') if event.start_time else None)
    result['location'] = event.location
    result['max_participants'] = event.max_participants
    result['current_participants'] = event.current_participants + 1
    return result

@transactional
def event_registration_update(db, registration_id, body):
    return _update(db, dao.registrations, registration_id, body)

@transactional
def event_registration_delete(db, registration_id):
    """删除活动报名"""
    row = dao.registrations.get(db, registration_id)
    if row is None:
        return False, '记录不存在'
    event_id = row.event_id
    ok = dao.registrations.delete(db, registration_id)
    if not ok:
        return False, '记录不存在'
    event = dao.events.get(db, event_id)
    if event is not None:
        new_count = max(0, event.current_participants - 1)
        dao.events.update(db, event_id, {'current_participants': new_count})
    return True, 'success'

def event_registration_list(db, skip, limit):
    return [row.to_dict() for row in dao.registrations.page(db, skip, limit)]

# 每张表给大模型看的说明，包括表名、字段和筛选规则
TABLE_INFO = {'course_project': {'columns': 'id, project_name, category, description, target_audience, tuition_range',
        'desc': '课程与项目表。category 是类别（学历提升/职业教育/语言培训/背景提升），'
                'target_audience 是适合人群/学历要求/年龄区间，tuition_range 是学费区间',}, 'event_lecture': {
        'columns': 'id, event_name, event_type, start_time, location, max_participants, current_participants',
        'desc': '活动与讲座表。event_type 是类型（线上/线下），start_time 是开始时间，'
                'location 是地点或线上链接，max_participants 是最大报名人数，' 'current_participants 是当前报名人数',}, 'event_registration': {
        'columns': 'id, event_id, customer_id_card, customer_name, customer_phone, status, create_time',
        'desc': '活动报名表。event_id 关联 event_lecture.id，customer_id_card 是客户身份证号，'
                'customer_name 是客户姓名，customer_phone 是客户电话，' 'status 是报名状态（已报名/已签到/已取消），create_time 是报名时间',},}
# 三张表都有逻辑删除字段，查询时必须过滤已删除的数据。
# 提示词里告诉大模型，执行前还会再兜底注入一次（见 _force_exclude_deleted）。
DELETED_FILTER = 'is_deleted = 0'

QUERY_PROMPT = Path(__file__).with_name("customer_query.txt").read_text(encoding="utf8")

def _build_sys_tip(table_name, today):
    """拼出给大模型看的系统提示词"""
    info = TABLE_INFO[table_name]
    return QUERY_PROMPT.format(table_name=table_name, today=today, **info)

def _force_exclude_deleted(sql, table_name):
    """兜底：确保生成的 SQL 一定带 is_deleted = 0 过滤"""
    sql_lower = sql.lower()
    if 'is_deleted' in sql_lower:
        return sql
    limit_pos = sql_lower.find(' limit ')
    head = sql if limit_pos == -1 else sql[:limit_pos]
    tail = '' if limit_pos == -1 else sql[limit_pos:]
    if ' where ' in head.lower():
        new_head = head + ' AND is_deleted = 0'
    else:
        new_head = head + ' WHERE is_deleted = 0'
    return new_head + tail

def _remove_string_literals(sql_upper):
    """把 SQL 里引号中的字符串内容替换成空字符串 ''，"""
    # 去掉单引号包裹的内容（包括转义写法 '' 和 \'）
    sql_upper = re.sub(r"'(?:[^'\\]|\\.|'')*'", "''", sql_upper)
    return re.sub(r'"(?:[^"\\]|\\.)*"', '""', sql_upper)

def _check_sql_safe(sql, table_name):
    """检查大模型生成的 SQL 是否安全"""
    if not sql:
        return False, '没有生成 SQL'
    sql_upper = sql.upper().strip()
    if not sql_upper.startswith('SELECT'):
        return False, '只能执行 SELECT 查询语句'
    # 先把引号里的字符串内容去掉，避免把查询条件里的普通单词当成危险关键字
    check_sql = _remove_string_literals(sql_upper)
    danger_words = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'TRUNCATE',
                    'CREATE', 'REPLACE', 'GRANT', 'REVOKE', 'INTO OUTFILE', 'LOAD_FILE']
    for word in danger_words:
        if re.search(r'(?<![A-Z0-9_])' + word + r'(?![A-Z0-9_])', check_sql):
            return False, f'SQL 中含有不允许的关键字：{word}'
    sql_upper = check_sql
    no_backtick = sql_upper.replace('`', '')
    placeholder = '__TARGET_TABLE__'
    no_backtick = re.sub(r'(?<![A-Z0-9_])' + table_name.upper() + r'(?![A-Z0-9_])', placeholder, no_backtick)
    table_refs = re.findall(r'\b(?:FROM|JOIN|INTO|UPDATE)\s+([A-Z0-9_]+)', no_backtick)
    for ref in table_refs:
        if ref != placeholder:
            return False, f'只能查询 {table_name} 表，SQL 中试图访问其他表：{ref}'
    if placeholder not in no_backtick:
        return False, f'SQL 中必须使用 {table_name} 表'
    return True, ''

def _clean_sql(sql):
    """把大模型返回的 SQL 清理干净：去掉 markdown 代码块、分号、多余空白"""
    sql = sql.strip()
    sql = re.sub(r'^```[a-zA-Z]*\s*', '', sql)
    sql = re.sub(r'\s*```$', '', sql)
    return sql.strip().rstrip(';').strip()

def nl2sql_query(db, table_name, question):
    """自然语言转 SQL 动态查询（三张表通用）"""
    if table_name not in TABLE_INFO:
        raise ValueError(f'不支持的查询表：{table_name}')
    if not question or not question.strip():
        raise ValueError('查询问题不能为空')
    today = datetime.date.today().strftime('%Y-%m-%d')
    sys_tip = _build_sys_tip(table_name, today)
    try:
        response = ask_deepseek(user_question=question, sys_tip=sys_tip)
    except Exception as exc:
        raise RuntimeError(f'调用大模型失败，请检查 .env 里的 DEEPSEEK_KEY 是否填写：{exc}')
    raw_sql = response.choices[0].message.content or ''
    sql = _clean_sql(raw_sql)
    safe, reason = _check_sql_safe(sql, table_name)
    if not safe:
        raise ValueError(f'生成的 SQL 未通过安全校验：{reason}。原始 SQL：{sql}')
    # 3.1 兜底：强制排除已逻辑删除的数据
    sql = _force_exclude_deleted(sql, table_name)
    rows = dao.run_select_sql(db, sql)
    return {'question': question, 'sql': sql, 'rows': rows, 'total': len(rows),}

def event_lecture_find_by_name(db, keyword):
    candidates = dao.matching_events(db, keyword)
    for item in candidates:
        if item.event_name == keyword:
            return item
    if not candidates:
        return None
    for item in candidates:
        if item.max_participants is None:
            return item
        if item.current_participants is not None and item.current_participants < item.max_participants:
            return item
    # 4. 全部满员时，返回最近的（让后续逻辑给出"已满"提示）
    return candidates[0]
