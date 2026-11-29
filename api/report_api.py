from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from api_body import report_body as bd
from db_manager import get_db
from service import psych_report_service as psych_serv
from service import report_service as serv

report_router = APIRouter()


def _handle_error(db, exc: Exception):
    """参数问题返回 400，报告不存在 404，数据库异常 500"""
    db.rollback()
    if isinstance(exc, serv.ReportNotFoundError):
        raise HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=400, detail=str(exc))
    raise HTTPException(status_code=500, detail='数据库写入失败')


@report_router.post('/全域经营', response_model=bd.ReportResp, summary='生成全域客户经营分析报告')
def 全域经营(body: bd.ReportGenReq, db=Depends(get_db)):
    try:
        return serv.generate_full_report(db, body)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)


@report_router.post('/查询', response_model=bd.ReportResp, summary='查询历史报告（列表或按 id 取全文）')
def 查询(body: bd.ReportQueryReq, db=Depends(get_db)):
    try:
        return serv.query_reports(db, body)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)


@report_router.post('/心理周报', response_model=bd.ReportResp, summary='生成学生心理健康周报')
def 心理周报(body: bd.PsychWeeklyReportGenReq, db=Depends(get_db)):
    try:
        return psych_serv.generate_psych_weekly_report(db, body)
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)
