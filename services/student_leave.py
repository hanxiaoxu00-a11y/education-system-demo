# ==================================================================
# services/student_leave.py — 请假审批服务
# ==================================================================
# 用途：为请假和行政申请提供共用的创建与审批逻辑。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 审批状态、共享写入规则
# 工作原理：
#   1. 构造申请记录或查询已有申请并检查状态。
#   2. 写入审批人及处理结果，由事务入口提交。
# ==================================================================

from datetime import datetime
from sqlalchemy.orm import Session
from models.education import StudentAdminService
from core.transactions import transactional
from dao.student_leave import get_leave_by_id, query_leaves

@transactional
def create_leave(db: Session, student_id: int, start_time: datetime, end_time: datetime,
                 reason: str = None, approver_id: int = None):
    """提交请假申请，返回新记录 id"""
    if start_time >= end_time:
        raise ValueError("开始时间必须早于结束时间")
    row = create_admin_service(db, student_id, "请假", start_time, end_time, reason, approver_id)
    return row.id

@transactional
def approve_leave(db: Session, leave_id: int, approver_id: int, action: str):
    """审批请假"""
    if action not in ("已通过", "已驳回"):
        raise ValueError("action 只能是 已通过 或 已驳回")
    row = get_leave_by_id(db, leave_id)
    if not row:
        return False
    apply_approval(row, approver_id, action)
    db.flush()
    return True

def apply_approval(row, approver_id, action):
    row.status = action
    row.approver_id = approver_id

def create_admin_service(db, student_id: int, service_type: str,
                         start_time=None, end_time=None, reason: str = '', approver_id: int | None = None,
                         related_academic_id: int | None = None, now: datetime | None = None) -> StudentAdminService:
    now = now or datetime.now()
    row = StudentAdminService(student_id=student_id, service_type=service_type, start_time=start_time,
        end_time=end_time, reason=reason, status='待审批', approver_id=approver_id,
        related_academic_id=related_academic_id, create_time=now, update_time=now,)
    db.add(row)
    db.flush()
    return row
