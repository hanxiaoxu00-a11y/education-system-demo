# ==================================================================
# dao/student_feedback.py — 反馈记录查询
# ==================================================================
# 用途：检索学生反馈工单列表与详情。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 工单筛选、详情
# 工作原理：
#   1. 按查询条件筛选或按工单编号定位。
#   2. 将匹配的工单交给服务层。
# ==================================================================

from sqlalchemy.orm import Session
from models.care import StudentFeedbackTicket

def query_tickets(db: Session, student_id: int = None, status: str = None, limit: int = 20):
    q = db.query(StudentFeedbackTicket)
    if student_id is not None:
        q = q.filter(StudentFeedbackTicket.student_id == student_id)
    if status is not None:
        q = q.filter(StudentFeedbackTicket.status == status)
    return q.order_by(StudentFeedbackTicket.id.desc()).limit(limit).all()

def get_ticket_by_id(db: Session, ticket_id: int):
    return db.query(StudentFeedbackTicket).filter(StudentFeedbackTicket.id == ticket_id).first()
