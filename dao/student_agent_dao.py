# ==================================================================
# dao/student_agent_dao.py — 学生事务数据访问
# ==================================================================
# 用途：为学生助手读取学业、申请、审批和关怀数据。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 学生关联、审批队列
# 工作原理：
#   1. 按学生或审批人定位关联记录。
#   2. 查询事务状态，按业务需要创建情绪或预警记录。
# ==================================================================

import json
from datetime import datetime, timedelta
from sqlalchemy import select
from models.education import ClassHeadteacher, StudentAcademicNode, StudentAdminService, StudentApplication, StudentScore
from models.care import StudentEmotionLog, StudentFeedbackTicket, StudentPsychAlert, StudentPsychProfile
from models.sys_user import SysUser

def get_student(db, student_id) -> SysUser | None:
    """按学号（username）或用户 ID 查学生，非学生账号返回 None"""
    key = str(student_id).strip()
    if key.isdigit():
        user = db.get(SysUser, int(key))
    else:
        user = db.scalar(select(SysUser).where(SysUser.username == key))
    if user and user.user_type == 'STUDENT':
        return user
    return None

def get_user(db, user_id: int) -> SysUser | None:
    return db.get(SysUser, user_id)

def get_headteacher(db, class_name: str | None) -> ClassHeadteacher | None:
    if not class_name:
        return None
    return db.scalar(select(ClassHeadteacher).where(ClassHeadteacher.class_name == class_name))

def get_admin_service(db, service_id: int) -> StudentAdminService | None:
    return db.get(StudentAdminService, service_id)

def find_recent_admin_service(db, student_id: int, service_type: str, reason: str, start_time, end_time,
                              since: datetime) -> StudentAdminService | None:
    stmt = (select(StudentAdminService).where(StudentAdminService.student_id == student_id)
        .where(StudentAdminService.service_type == service_type).where(StudentAdminService.reason == reason)
        .where(StudentAdminService.create_time >= since))
    if start_time is None:
        stmt = stmt.where(StudentAdminService.start_time.is_(None))
    else:
        stmt = stmt.where(StudentAdminService.start_time == start_time)
    if end_time is None:
        stmt = stmt.where(StudentAdminService.end_time.is_(None))
    else:
        stmt = stmt.where(StudentAdminService.end_time == end_time)
    return db.scalars(stmt.order_by(StudentAdminService.create_time.desc())).first()

def list_pending_services(db, approver_id: int):
    stmt = (select(StudentAdminService).where(StudentAdminService.approver_id == approver_id)
        .where(StudentAdminService.status == '待审批').order_by(StudentAdminService.create_time))
    return db.scalars(stmt).all()

def create_emotion_log(db, student_id: int, log_date, emotion_tag: str,
                       emotion_score: int, remark: str, source: str = '对话',
                       risk_level: str | None = None, risk_dimensions=None):
    dims_str = None
    if risk_dimensions:
        try:
            dims_str = json.dumps(risk_dimensions, ensure_ascii=False)
        except (TypeError, ValueError):
            dims_str = None
    row = StudentEmotionLog(student_id=student_id, log_date=log_date, emotion_tag=emotion_tag,
        emotion_score=emotion_score, source=source, remark=remark, risk_level=risk_level, risk_dimensions=dims_str,)
    db.add(row)
    db.flush()
    return row

def create_psych_alert(db, student_id: int, trigger_reason: str,
                       risk_level: str, teacher_id: int | None = None) -> StudentPsychAlert:
    row = StudentPsychAlert(student_id=student_id, trigger_reason=trigger_reason, risk_level=risk_level,
        status='未处理', teacher_id=teacher_id, create_time=datetime.now(),)
    db.add(row)
    db.flush()
    return row

def list_scores(db, student_id: int):
    stmt = select(StudentScore).where(StudentScore.student_id == student_id)
    return db.scalars(stmt.order_by(StudentScore.semester, StudentScore.course_name)).all()

def list_academic_nodes(db, student_id: int, only_future: bool = True):
    stmt = select(StudentAcademicNode).where(StudentAcademicNode.student_id == student_id)
    if only_future:
        stmt = stmt.where(StudentAcademicNode.node_time >= datetime.now())
    return db.scalars(stmt.order_by(StudentAcademicNode.node_time)).all()

def list_admin_services(db, student_id: int):
    stmt = select(StudentAdminService).where(StudentAdminService.student_id == student_id)
    return db.scalars(stmt.order_by(StudentAdminService.create_time.desc())).all()

def list_feedback_tickets(db, student_id: int):
    stmt = select(StudentFeedbackTicket).where(StudentFeedbackTicket.student_id == student_id)
    return db.scalars(stmt.order_by(StudentFeedbackTicket.create_time.desc())).all()

def list_applications(db, student_id: int):
    stmt = select(StudentApplication).where(StudentApplication.student_id == student_id)
    return db.scalars(stmt.order_by(StudentApplication.stage)).all()

def get_feedback_ticket(db, ticket_id: int) -> StudentFeedbackTicket | None:
    return db.get(StudentFeedbackTicket, ticket_id)

def list_due_academic_nodes(db, hours: int = 24):
    now = datetime.now()
    stmt = (select(StudentAcademicNode, SysUser).join(SysUser, SysUser.id == StudentAcademicNode.student_id)
        .where(StudentAcademicNode.node_time >= now)
        .where(StudentAcademicNode.node_time <= now + timedelta(hours=hours)).order_by(StudentAcademicNode.node_time))
    return db.execute(stmt).all()
