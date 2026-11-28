"""全域经营报告 DAO：crm_lead 统计查询与 report_analysis 报告存取"""
from datetime import date, datetime, timedelta

from sqlalchemy import func, or_, select

from db_model.crm_lead import CrmLead
from db_model.report_analysis import ReportAnalysis

# 意向客群口径：仍处于意向阶段的线索（与概要设计 2.1 口径一致）
INTENT_STATUSES = ('新增意向', '跟进中')


def count_new_leads(db, start: date, end: date) -> int:
    """周期内新增意向数：create_time ∈ [start, end) 且当前状态为意向（新增意向/跟进中）"""
    return db.scalar(
        select(func.count(CrmLead.id))
        .where(CrmLead.create_time >= start, CrmLead.create_time < end)
        .where(CrmLead.status.in_(INTENT_STATUSES))
    ) or 0


def count_by_status(db) -> dict:
    """全表按流转状态计数（签约数/流失数/跟进中数等均由此派生）"""
    rows = db.execute(select(CrmLead.status, func.count(CrmLead.id)).group_by(CrmLead.status)).all()
    return {status: n for status, n in rows}


def list_leads_for_extraction(db, start: date, end: date) -> list[CrmLead]:
    """提取范围：周期内创建 ∪ 周期内状态有更新的线索（去重）

    说明：签约/流失没有独立时间列，用 update_time ∈ [start, end) 近似。
    """
    stmt = (
        select(CrmLead)
        .where(or_(CrmLead.create_time >= start, CrmLead.update_time >= start))
        .where(CrmLead.create_time < end)
        .order_by(CrmLead.id)
    )
    return list(db.scalars(stmt))


def list_stale_followup(db, stale_days: int, now: datetime) -> list[CrmLead]:
    """流失风险名单：跟进中且 update_time 超过 stale_days 天未动的线索"""
    threshold = now - timedelta(days=stale_days)
    return list(db.scalars(
        select(CrmLead)
        .where(CrmLead.status == '跟进中', CrmLead.update_time < threshold)
        .order_by(CrmLead.update_time)
    ))


def get_report(db, report_type: str, start: date, end: date) -> ReportAnalysis | None:
    """按幂等键（report_type + period_start + period_end）取已生成报告"""
    return db.scalar(
        select(ReportAnalysis)
        .where(ReportAnalysis.report_type == report_type,
               ReportAnalysis.period_start == start,
               ReportAnalysis.period_end == end)
    )


def get_report_by_id(db, report_id: int) -> ReportAnalysis | None:
    return db.get(ReportAnalysis, report_id)


def list_reports(db, report_type: str, limit: int) -> list[ReportAnalysis]:
    stmt = (
        select(ReportAnalysis)
        .where(ReportAnalysis.report_type == report_type)
        .order_by(ReportAnalysis.id.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt))


def upsert_report(db, report_type: str, period_type: str, start: date, end: date,
                  metrics_json: str, ai_summary: str, creator_id: int | None,
                  now: datetime) -> ReportAnalysis:
    """幂等写入：同键已存在则覆盖（regenerate），否则新建"""
    row = get_report(db, report_type, start, end)
    if row is None:
        row = ReportAnalysis(
            report_type=report_type,
            period_type=period_type,
            period_start=start,
            period_end=end,
            create_time=now,
        )
        db.add(row)
    row.period_type = period_type
    row.metrics_json = metrics_json
    row.ai_summary = ai_summary
    row.creator_id = creator_id
    db.flush()
    return row
