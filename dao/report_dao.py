# ==================================================================
# dao/report_dao.py — 报告数据访问
# ==================================================================
# 用途：查询经营与心理统计素材并存取报告。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 分组统计、报告复用
# 工作原理：
#   1. 按周期筛选线索、学生、情绪和预警信息。
#   2. 按类型与周期保存报告，支持历史列表和详情查询。
# ==================================================================

"""全域经营报告 DAO：crm_lead 统计查询与 report_analysis 报告存取"""
from datetime import date, datetime, timedelta
from sqlalchemy import func, or_, select
from models.education import ClassHeadteacher, StudentAcademicNode
from models.crm_lead import CrmLead
from models.report_analysis import ReportAnalysis
from models.care import StudentEmotionLog, StudentPsychAlert
from models.sys_user import SysUser
# 意向客群口径：仍处于意向阶段的线索（与概要设计 2.1 口径一致）
INTENT_STATUSES = ('新增意向', '跟进中')

def count_new_leads(db, start: date, end: date) -> int:
    """周期内新增意向数：create_time ∈ [start, end) 且当前状态为意向（新增意向/跟进中）"""
    return db.scalar(select(func.count(CrmLead.id)).where(CrmLead.create_time >= start, CrmLead.create_time < end)
        .where(CrmLead.status.in_(INTENT_STATUSES))) or 0

def count_by_status(db) -> dict:
    rows = db.execute(select(CrmLead.status, func.count(CrmLead.id)).group_by(CrmLead.status)).all()
    return {status: n for status, n in rows}

def list_leads_for_extraction(db, start: date, end: date) -> list[CrmLead]:
    stmt = (select(CrmLead).where(or_(CrmLead.create_time >= start, CrmLead.update_time >= start))
        .where(CrmLead.create_time < end).order_by(CrmLead.id))
    return list(db.scalars(stmt))

def list_stale_followup(db, stale_days: int, now: datetime) -> list[CrmLead]:
    """流失风险名单：跟进中且 update_time 超过 stale_days 天未动的线索"""
    threshold = now - timedelta(days=stale_days)
    return list(db.scalars(select(CrmLead).where(CrmLead.status == '跟进中', CrmLead.update_time < threshold)
        .order_by(CrmLead.update_time)))

def get_report(db, report_type: str, start: date, end: date) -> ReportAnalysis | None:
    """按幂等键（report_type + period_start + period_end）取已生成报告"""
    return db.scalar(select(ReportAnalysis).where(ReportAnalysis.report_type == report_type,
               ReportAnalysis.period_start == start, ReportAnalysis.period_end == end))

def get_report_by_id(db, report_id: int) -> ReportAnalysis | None:
    return db.get(ReportAnalysis, report_id)

def list_reports(db, report_type: str, limit: int) -> list[ReportAnalysis]:
    stmt = (select(ReportAnalysis).where(ReportAnalysis.report_type == report_type)
        .order_by(ReportAnalysis.id.desc()).limit(limit))
    return list(db.scalars(stmt))

def upsert_report(db, report_type: str, period_type: str, start: date, end: date,
                  metrics_json: str, ai_summary: str, creator_id: int | None, now: datetime) -> ReportAnalysis:
    row = get_report(db, report_type, start, end)
    if row is None:
        row = ReportAnalysis(report_type=report_type, period_type=period_type, period_start=start,
            period_end=end, create_time=now,)
        db.add(row)
    row.period_type = period_type
    row.metrics_json = metrics_json
    row.ai_summary = ai_summary
    row.creator_id = creator_id
    db.flush()
    return row

def list_active_student_ids(db) -> set[int]:
    """在册学生 id 集合：用于过滤非在册学生的历史流水/预警（保证覆盖率 ≤ 100%）"""
    rows = db.execute(select(SysUser.id).where(SysUser.user_type == 'STUDENT', SysUser.status == '正常')).all()
    return {row[0] for row in rows}

def list_emotion_logs(db, start: date, end: date) -> list[StudentEmotionLog]:
    """周期内情绪流水（log_date ∈ [start, end)），按日期升序"""
    return list(db.scalars(select(StudentEmotionLog)
        .where(StudentEmotionLog.log_date >= start, StudentEmotionLog.log_date < end)
        .order_by(StudentEmotionLog.log_date, StudentEmotionLog.id)))

def list_alerts(db, start: date, end: date) -> list[StudentPsychAlert]:
    """周期内心理预警（create_time ∈ [start, end)）"""
    return list(db.scalars(select(StudentPsychAlert)
        .where(StudentPsychAlert.create_time >= start, StudentPsychAlert.create_time < end)
        .order_by(StudentPsychAlert.create_time)))

def list_academic_nodes(db, start: date, end: date) -> list[StudentAcademicNode]:
    """周期内学业节点（node_time ∈ [start, end)），用于考试周趋势标注"""
    return list(db.scalars(select(StudentAcademicNode)
        .where(StudentAcademicNode.node_time >= start, StudentAcademicNode.node_time < end)
        .order_by(StudentAcademicNode.node_time)))

def list_students_by_ids(db, ids: list[int]) -> list[SysUser]:
    if not ids:
        return []
    return list(db.scalars(select(SysUser).where(SysUser.id.in_(list(ids)))))

def list_headteacher_map(db) -> dict:
    """班级(class_name=sys_user.department) → 班主任 teacher_id"""
    rows = db.execute(select(ClassHeadteacher.class_name, ClassHeadteacher.teacher_id)).all()
    return {name: tid for name, tid in rows}

def get_user_name(db, user_id: int | None) -> str | None:
    if not user_id:
        return None
    user = db.get(SysUser, user_id)
    return user.real_name if user else None
