from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from db_manager import get_db
from service import student_agent_service as serv
from api_body import student_agent_body as bd

student_agent_router = APIRouter()


def _handle_error(db, exc: Exception):
    """学生不存在返回 404，其它参数问题返回 400，数据库异常返回 500"""
    db.rollback()
    if isinstance(exc, serv.StudentNotFoundError):
        raise HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=400, detail=str(exc))
    raise HTTPException(status_code=500, detail='数据库写入失败')


@student_agent_router.post('/请假', response_model=bd.StudentAgentResp, summary='提交请假申请')
def 请假(body: bd.LeaveReq, db=Depends(get_db)):
    try:
        return serv.submit_leave(db, body)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)


@student_agent_router.post('/心理关怀', response_model=bd.StudentAgentResp, summary='心理关怀记录与高危预警')
def 心理关怀(body: bd.PsychologyReq, db=Depends(get_db)):
    try:
        return serv.handle_psychology(db, body)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)


@student_agent_router.post('/投诉或建议', response_model=bd.StudentAgentResp, summary='提交投诉或建议工单')
def 投诉或建议(body: bd.FeedbackReq, db=Depends(get_db)):
    try:
        return serv.submit_feedback(db, body)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)


@student_agent_router.post('/学业考务', response_model=bd.StudentAgentResp, summary='查询本人成绩与学业节点')
def 学业考务(body: bd.StudentBaseReq, db=Depends(get_db)):
    try:
        return serv.get_academic(db, body.student_id)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)


@student_agent_router.post('/进度追踪', response_model=bd.StudentAgentResp, summary='查询本人各类事项进度')
def 进度追踪(body: bd.StudentBaseReq, db=Depends(get_db)):
    try:
        return serv.get_progress(db, body.student_id)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)


@student_agent_router.post('/工单处理', response_model=bd.StudentAgentResp, summary='老师处理工单，已解决时邮件通知')
def 工单处理(body: bd.TicketHandleReq, db=Depends(get_db)):
    try:
        return serv.handle_ticket(db, body)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)


@student_agent_router.post('/发送学业提醒', response_model=bd.StudentAgentResp, summary='扫描临近学业节点并邮件提醒')
def 发送学业提醒(hours: int = 24, db=Depends(get_db)):
    try:
        return serv.send_academic_reminders(db, hours)
    except SQLAlchemyError as exc:
        _handle_error(db, exc)


@student_agent_router.post('/待审批列表', response_model=bd.StudentAgentResp, summary='班主任待审批申请列表')
def 待审批列表(body: bd.PendingReq, db=Depends(get_db)):
    try:
        return serv.pending_services(db, body.approver_id)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)


@student_agent_router.post('/审批', response_model=bd.StudentAgentResp, summary='班主任审批，结果邮件通知学生')
def 审批(body: bd.ApproveReq, db=Depends(get_db)):
    try:
        return serv.approve_service(db, body)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)

