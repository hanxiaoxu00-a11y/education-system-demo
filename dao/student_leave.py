# ==================================================================
# dao/student_leave.py — 请假记录查询
# ==================================================================
# 用途：提供请假列表与单条申请查询。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 申请筛选、单条定位
# 工作原理：
#   1. 根据筛选条件或申请编号构建查询。
#   2. 返回申请记录供展示或审批。
# ==================================================================

from sqlalchemy.orm import Session
from models.education import StudentAdminService

def get_leave_by_id(db: Session, leave_id: int):
    return (db.query(StudentAdminService).filter(StudentAdminService.id == leave_id,
                StudentAdminService.service_type == "请假").first())

def query_leaves(db: Session, student_id: int = None, status: str = None, limit: int = 20):
    q = db.query(StudentAdminService).filter(StudentAdminService.service_type == "请假")
    if student_id is not None:
        q = q.filter(StudentAdminService.student_id == student_id)
    if status is not None:
        q = q.filter(StudentAdminService.status == status)
    return q.order_by(StudentAdminService.id.desc()).limit(limit).all()
