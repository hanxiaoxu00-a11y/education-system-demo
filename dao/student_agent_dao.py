import json
from datetime import datetime, timedelta

from sqlalchemy import select

from db_model.class_headteacher import ClassHeadteacher
from db_model.student_academic_node import StudentAcademicNode
from db_model.student_admin_service import StudentAdminService
from db_model.student_application import StudentApplication
from db_model.student_emotion_log import StudentEmotionLog
from db_model.student_feedback_ticket import StudentFeedbackTicket
from db_model.student_psych_alert import StudentPsychAlert
from db_model.student_psych_profile import StudentPsychProfile
from db_model.student_score import StudentScore
from db_model.sys_user import SysUser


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
    """按班级名查班主任映射"""
    if not class_name:
        return None
    return db.scalar(
        select(ClassHeadteacher).where(ClassHeadteacher.class_name == class_name)
    )


def create_admin_service(db, student_id: int, service_type: str,
                         start_time=None, end_time=None, reason: str = '',
                         approver_id: int | None = None,
                         related_academic_id: int | None = None,
                         now: datetime | None = None) -> StudentAdminService:
    now = now or datetime.now()
    row = StudentAdminService(
        student_id=student_id,
        service_type=service_type,
        start_time=start_time,
        end_time=end_time,
        reason=reason,
        status='待审批',
        approver_id=approver_id,
        related_academic_id=related_academic_id,
        create_time=now,
        update_time=now,
    )
    db.add(row)
    db.flush()
    return row


def get_admin_service(db, service_id: int) -> StudentAdminService | None:
    return db.get(StudentAdminService, service_id)


def find_recent_admin_service(db, student_id: int, service_type: str, reason: str,
                              start_time, end_time,
                              since: datetime) -> StudentAdminService | None:
    """查同一学生在时间窗内是否已有相同内容的申请（用于重复提交去重）"""
    stmt = (
        select(StudentAdminService)
        .where(StudentAdminService.student_id == student_id)
        .where(StudentAdminService.service_type == service_type)
        .where(StudentAdminService.reason == reason)
        .where(StudentAdminService.create_time >= since)
    )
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
    stmt = (
        select(StudentAdminService)
        .where(StudentAdminService.approver_id == approver_id)
        .where(StudentAdminService.status == '待审批')
        .order_by(StudentAdminService.create_time)
    )
    return db.scalars(stmt).all()


def get_psych_profile(db, student_id: int) -> StudentPsychProfile | None:
    return db.scalar(
        select(StudentPsychProfile).where(StudentPsychProfile.student_id == student_id)
    )


def save_psych_profile(db, student_id: int, emotion_tag: str, emotion_score: int,
                       now: datetime) -> StudentPsychProfile:
    profile = get_psych_profile(db, student_id)

    history = []
    if profile and profile.emotion_history:
        try:
            history = json.loads(profile.emotion_history)
            if not isinstance(history, list):
                history = []
        except (TypeError, ValueError):
            history = []
    history.append({
        'time': now.strftime('%Y-%m-%d %H:%M:%S'),
        'tag': emotion_tag,
        'score': emotion_score,
    })
    history = history[-20:]

    if profile is None:
        profile = StudentPsychProfile(student_id=student_id)
        db.add(profile)

    profile.latest_emotion_tag = emotion_tag
    profile.emotion_score = emotion_score
    profile.last_interaction_time = now
    profile.emotion_history = json.dumps(history, ensure_ascii=False)
    profile.update_time = now
    db.flush()
    return profile


def create_emotion_log(db, student_id: int, log_date, emotion_tag: str,
                       emotion_score: int, remark: str, source: str = '对话',
                       risk_level: str | None = None, risk_dimensions=None):
    dims_str = None
    if risk_dimensions:
        try:
            dims_str = json.dumps(risk_dimensions, ensure_ascii=False)
        except (TypeError, ValueError):
            dims_str = None
    row = StudentEmotionLog(
        student_id=student_id,
        log_date=log_date,
        emotion_tag=emotion_tag,
        emotion_score=emotion_score,
        source=source,
        remark=remark,
        risk_level=risk_level,
        risk_dimensions=dims_str,
    )
    db.add(row)
    db.flush()
    return row


def find_recent_psych_alert(db, student_id: int, since: datetime) -> StudentPsychAlert | None:
    """查窗口内未解除的高危预警，用于预警幂等（同一事件不重复建单/发邮件）"""
    return db.scalar(
        select(StudentPsychAlert)
        .where(
            StudentPsychAlert.student_id == student_id,
            StudentPsychAlert.risk_level == '高',
            StudentPsychAlert.status != '已解除',
            StudentPsychAlert.create_time >= since,
        )
        .order_by(StudentPsychAlert.create_time.desc())
    )


def create_psych_alert(db, student_id: int, trigger_reason: str,
                       risk_level: str, teacher_id: int | None = None) -> StudentPsychAlert:
    row = StudentPsychAlert(
        student_id=student_id,
        trigger_reason=trigger_reason,
        risk_level=risk_level,
        status='未处理',
        teacher_id=teacher_id,
        create_time=datetime.now(),
    )
    db.add(row)
    db.flush()
    return row


def create_feedback_ticket(db, student_id: int, content: str, detail: str,
                           now: datetime) -> StudentFeedbackTicket:
    history = [{
        'time': now.strftime('%Y-%m-%d %H:%M:%S'),
        'status': '待处理',
        'operator': '',
        'note': '学生提交反馈工单',
    }]
    row = StudentFeedbackTicket(
        student_id=student_id,
        content=content,
        detail=detail,
        status='待处理',
        process_history=json.dumps(history, ensure_ascii=False),
        is_notified=0,
        create_time=now,
        update_time=now,
    )
    db.add(row)
    db.flush()
    return row


def find_recent_feedback_ticket(db, student_id: int, detail: str,
                                since: datetime) -> StudentFeedbackTicket | None:
    """查同一学生在时间窗内是否已有相同内容的反馈工单（用于重复提交去重）"""
    stmt = (
        select(StudentFeedbackTicket)
        .where(StudentFeedbackTicket.student_id == student_id)
        .where(StudentFeedbackTicket.detail == detail)
        .where(StudentFeedbackTicket.create_time >= since)
        .order_by(StudentFeedbackTicket.create_time.desc())
    )
    return db.scalars(stmt).first()


def list_scores(db, student_id: int):
    stmt = select(StudentScore).where(StudentScore.student_id == student_id)
    return db.scalars(stmt.order_by(StudentScore.semester, StudentScore.course_name)).all()


def list_academic_nodes(db, student_id: int, only_future: bool = True):
    stmt = select(StudentAcademicNode).where(StudentAcademicNode.student_id == student_id)
    if only_future:
        stmt = stmt.where(StudentAcademicNode.node_time >= datetime.now())
    return db.scalars(stmt.order_by(StudentAcademicNode.node_time)).all()


def find_academic_node_by_keyword(db, student_id: int, keyword: str) -> StudentAcademicNode | None:
    """从 reason/content 中反向匹配学生的学业节点（title 或 course_name 出现在 keyword 里）"""
    if not keyword:
        return None
    # 不做 SQL contains（keyword 通常是完整句子，title 是短语，contains 方向反了）
    nodes = list_academic_nodes(db, student_id, only_future=False)
    if not nodes:
        return None
    kw_lower = keyword.lower()
    scored = []
    for n in nodes:
        title_match = (n.title or '') in kw_lower
        course_match = (n.course_name or '') in kw_lower if n.course_name else False
        if title_match or course_match:
            # 考试节点优先级最高，title 匹配 > course 匹配
            score = 0
            if n.node_type in ('考试', 'EXAM', 'exam'):
                score += 10
            if title_match:
                score += 5
            scored.append((score, n))
    if not scored:
        return None
    scored.sort(key=lambda x: -x[0])
    return scored[0][1]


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
    """查询未来 hours 小时内到期的学业节点及学生联系方式"""
    now = datetime.now()
    stmt = (
        select(StudentAcademicNode, SysUser)
        .join(SysUser, SysUser.id == StudentAcademicNode.student_id)
        .where(StudentAcademicNode.node_time >= now)
        .where(StudentAcademicNode.node_time <= now + timedelta(hours=hours))
        .order_by(StudentAcademicNode.node_time)
    )
    return db.execute(stmt).all()
