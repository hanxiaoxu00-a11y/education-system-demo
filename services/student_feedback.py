# ==================================================================
# services/student_feedback.py — 反馈工单服务
# ==================================================================
# 用途：创建学生工单，维护处理状态和历史记录。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 状态更新、历史追加
# 工作原理：
#   1. 建立工单或读取待处理的记录。
#   2. 追加处理人、状态和备注，保存解决方案等变更。
# ==================================================================

import json
from datetime import datetime
from sqlalchemy.orm import Session
from models.care import StudentFeedbackTicket
ALLOWED_STATUS = {"待处理", "处理中", "已解决"}
from core.transactions import transactional
from dao.student_feedback import query_tickets, get_ticket_by_id

def _append_history(ticket: StudentFeedbackTicket, status: str, operator: str, note: str):
    """往 process_history 里追加一条履历"""
    history = json.loads(ticket.process_history) if ticket.process_history else []
    history.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "status": status,
        "operator": operator or "", "note": note or "",})
    ticket.process_history = json.dumps(history, ensure_ascii=False)

def new_ticket(db: Session, student_id: int, content: str, detail: str = None):
    """提交投诉/反馈，返回新记录 id"""
    row = StudentFeedbackTicket(student_id=student_id, content=content, detail=detail, status="待处理", is_notified=0,)
    row.create_time = row.update_time = datetime.now()
    db.add(row)
    db.flush()                    # 先拿到 id，再写履历
    _append_history(row, "待处理", "学生", f"提交反馈：{content}")
    db.flush()
    return row

@transactional
def create_ticket(db, student_id, content, detail=None):
    return new_ticket(db, student_id, content, detail).id

def get_ticket_history(db: Session, ticket_id: int):
    """取某条投诉的处理履历（解析成 list）"""
    row = get_ticket_by_id(db, ticket_id)
    if not row:
        return None
    return json.loads(row.process_history) if row.process_history else []

@transactional
def update_ticket_status(db: Session, ticket_id: int, status: str,
                         operator: str = None, note: str = None, solution: str = None, *, notified: bool = True):
    """更新投诉状态，并追加一条履历"""
    if status not in ALLOWED_STATUS:
        raise ValueError(f"status 只能是 {ALLOWED_STATUS}")
    row = get_ticket_by_id(db, ticket_id)
    if not row:
        return False
    apply_status(row, status, operator, note, solution, notified)
    db.flush()
    return True

def apply_status(row, status, operator, note, solution, notified=False):
    row.status = status
    if solution is not None:
        row.solution = solution
    if status == "已解决":
        row.is_notified = int(notified)
    _append_history(row, status, operator, note or solution or "")
