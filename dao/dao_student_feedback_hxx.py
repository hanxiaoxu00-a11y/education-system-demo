import json
from datetime import datetime

from sqlalchemy.orm import Session

from db_model.student_feedback_ticket import StudentFeedbackTicket

ALLOWED_STATUS = {"待处理", "处理中", "已解决"}


def _append_history(ticket: StudentFeedbackTicket, status: str, operator: str, note: str):
    """往 process_history 里追加一条履历"""
    history = json.loads(ticket.process_history) if ticket.process_history else []
    history.append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": status,
        "operator": operator or "",
        "note": note or "",
    })
    ticket.process_history = json.dumps(history, ensure_ascii=False)


def create_ticket(db: Session, student_id: int, content: str, detail: str = None):
    """提交投诉/反馈，返回新记录 id"""
    row = StudentFeedbackTicket(
        student_id=student_id,
        content=content,
        detail=detail,
        status="待处理",
        is_notified=0,
    )
    db.add(row)
    db.flush()                    # 先拿到 id，再写履历
    _append_history(row, "待处理", "学生", f"提交反馈：{content}")
    db.commit()
    db.refresh(row)
    return row.id


def query_tickets(db: Session, student_id: int = None, status: str = None, limit: int = 20):
    """查询投诉记录，可按学生/状态过滤"""
    q = db.query(StudentFeedbackTicket)

    if student_id is not None:
        q = q.filter(StudentFeedbackTicket.student_id == student_id)
    if status is not None:
        q = q.filter(StudentFeedbackTicket.status == status)

    return q.order_by(StudentFeedbackTicket.id.desc()).limit(limit).all()


def get_ticket_by_id(db: Session, ticket_id: int):
    return db.query(StudentFeedbackTicket).filter(StudentFeedbackTicket.id == ticket_id).first()


def get_ticket_history(db: Session, ticket_id: int):
    """取某条投诉的处理履历（解析成 list）"""
    row = get_ticket_by_id(db, ticket_id)
    if not row:
        return None
    return json.loads(row.process_history) if row.process_history else []


def update_ticket_status(db: Session, ticket_id: int, status: str,
                         operator: str = None, note: str = None, solution: str = None):
    """更新投诉状态，并追加一条履历

    返回 True 成功 / False 记录不存在
    """
    if status not in ALLOWED_STATUS:
        raise ValueError(f"status 只能是 {ALLOWED_STATUS}")

    row = get_ticket_by_id(db, ticket_id)
    if not row:
        return False

    row.status = status
    if solution is not None:
        row.solution = solution
    if status == "已解决":
        row.is_notified = 1

    _append_history(row, status, operator, note or solution or "")
    db.commit()
    return True


# if __name__ == "__main__":
#     from db_manager import session_maker
#
#     db = session_maker()
#     try:
#         print("全部投诉：", len(query_tickets(db)))
#         print("待处理：", len(query_tickets(db, status="待处理")))
#
#         tid = create_ticket(db, 5, "测试投诉-网络太慢", "详细描述：实验室网络经常断")
#         print("新建 id：", tid)
#
#         update_ticket_status(db, tid, "处理中", operator="运维何俊杰", note="已排查交换机")
#         update_ticket_status(db, tid, "已解决", operator="运维何俊杰",
#                              solution="更换网线，网络恢复正常")
#         print("履历：", get_ticket_history(db, tid))
#     finally:
#         db.close()