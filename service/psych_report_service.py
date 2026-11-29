"""学生心理健康周报服务（B 阶段：风险维度优先读 emotion_log.risk_dimensions 结构化列）

分工原则：所有数字由 SQL/Python 确定性计算；LLM 只负责
① 风险维度提取——优先读 emotion_log.risk_dimensions 结构化列，仅当该列为空时
   才降级从 emotion_log.remark / psych_alert.trigger_reason 文本提取（兼容历史数据，空数组兜底）、
② 基于统计结果生成 Markdown 洞察（数字只引用输入值，AI 层引用名单时脱敏）。
LLM 不参与任何算术，从机制上规避幻觉。

设计依据：《学生心理健康周报需求分析及概要设计.md》v1.1；接口契约见《跨Agent契约.md》v1.3 §5.4 R3。
"""
import copy
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from dao import report_dao
from utils.llm import ask_deepseek, ask_deepseek_json
from utils.sendmail import send_mail_163

REPORT_TYPE = '心理周报'
PERIOD_TYPE = '周'
RISK_THRESHOLD_SCORE = 60          # 均分低于此值视为潜在风险（概要设计 §4.3）
RISK_DIM_ENUM = ('学业压力', '孤独感', '文化冲突', '睡眠食欲异常', '绝望感', '人际困扰')
EMOTION_TAG_ENUM = ('平稳', '焦虑', '低落', '兴奋')
UNKNOWN = 'unknown'
BATCH_SIZE = 10
REMARK_MAX = 300
EXAM_WINDOW_DAYS = 3               # 考试日前后均分对比窗口（天）

EXTRACT_SYS_TIP = (
    '你是留学生心理关怀数据分析助手。从给定的学生心理对话文本中识别其表达的心理风险维度，'
    '只输出一个 JSON 数组，不要输出任何解释、markdown 或多余文本。\n'
    '每个输入条目输出一个对象，字段如下：\n'
    '- id: 原样返回输入的 id\n'
    '- dims: 命中的风险维度列表，只能从 [学业压力,孤独感,文化冲突,睡眠食欲异常,绝望感,人际困扰] 中取值，可多选；'
    '文本没有体现任何风险维度时返回空数组 []\n'
    '判定口径（只基于文本明确表述，不要推测）：\n'
    '学业压力：考试/成绩/学业/作业/听不懂课/升学/挂科/考不过；\n'
    '孤独感：想家/孤独/一个人/没人说话/没朋友陪伴；\n'
    '文化冲突：语言不通/文化差异/被歧视/融不进/饮食不适/被排挤；\n'
    '睡眠食欲异常：睡不着/失眠/吃不下/没胃口/嗜睡；\n'
    '绝望感：撑不住/不想活/绝望/没意义/活不下去；\n'
    '人际困扰：和同学吵架/被孤立/人际矛盾/和室友冲突。'
)

INSIGHT_SYS_TIP = (
    '你是海外留学机构的心理关怀顾问，面向机构顾问与班主任撰写学生心理健康周报。'
    '只依据输入 JSON 中的数字与维度撰写，禁止编造或心算出输入中不存在的数字；'
    '输入数据不足以支撑某结论时，明确写"数据不足"。\n'
    '输出 Markdown，固定四个小节：\n'
    '## 一、本周整体心理态势（覆盖率、平均情绪分、情绪标签分布）\n'
    '## 二、需关注的风险学生群体（按维度归类说明人数与占比，点出重点关注对象）\n'
    '## 三、情绪波动趋势与考试周节点（结合周期内考试节点解读趋势变化）\n'
    '## 四、个性化疏导方案与社群支持建议（针对风险维度分群体给出，至少 2 条可执行建议）\n'
    '注意：引用学生时用"某同学"或"某班级同学"，不要写出真实姓名。'
)


class LLMUnavailableError(RuntimeError):
    """DEEPSEEK_KEY 未配置或模型调用失败（上层降级处理）"""


class ReportNotFoundError(ValueError):
    """查询的报告不存在（api 层映射为 404）"""


def _is_llm_ready() -> bool:
    from config import settings
    return bool(settings.DEEPSEEK_KEY and settings.DEEPSEEK_URL)


def _validate_period(start, end):
    if start is None or end is None:
        raise ValueError('统计周期无效：period_start 与 period_end 需同时提供')
    if end <= start:
        raise ValueError('统计周期无效：period_end 必须晚于 period_start')
    if (end - start).days > 92:
        raise ValueError('统计周期过长：单次报告最长 92 天')


def _avg(values: list) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def _pct(numerator: int, denominator: int) -> str | None:
    if not denominator:
        return None
    return f'{numerator / denominator * 100:.1f}%'


# ---------------------------------------------------------------- 提取层

def _build_student_texts(logs: list, alerts: list) -> dict:
    """{student_id: 合并文本}；仅保留有非空文本的学生（无文本不调 LLM）"""
    by_student = defaultdict(list)
    for log in logs:
        if log.remark:
            by_student[log.student_id].append(log.remark)
    for alert in alerts:
        if alert.trigger_reason:
            by_student[alert.student_id].append(alert.trigger_reason)
    texts = {}
    for sid, parts in by_student.items():
        text = '；'.join(p for p in parts if p)[:REMARK_MAX]
        if text:
            texts[sid] = text
    return texts


def _extract_dims_for_batch(batch: list[dict]) -> dict:
    """一批学生文本 → {id: [dims]}；解析失败整批落空列表"""
    prompt = json.dumps(batch, ensure_ascii=False)
    try:
        result = ask_deepseek_json(prompt, EXTRACT_SYS_TIP)
    except Exception as exc:
        print(f'[psych-report] 维度提取批失败，降级为空: {exc}')
        return {item['id']: [] for item in batch}
    if not isinstance(result, list):
        return {item['id']: [] for item in batch}
    out = {}
    by_id = {item.get('id'): item for item in result if isinstance(item, dict)}
    for item in batch:
        row = by_id.get(item['id']) or {}
        dims = row.get('dims')
        if not isinstance(dims, list):
            dims = []
        dims = list(dict.fromkeys(d for d in dims if d in RISK_DIM_ENUM))  # 白名单过滤 + 去重
        out[item['id']] = dims
    return out


def _parse_structured_dims(raw) -> list:
    """解析 emotion_log.risk_dimensions 列的 JSON 字符串，白名单过滤；空/失败返回 []"""
    if not raw:
        return []
    try:
        dims = json.loads(raw)
    except (TypeError, ValueError):
        return []
    if not isinstance(dims, list):
        return []
    return [d for d in dims if d in RISK_DIM_ENUM]


def _extract_dimensions(db: Session, logs: list, alerts: list) -> dict:
    """风险维度提取 → {student_id: [dims]}

    B 阶段：优先读 emotion_log.risk_dimensions 结构化列；该列全空的学生才降级
    LLM 从文本（remark/trigger_reason）提取，兼容 B 阶段前的历史数据。
    """
    structured = {}  # sid -> [dims]（同一学生多条记录的维度去重合并）
    for log in logs:
        dims = _parse_structured_dims(log.risk_dimensions)
        if dims:
            bucket = structured.setdefault(log.student_id, [])
            for d in dims:
                if d not in bucket:
                    bucket.append(d)

    # 需要降级 LLM 的学生：日志/预警里出现但没拿到任何结构化维度
    log_students = {log.student_id for log in logs}
    alert_students = {a.student_id for a in alerts}
    need_fallback = (log_students | alert_students) - set(structured)

    extracted = dict(structured)
    if need_fallback:
        fb_logs = [l for l in logs if l.student_id in need_fallback]
        fb_alerts = [a for a in alerts if a.student_id in need_fallback]
        texts = _build_student_texts(fb_logs, fb_alerts)
        items = [{'id': sid, 'text': text} for sid, text in texts.items()]
        for i in range(0, len(items), BATCH_SIZE):
            extracted.update(_extract_dims_for_batch(items[i:i + BATCH_SIZE]))
        for sid in need_fallback:
            extracted.setdefault(sid, [])
    return extracted


# ---------------------------------------------------------------- 聚合层

def _tag_distribution(logs: list) -> dict:
    counter = Counter(log.emotion_tag for log in logs)
    counts = {tag: counter.get(tag, 0) for tag in EMOTION_TAG_ENUM}
    counts['其他'] = sum(n for tag, n in counter.items() if tag not in EMOTION_TAG_ENUM)
    return counts


def _dim_distribution(extracted: dict) -> dict:
    counter = Counter()
    for dims in extracted.values():
        for d in dims:
            counter[d] += 1
    counts = {dim: counter.get(dim, 0) for dim in RISK_DIM_ENUM}
    counts['未识别'] = sum(1 for dims in extracted.values() if not dims)
    return counts


def _dim_person_times(logs: list, extracted: dict) -> dict:
    """维度人次：命中该维度的学生在本周的记录条数之和（与按学生去重的维度分布互补）"""
    counter = {dim: 0 for dim in RISK_DIM_ENUM}
    for log in logs:
        for dim in extracted.get(log.student_id, []):
            counter[dim] += 1
    return counter


def _daily_trend(logs: list) -> list:
    by_day = defaultdict(list)
    for log in logs:
        by_day[str(log.log_date)].append(log.emotion_score)
    return [{'date': d, 'score': round(sum(v) / len(v), 1)} for d, v in sorted(by_day.items())]


def _trend_label(logs: list) -> str | None:
    """周内趋势：按日均分首末比较（先按日聚合，避免同日多轮记录抖动）"""
    daily = _daily_trend(logs)
    if len(daily) < 2:
        return None
    first, last = daily[0]['score'], daily[-1]['score']
    return '下行' if last < first else ('上行' if last > first else '平稳')


def _exam_comparisons(logs: list, nodes: list) -> list:
    """考试日前后均分对比：节点日期前/后 EXAM_WINDOW_DAYS 天（不含节点当天）"""
    out = []
    for node in nodes:
        if node.node_time is None:
            continue
        day = node.node_time.date()
        before = [l.emotion_score for l in logs if 0 < (day - l.log_date).days <= EXAM_WINDOW_DAYS]
        after = [l.emotion_score for l in logs if 0 < (l.log_date - day).days <= EXAM_WINDOW_DAYS]
        before_avg, after_avg = _avg(before), _avg(after)
        out.append({
            'type': node.node_type,
            'title': node.title,
            'node_time': day.strftime('%Y-%m-%d'),
            'before_avg': before_avg,
            'before_count': len(before),
            'after_avg': after_avg,
            'after_count': len(after),
            'diff': (round(after_avg - before_avg, 1)
                     if before_avg is not None and after_avg is not None else None),
        })
    return out


def _risk_level_distribution(logs: list) -> dict:
    """本周对话流水按风险等级计数（高/中/低），来自 emotion_log.risk_level 结构化列；
    未评估出等级的记录（risk_level 为空）如实不统计。"""
    counter = Counter(log.risk_level for log in logs if log.risk_level)
    return {'高': counter.get('高', 0), '中': counter.get('中', 0), '低': counter.get('低', 0)}


def _build_risk_list(db, logs, alerts, extracted, student_map, headteacher_map, top_n) -> list:
    """潜在风险学生名单（概要设计 §4.3 阈值：命中维度 或 均分<60 或 有中危及以上预警）"""
    logs_by_student = defaultdict(list)
    for log in logs:
        logs_by_student[log.student_id].append(log)
    avg_by_student = {sid: _avg([l.emotion_score for l in rows])
                      for sid, rows in logs_by_student.items()}

    alert_level_rank = {'高': 3, '中': 2, '低': 1}
    alert_by_student = {}
    for alert in alerts:
        cur = alert_by_student.get(alert.student_id)
        if cur is None or alert_level_rank.get(alert.risk_level, 0) > alert_level_rank.get(cur.risk_level, 0):
            alert_by_student[alert.student_id] = alert
    # 跟进老师：该生最近一条高危预警的 teacher_id，无则班级班主任（概要设计 §4.3）
    high_alert_by_student = {}
    for alert in alerts:  # DAO 按 create_time 升序，覆盖后即最近一条
        if alert.risk_level == '高':
            high_alert_by_student[alert.student_id] = alert
    # 对话流水的最高风险等级（B 阶段结构化列，覆盖中/低危，不再只依赖 psych_alert）
    log_level_by_student = {}
    for log in logs:
        if log.risk_level:
            cur = log_level_by_student.get(log.student_id)
            if cur is None or alert_level_rank.get(log.risk_level, 0) > alert_level_rank.get(cur, 0):
                log_level_by_student[log.student_id] = log.risk_level

    candidates = set(logs_by_student) | set(extracted) | set(alert_by_student)
    rows = []
    for sid in candidates:
        dims = extracted.get(sid, [])
        avg = avg_by_student.get(sid)
        alert = alert_by_student.get(sid)
        alert_level = alert.risk_level if alert else None
        log_level = log_level_by_student.get(sid)
        # 最高预警等级 = 预警单与对话流水中的较高者
        highest_level = max((lvl for lvl in (alert_level, log_level) if lvl),
                            key=lambda lvl: alert_level_rank.get(lvl, 0), default=None)
        has_mid_or_high = alert_level_rank.get(highest_level, 0) >= 2
        if not (dims or (avg is not None and avg < RISK_THRESHOLD_SCORE) or has_mid_or_high):
            continue
        student = student_map.get(sid)
        class_name = student.department if student else None
        high_alert = high_alert_by_student.get(sid)
        teacher_id = ((high_alert.teacher_id if high_alert else None)
                      or headteacher_map.get(class_name))
        teacher_name = report_dao.get_user_name(db, teacher_id)
        trend = _trend_label(logs_by_student.get(sid, []))
        rows.append({
            'student_id': sid,
            '姓名': student.real_name if student else f'学生{sid}',
            '班级': class_name,
            '命中维度': dims,
            '本周均分': avg,
            '趋势': trend,
            '最高预警等级': highest_level,
            '跟进老师': teacher_name,
        })
    rows.sort(key=lambda r: (
        r['本周均分'] if r['本周均分'] is not None else 999,
        -len(r['命中维度']),
    ))
    return rows[:top_n]


# ---------------------------------------------------------------- AI 层

AI_RISK_LIST_FIELDS = ('班级', '命中维度', '本周均分', '趋势', '最高预警等级')
AI_NODE_FIELDS = ('type', 'title', 'course', 'node_time')


def _sanitize_for_ai(metrics: dict) -> dict:
    """AI 洞察层脱敏（概要设计 §6.4）：名单只保留 序号/班级/维度/均分/趋势，
    去掉姓名、student_id、跟进老师；周期节点去掉学生姓名与 student_id。"""
    data = copy.deepcopy(metrics)
    data['风险学生名单'] = [
        {'序号': idx, **{k: item.get(k) for k in AI_RISK_LIST_FIELDS}}
        for idx, item in enumerate(data.get('风险学生名单', []), 1)
    ]
    trend = data.get('趋势')
    if isinstance(trend, dict) and isinstance(trend.get('周期节点'), list):
        trend['周期节点'] = [
            {k: node.get(k) for k in AI_NODE_FIELDS} for node in trend['周期节点']
        ]
    return data


def _ai_insight(metrics: dict) -> str:
    if not _is_llm_ready():
        raise LLMUnavailableError('DEEPSEEK_KEY 未配置')
    payload = _sanitize_for_ai(metrics)
    try:
        response = ask_deepseek(json.dumps(payload, ensure_ascii=False), INSIGHT_SYS_TIP)
        summary = (response.choices[0].message.content or '').strip()
        if not summary:
            raise LLMUnavailableError('模型返回空内容')
        return summary
    except LLMUnavailableError:
        raise
    except Exception as exc:
        raise LLMUnavailableError(f'模型调用失败: {exc}') from exc


# ---------------------------------------------------------------- 主流程

def generate_psych_weekly_report(db: Session, body) -> dict:
    """生成（或返回缓存的）学生心理健康周报"""
    start, end = body.period_start, body.period_end
    _validate_period(start, end)

    if not body.regenerate:
        cached = report_dao.get_report(db, REPORT_TYPE, start, end)
        if cached is not None:
            data = _report_response(cached, cached=True)
            _notify(body.notify_emails, data)  # 缓存命中同样补发通知
            return {'message': 'success', 'data': data}

    metrics = _compute_metrics(db, start, end, body.top_n)
    try:
        ai_summary = _ai_insight(metrics)
    except LLMUnavailableError as exc:
        ai_summary = f'> AI 分析生成失败：{exc}\n> 以下为确定性统计结果，可先按数字决策。\n'

    metrics_json = json.dumps(metrics, ensure_ascii=False)
    now = datetime.now()
    row = report_dao.upsert_report(db, REPORT_TYPE, PERIOD_TYPE, start, end,
                                   metrics_json, ai_summary, body.creator_id, now)
    db.commit()

    data = _report_response(row, cached=False)
    _notify(body.notify_emails, data)
    return {'message': 'success', 'data': data}


def _compute_metrics(db: Session, start: date, end: date, top_n: int) -> dict:
    """确定性统计层（SQL/Python，不经 LLM）"""
    active_ids = report_dao.list_active_student_ids(db)
    active_students = len(active_ids)
    # 只统计在册学生，避免历史流水含非在册学生时覆盖率 > 100%
    logs = [l for l in report_dao.list_emotion_logs(db, start, end) if l.student_id in active_ids]
    alerts = [a for a in report_dao.list_alerts(db, start, end) if a.student_id in active_ids]
    nodes = [n for n in report_dao.list_academic_nodes(db, start, end) if n.student_id in active_ids]

    recorded_ids = {log.student_id for log in logs}
    recorded_count = len(recorded_ids)
    avg_score = _avg([log.emotion_score for log in logs])

    # 上周同口径均分（趋势对比，回看长度 = 本周期长度）
    span = max((end - start).days, 1)
    prev_start, prev_end = start - timedelta(days=span), start
    prev_logs = [l for l in report_dao.list_emotion_logs(db, prev_start, prev_end)
                 if l.student_id in active_ids]
    prev_avg = _avg([log.emotion_score for log in prev_logs])

    # 学生信息 + 班主任映射（名单关联用）
    student_ids = recorded_ids | {a.student_id for a in alerts}
    students = report_dao.list_students_by_ids(db, list(student_ids))
    student_map = {s.id: s for s in students}
    headteacher_map = report_dao.list_headteacher_map(db)

    # 提取层（风险维度）
    extracted = _extract_dimensions(db, logs, alerts)

    # 聚合层
    risk_list = _build_risk_list(db, logs, alerts, extracted, student_map, headteacher_map, top_n)

    return {
        '周期': {'period_start': str(start), 'period_end': str(end)},
        '整体态势': {
            '在册学生数': active_students,
            '本周有记录': recorded_count,
            '覆盖率': _pct(recorded_count, active_students),
            '记录人次': len(logs),
            '平均情绪分': avg_score,
            '较上周均分变化': (round(avg_score - prev_avg, 1)
                              if avg_score is not None and prev_avg is not None else None),
            '标签分布': _tag_distribution(logs),
        },
        '风险分布': _risk_level_distribution(logs),
        '风险维度分布': _dim_distribution(extracted),
        '风险维度人次分布': _dim_person_times(logs, extracted),
        '口径说明': {
            '风险分布': '记录人次（emotion_log.risk_level，未评估等级不计）',
            '风险维度分布': '学生数（按学生去重）',
            '风险维度人次分布': '记录人次（命中该维度学生的记录条数）',
            '风险学生名单': '学生数（按学生去重）',
        },
        '风险学生名单': risk_list,
        '趋势': {
            '按日均分': _daily_trend(logs),
            '上周均分': prev_avg,
            '周期节点': [
                {'type': n.node_type, 'title': n.title, 'course': n.course_name,
                 'node_time': n.node_time.strftime('%Y-%m-%d %H:%M') if n.node_time else None}
                for n in nodes
            ],
            '考试前后均值对比': _exam_comparisons(logs, nodes),
        },
    }


def _report_response(row, cached: bool) -> dict:
    return {
        'id': row.id,
        'report_type': row.report_type,
        'period_type': row.period_type,
        'period_start': str(row.period_start),
        'period_end': str(row.period_end),
        'metrics': json.loads(row.metrics_json) if row.metrics_json else {},
        'ai_summary': row.ai_summary or '',
        'cached': cached,
        'create_time': row.create_time.strftime('%Y-%m-%d %H:%M:%S') if row.create_time else None,
    }


def _metrics_digest(metrics: dict) -> str:
    """邮件用确定性统计摘要（AI 失败时收件人也能看到核心数字）"""
    overall = metrics.get('整体态势') or {}
    return '\n'.join([
        f"在册学生数：{overall.get('在册学生数')}；本周有记录：{overall.get('本周有记录')}；"
        f"覆盖率：{overall.get('覆盖率')}",
        f"记录人次：{overall.get('记录人次')}；平均情绪分：{overall.get('平均情绪分')}；"
        f"较上周变化：{overall.get('较上周均分变化')}",
        f"风险分布（人次）：{metrics.get('风险分布')}",
        f"风险维度分布（学生数）：{metrics.get('风险维度分布')}",
        f"风险学生名单：{len(metrics.get('风险学生名单') or [])} 人",
    ])


def _notify(emails: list[str], data: dict):
    """可选：推送报告正文到顾问/老师邮箱；失败不影响返回"""
    if not emails:
        return
    text = (f"学生心理健康周报（{data['period_start']} ~ {data['period_end']}）\n\n"
            f"{_metrics_digest(data.get('metrics') or {})}\n\n"
            f"{data['ai_summary']}")
    for email in emails:
        try:
            send_mail_163(text, email,
                          subject=f"学生心理健康周报 {data['period_start']}~{data['period_end']}")
        except Exception as exc:
            print(f'[psych-report] 报告邮件发送失败 {email}: {exc}')
