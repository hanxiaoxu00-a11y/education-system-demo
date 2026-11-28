from datetime import datetime

from sqlalchemy.orm import Session

from db_model.student_admin_service import StudentAdminService


def create_leave(db: Session, student_id: int, start_time: datetime, end_time: datetime,
                 reason: str = None, approver_id: int = None):
    """提交请假申请，返回新记录 id"""
    row = StudentAdminService(
        student_id=student_id,
        service_type="请假",
        start_time=start_time,
        end_time=end_time,
        reason=reason,
        status="待审批",
        approver_id=approver_id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row.id


def query_leaves(db: Session, student_id: int = None, status: str = None, limit: int = 20):
    """查询请假记录，可按学生/状态过滤"""
    q = db.query(StudentAdminService).filter(StudentAdminService.service_type == "请假")

    if student_id is not None:
        q = q.filter(StudentAdminService.student_id == student_id)
    if status is not None:
        q = q.filter(StudentAdminService.status == status)

    rows = q.order_by(StudentAdminService.id.desc()).limit(limit).all()
    return rows


def get_leave_by_id(db: Session, leave_id: int):
    return (
        db.query(StudentAdminService)
        .filter(StudentAdminService.id == leave_id,
                StudentAdminService.service_type == "请假")
        .first()
    )


def approve_leave(db: Session, leave_id: int, approver_id: int, action: str):
    """审批请假

    action: '已通过' / '已驳回'
    返回 True 成功 / False 记录不存在
    """
    if action not in ("已通过", "已驳回"):
        raise ValueError("action 只能是 已通过 或 已驳回")

    row = get_leave_by_id(db, leave_id)
    if not row:
        return False

    row.status = action
    row.approver_id = approver_id
    db.commit()
    return True






