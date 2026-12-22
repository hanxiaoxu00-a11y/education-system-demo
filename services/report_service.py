# ==================================================================
# services/report_service.py — 经营与汇总报告
# ==================================================================
# 用途：生成经营分析、日报汇总和投诉周报，查询历史报告。
# 难度：⭐⭐⭐⭐⭐（5 星）
# ==================================================================
# 核心概念：
#   - 周期复用、统计聚合、模型分析
# 工作原理：
#   1. 校验周期并按类型检查是否已有可复用报告。
#   2. 调用对应统计或模型分析流程，保存结果并组织返回值。
# ==================================================================

"""全域客户经营分析报告服务"""
import json
from services.reports import prompt, _report_response, LLMUnavailableError, ReportNotFoundError, _is_llm_ready, _pct
from collections import Counter
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from dao import report_dao
from services.reports.daily_summary import build_summary_metrics
from services.reports.weekly_feedback import build_weekly_metrics
from core.utils.llm import ask_deepseek, ask_deepseek_json
from core.utils.sendmail import send_mail_163
REPORT_TYPE = '全域经营'
REPORT_TYPE_CHOICES = ('全域经营', '心理周报', '日报汇总_日', '日报汇总_周', '投诉周报')
BASIC_REPORT_TYPES = {'日报汇总_日': '日', '日报汇总_周': '周', '投诉周报': '周'}
# 提取维度枚举白名单（概要设计 6.2）；不在白名单一律落 unknown，聚合时计入"未填写"
COUNTRY_ENUM = ('美国', '英国', '澳洲', '加拿大', '德国', '香港', '日本', '新加坡', '欧洲其他')
DEGREE_ENUM = ('高中', '本科', '硕士', '博士')
LOST_REASON_ENUM = ('价格因素', '服务不满', '自行办理', '其他')
UNKNOWN = 'unknown'
# 批量提取：每批线索数与文本截断上限
BATCH_SIZE = 10
BACKGROUND_MAX = 500
FOLLOW_UP_MAX = 1000
EXTRACT_SYS_TIP = prompt("report_extract.txt")
INSIGHT_SYS_TIP = prompt("report_insight.txt")

def _validate_period(start: date, end: date):
    if end <= start:
        raise ValueError('统计周期无效：period_end 必须晚于 period_start')
    if (end - start).days > 92:
        raise ValueError('统计周期过长：单次报告最长 92 天')

def _avg_deal_days(leads: list) -> float | None:
    """平均转化周期（天）：已签约线索 update_time - create_time（近似口径，见设计 6.1）"""
    days = [(lead.update_time - lead.create_time).total_seconds() / 86400
        for lead in leads if lead.status == '已签约' and lead.create_time and lead.update_time]
    return round(sum(days) / len(days), 1) if days else None

def _unknown_row(item: dict) -> dict:
    """单条提取失败/缺字段时的 unknown 兜底"""
    return {'id': item['id'], 'intended_country': UNKNOWN, 'target_degree': UNKNOWN,
            'lost_reason': UNKNOWN, 'source_channel': UNKNOWN,
            'profile_digest': (item.get('background_info') or '')[:50]}

def _extract_batch(batch: list[dict]) -> list[dict]:
    """一批线索的 LLM 结构化提取；解析失败时整批落 unknown"""
    prompt = json.dumps(batch, ensure_ascii=False)
    try:
        result = ask_deepseek_json(prompt, EXTRACT_SYS_TIP)
    except Exception as exc:  # 网络错误/解析失败均降级，不阻塞整份报告
        print(f'[report] 提取批失败，降级为 unknown: {exc}')
        return [_unknown_row(item) for item in batch]
    if not isinstance(result, list):
        return [_unknown_row(item) for item in batch]
    by_id = {item.get('id'): item for item in result if isinstance(item, dict)}
    extracted = []
    for item in batch:
        row = by_id.get(item['id']) or {}
        extracted.append({'id': item['id'], 'intended_country': row.get('intended_country') or UNKNOWN,
            'target_degree': row.get('target_degree') or UNKNOWN,
            'lost_reason': row.get('lost_reason') or UNKNOWN, 'source_channel': row.get('source_channel') or UNKNOWN,
            'profile_digest': str(row.get('profile_digest') or '')[:50],})
    return extracted

def _extract_dimensions(db: Session, start: date, end: date) -> dict:
    """提取范围内的全部线索 → {id: {维度提取结果}}；来源渠道优先用结构化列，列空才看 LLM 值"""
    leads = report_dao.list_leads_for_extraction(db, start, end)
    extracted = {}
    for i in range(0, len(leads), BATCH_SIZE):
        chunk = leads[i:i + BATCH_SIZE]
        batch = [{'id': lead.id, 'status': lead.status,
            'background_info': (lead.background_info or '')[:BACKGROUND_MAX],
            'follow_up_history': (lead.follow_up_history or '')[:FOLLOW_UP_MAX],} for lead in chunk]
        for row in _extract_batch(batch):
            extracted[row['id']] = row
    return extracted

def _group_counts(values: list[str], enum: tuple) -> dict:
    """分组计数（设计 6.3）"""
    counter = Counter(v for v in values if v)
    if enum:
        counts = {name: counter.get(name, 0) for name in enum}
        counts['未填写'] = sum(n for key, n in counter.items() if key == UNKNOWN or key not in enum)
    else:
        counts = {key: n for key, n in counter.most_common() if key != UNKNOWN}
        counts['未填写'] = counter.get(UNKNOWN, 0)
    return counts

def _top_combinations(extracted: dict, id_filter: set | None, keys: tuple) -> list[dict]:
    """取维度组合计数 Top3（如"硕士+德国+转介绍"）"""
    combos = Counter()
    for row in extracted.values():
        if id_filter is not None and row['id'] not in id_filter:
            continue
        combo = ' + '.join(row[k] for k in keys)
        if UNKNOWN not in combo:
            combos[combo] += 1
    return [{'组合': combo, '数量': n} for combo, n in combos.most_common(3)]

def _high_value_features(extracted: dict, deal_ids: set) -> list[dict]:
    """高价值特征：成交组各维度占比 − 全体占比，取正向差值 Top（设计 6.3）"""
    all_rows = [r for r in extracted.values() if r['intended_country'] != UNKNOWN
                or r['target_degree'] != UNKNOWN or r['source_channel'] != UNKNOWN]
    if not all_rows or not deal_ids:
        return []
    deal_rows = [r for r in all_rows if r['id'] in deal_ids]
    features = []
    for key, label in (('intended_country', '意向国家'), ('target_degree', '目标学历'), ('source_channel', '来源渠道')):
        all_counter = Counter(r[key] for r in all_rows if r[key] not in (UNKNOWN, ''))
        deal_counter = Counter(r[key] for r in deal_rows if r[key] not in (UNKNOWN, ''))
        for value, n in deal_counter.items():
            diff = n / len(deal_rows) - all_counter.get(value, 0) / len(all_rows)
            if diff > 0:
                features.append({'维度': label, '取值': value, '超额占比': f'{diff * 100:.1f}%'})
    features.sort(key=lambda x: -float(x['超额占比'].rstrip('%')))
    return features[:3]

def _ai_insight(metrics: dict) -> str:
    if not _is_llm_ready():
        raise LLMUnavailableError('DEEPSEEK_KEY 未配置')
    try:
        response = ask_deepseek(json.dumps(metrics, ensure_ascii=False), INSIGHT_SYS_TIP)
        summary = (response.choices[0].message.content or '').strip()
        if not summary:
            raise LLMUnavailableError('模型返回空内容')
        return summary
    except LLMUnavailableError:
        raise
    except Exception as exc:
        raise LLMUnavailableError(f'模型调用失败: {exc}') from exc

def generate_basic_report(db: Session, body, report_type: str) -> dict:
    """生成员工日/周汇总或投诉周报；只写报告表，不改业务表。"""
    if report_type not in BASIC_REPORT_TYPES:
        raise ValueError(f'不支持的基础报告类型：{report_type}')
    start, end = body.period_start, body.period_end
    _validate_period(start, end)
    if not body.regenerate:
        cached = report_dao.get_report(db, report_type, start, end)
        if cached is not None:
            return {'message': 'success', 'data': _report_response(cached, cached=True)}
    if report_type in ('日报汇总_日', '日报汇总_周'):
        metrics = build_summary_metrics(db, start, end)
    else:
        metrics = build_weekly_metrics(db, start, end)
    row = report_dao.upsert_report(db, report_type, BASIC_REPORT_TYPES[report_type], start, end,
        json.dumps(metrics, ensure_ascii=False), '', body.creator_id, datetime.now(),)
    db.commit()
    return {'message': 'success', 'data': _report_response(row, cached=False)}

def generate_full_report(db: Session, body) -> dict:
    """生成（或返回缓存的）全域客户经营分析报告"""
    start, end = body.period_start, body.period_end
    _validate_period(start, end)
    if not body.regenerate:
        cached = report_dao.get_report(db, REPORT_TYPE, start, end)
        if cached is not None:
            return {'message': 'success', 'data': _report_response(cached, cached=True)}
    now = datetime.now()
    metrics = _compute_metrics(db, start, end, body.stale_days, now)
    try:
        ai_summary = _ai_insight(metrics)
    except LLMUnavailableError as exc:
        ai_summary = f'> AI 洞察生成失败：{exc}\n> 以下为确定性统计结果，可先按数字决策。\n'
    metrics_json = json.dumps(metrics, ensure_ascii=False)
    row = report_dao.upsert_report(db, REPORT_TYPE, '周', start, end, metrics_json, ai_summary, body.creator_id, now)
    db.commit()
    data = _report_response(row, cached=False)
    _notify(body.notify_emails, data)
    return {'message': 'success', 'data': data}

def _compute_metrics(db: Session, start: date, end: date, stale_days: int, now: datetime) -> dict:
    """确定性统计层（SQL/Python，不经 LLM）"""
    leads = report_dao.list_leads_for_extraction(db, start, end)
    new_count = report_dao.count_new_leads(db, start, end)
    span = (end - start).days
    prev_start, prev_end = start - timedelta(days=span), start
    prev_count = report_dao.count_new_leads(db, prev_start, prev_end)
    yoy_start, yoy_end = start - timedelta(days=365), end - timedelta(days=365)
    yoy_count = report_dao.count_new_leads(db, yoy_start, yoy_end)
    if yoy_count > 0:
        yoy = {'去年同期数': yoy_count, '变化': new_count - yoy_count}
    else:
        yoy = None  # 历史数据不足，AI 段落注明
    # 提取层（画像/归因维度）；来源渠道优先用结构化列值，列空才用 LLM 提取值兜底
    extracted = _extract_dimensions(db, start, end)
    for lead in leads:
        row = extracted.get(lead.id)
        if row:
            row['source_channel'] = lead.source_channel or row['source_channel'] or UNKNOWN
    status_counts = report_dao.count_by_status(db)
    deal_ids = {lead.id for lead in leads if lead.status == '已签约'}
    lost_ids = {lead.id for lead in leads if lead.status == '已流失'}
    total_leads = sum(status_counts.values())
    stale = report_dao.list_stale_followup(db, stale_days, now)
    return {'周期': {'period_start': str(start), 'period_end': str(end), 'stale_days': stale_days,
                '线索总数': total_leads}, '意向': {'新增数': new_count,
            '环比': {'上一周期数': prev_count, '变化': new_count - prev_count}, '同比': yoy, '画像分组': {
                '意向国家': _group_counts([r['intended_country'] for r in extracted.values()], COUNTRY_ENUM),
                '目标学历': _group_counts([r['target_degree'] for r in extracted.values()], DEGREE_ENUM),},
            '共性画像Top3': _top_combinations(extracted, None, ('target_degree', 'intended_country', 'source_channel')),
            '获客渠道': _group_counts([r['source_channel'] for r in extracted.values()], ()),}, '成交': {
            '已签约数': status_counts.get('已签约', 0), '转化率': _pct(status_counts.get('已签约', 0), new_count),
            '平均转化周期天': _avg_deal_days(leads), '高价值特征Top3': _high_value_features(extracted, deal_ids),},
        '流失': {'已流失数': status_counts.get('已流失', 0), '流失率': _pct(status_counts.get('已流失', 0), total_leads),
            '归因分组': _group_counts([r['lost_reason'] for r in extracted.values()
                                      if r['id'] in lost_ids], LOST_REASON_ENUM),},
        '风险名单': [{'线索id': lead.id, '负责员工ID': lead.owner_employee_id,
                     '超期天数': (now - lead.update_time).days if lead.update_time else None} for lead in stale],}

def _notify(emails: list[str], data: dict):
    """可选增强：推送报告正文到管理层邮箱；失败不影响返回"""
    if not emails:
        return
    text = (f"全域客户经营分析报告（{data['period_start']} ~ {data['period_end']}）\n\n" f"{data['ai_summary']}")
    for email in emails:
        try:
            send_mail_163(text, email, subject=f"全域客户经营分析报告 {data['period_start']}~{data['period_end']}")
        except Exception as exc:
            print(f'[report] 报告邮件发送失败 {email}: {exc}')

def query_reports(db, body) -> dict:
    """查询历史报告：列表或按 id 取全文"""
    if body.report_id:
        row = report_dao.get_report_by_id(db, body.report_id)
        if row is None:
            raise ReportNotFoundError(f'报告 {body.report_id} 不存在')
        return {'message': 'success', 'data': {'detail': _report_response(row, cached=True)}}
    if body.report_type not in REPORT_TYPE_CHOICES:
        raise ValueError(f'report_type 不在白名单：{body.report_type}（可选：{"/".join(REPORT_TYPE_CHOICES)}）')
    rows = report_dao.list_reports(db, body.report_type, body.limit)
    items = [{'id': row.id, 'report_type': row.report_type, 'period_start': str(row.period_start),
        'period_end': str(row.period_end), 'ai_summary': (row.ai_summary or '')[:120],
        'create_time': row.create_time.strftime('%Y-%m-%d %H:%M:%S') if row.create_time else None,} for row in rows]
    return {'message': 'success', 'data': {'list': items}}
