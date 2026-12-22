# ==================================================================
# controllers/student_agent_api.py — 学生服务接口
# ==================================================================
# 用途：接收学生事务、专项对话、审批和提醒请求。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 学生身份、事务申请、会话动作
# 工作原理：
#   1. 区分多轮对话与普通业务操作。
#   2. 对话交给 respond，其余调用学生服务并处理异常。
# ==================================================================

from core.auth import principal
from services.student_dialogue import respond
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from db_manager import get_db
from services import student_agent_service as serv
from schemas import student_agent_body as bd
student_agent_router = APIRouter()

def invoke(fn, db, *args):
    try:
        return fn(db, *args)
    except (ValueError, SQLAlchemyError) as exc:
        db.rollback()
        if isinstance(exc, SQLAlchemyError):
            raise HTTPException(500, "数据库写入失败") from exc
        raise HTTPException(404 if isinstance(exc, serv.StudentNotFoundError) else 400, str(exc)) from exc

@student_agent_router.post('/请假', response_model=bd.StudentAgentResp, summary='提交请假申请')
def 请假(body: bd.LeaveReq, db=Depends(get_db)):
    return invoke(serv.submit_leave, db, body)

@student_agent_router.post('/心理关怀', response_model=bd.StudentAgentResp, summary='心理关怀记录与高危预警')
def 心理关怀(body: bd.CareTurn, user=Depends(principal), db=Depends(get_db)):
    return respond(db, user.id, "care", body)

@student_agent_router.post('/投诉或建议', response_model=bd.StudentAgentResp, summary='提交投诉或建议工单')
def 投诉或建议(body: bd.ComplaintTurn, user=Depends(principal), db=Depends(get_db)):
    return respond(db, user.id, "complaint", body)

@student_agent_router.post('/学业考务', response_model=bd.StudentAgentResp, summary='查询本人成绩与学业节点')
def 学业考务(body: bd.StudentBaseReq, db=Depends(get_db)):
    return invoke(serv.get_academic, db, body.student_id)

@student_agent_router.post('/进度追踪', response_model=bd.StudentAgentResp, summary='查询本人各类事项进度')
def 进度追踪(body: bd.StudentBaseReq, db=Depends(get_db)):
    return invoke(serv.get_progress, db, body.student_id)

@student_agent_router.post('/工单处理', response_model=bd.StudentAgentResp, summary='老师处理工单，已解决时邮件通知')
def 工单处理(body: bd.TicketHandleReq, db=Depends(get_db)):
    return invoke(serv.handle_ticket, db, body)

@student_agent_router.post('/发送学业提醒', response_model=bd.StudentAgentResp, summary='扫描临近学业节点并邮件提醒')
def 发送学业提醒(hours: int = 24, db=Depends(get_db)):
    return invoke(serv.send_academic_reminders, db, hours)

@student_agent_router.post('/待审批列表', response_model=bd.StudentAgentResp, summary='班主任待审批申请列表')
def 待审批列表(body: bd.PendingReq, db=Depends(get_db)):
    return invoke(serv.pending_services, db, body.approver_id)

@student_agent_router.post('/审批', response_model=bd.StudentAgentResp, summary='班主任审批，结果邮件通知学生')
def 审批(body: bd.ApproveReq, db=Depends(get_db)):
    return invoke(serv.approve_service, db, body)
