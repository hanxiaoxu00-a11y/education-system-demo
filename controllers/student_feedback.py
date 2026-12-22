# ==================================================================
# controllers/student_feedback.py — 反馈工单接口
# ==================================================================
# 用途：对外提供反馈工单及处理历史的查询和更新。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 工单状态、处理履历
# 工作原理：
#   1. 读取工单编号、查询条件或处理意见。
#   2. 调用工单服务，返回记录、历史或处理结果。
# ==================================================================

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from schemas.stu_org import (TicketCreate, TicketStatusUpdate, TicketOut, TicketPageOut, TicketHistoryOut,
    TicketResultOut,)
from services.student_feedback import (ALLOWED_STATUS, create_ticket, query_tickets, get_ticket_by_id,
    get_ticket_history, update_ticket_status,)
from db_manager import get_db
router = APIRouter(prefix="/student", tags=["学生综管-投诉模块-韩晓旭"])

@router.get("/tickets", response_model=TicketPageOut, summary="查询投诉记录")
def api_query_tickets(student_id: int | None = Query(None, description="学生ID，不传查全部"),
    status: str | None = Query(None, description="待处理/处理中/已解决"), limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),):
    rows = query_tickets(db, student_id=student_id, status=status, limit=limit)
    return {"count": len(rows), "data": rows}

@router.get("/tickets/{ticket_id}", response_model=TicketOut, summary="查询单条投诉")
def api_get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    row = get_ticket_by_id(db, ticket_id)
    if not row:
        raise HTTPException(status_code=404, detail="投诉记录不存在")
    return row

@router.get("/tickets/{ticket_id}/history", response_model=TicketHistoryOut, summary="查询投诉处理履历")
def api_get_ticket_history(ticket_id: int, db: Session = Depends(get_db)):
    history = get_ticket_history(db, ticket_id)
    if history is None:
        raise HTTPException(status_code=404, detail="投诉记录不存在")
    return {"ticket_id": ticket_id, "history": history}

@router.post("/tickets", response_model=TicketResultOut, summary="提交投诉/反馈")
def api_create_ticket(body: TicketCreate, db: Session = Depends(get_db)):
    new_id = create_ticket(db, student_id=body.student_id, content=body.content, detail=body.detail,)
    return {"code": 0, "msg": "投诉已提交，等待处理", "id": new_id}

@router.put("/tickets/{ticket_id}/status", response_model=TicketResultOut, summary="更新投诉状态")
def api_update_ticket_status(ticket_id: int, body: TicketStatusUpdate, db: Session = Depends(get_db)):
    if body.status not in ALLOWED_STATUS:
        raise HTTPException(status_code=400, detail="status 只能是 待处理/处理中/已解决")
    ok = update_ticket_status(db, ticket_id, status=body.status, operator=body.operator, note=body.note,
        solution=body.solution,)
    if not ok:
        raise HTTPException(status_code=404, detail="投诉记录不存在")
    return {"code": 0, "msg": f"状态已更新为：{body.status}", "id": ticket_id}
