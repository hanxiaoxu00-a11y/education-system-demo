# ==================================================================
# controllers/student_leave.py — 请假管理接口
# ==================================================================
# 用途：提供请假记录查询、新建与审批入口。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 申请编号、审批动作
# 工作原理：
#   1. 解析学生、申请时间和审批信息。
#   2. 调用请假服务，整理列表或操作结果。
# ==================================================================

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from schemas.stu_org import LeaveCreate, LeaveApprove, LeaveOut, LeavePageOut, LeaveResultOut
from services.student_leave import create_leave, query_leaves, get_leave_by_id, approve_leave
from db_manager import get_db
router = APIRouter(prefix="/student", tags=["学生综管-请假模块-韩晓旭"])

@router.get("/leaves", response_model=LeavePageOut, summary="查询请假记录")
def api_query_leaves(student_id: int | None = Query(None, description="学生ID，不传查全部"),
    status: str | None = Query(None, description="待审批/已通过/已驳回"), limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),):
    rows = query_leaves(db, student_id=student_id, status=status, limit=limit)
    return {"count": len(rows), "data": rows}

@router.get("/leaves/{leave_id}", response_model=LeaveOut, summary="查询单条请假")
def api_get_leave(leave_id: int, db: Session = Depends(get_db)):
    row = get_leave_by_id(db, leave_id)
    if not row:
        raise HTTPException(status_code=404, detail="请假记录不存在")
    return row

@router.post("/leaves", response_model=LeaveResultOut, summary="提交请假申请")
def api_create_leave(body: LeaveCreate, db: Session = Depends(get_db)):
    if body.start_time >= body.end_time:
        raise HTTPException(status_code=400, detail="开始时间必须早于结束时间")
    new_id = create_leave(db, student_id=body.student_id, start_time=body.start_time, end_time=body.end_time,
        reason=body.reason, approver_id=body.approver_id,)
    return {"code": 0, "msg": "请假申请已提交，等待审批", "id": new_id}

@router.put("/leaves/{leave_id}/approve", response_model=LeaveResultOut, summary="审批请假")
def api_approve_leave(leave_id: int, body: LeaveApprove, db: Session = Depends(get_db)):
    if body.action not in ("已通过", "已驳回"):
        raise HTTPException(status_code=400, detail="action 只能是 已通过 或 已驳回")
    ok = approve_leave(db, leave_id, body.approver_id, body.action)
    if not ok:
        raise HTTPException(status_code=404, detail="请假记录不存在")
    return {"code": 0, "msg": f"审批完成：{body.action}", "id": leave_id}
