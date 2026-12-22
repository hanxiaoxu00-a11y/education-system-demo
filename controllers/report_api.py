# ==================================================================
# controllers/report_api.py — 报告接口
# ==================================================================
# 用途：提供经营、日周汇总、投诉和心理报告的生成与查询。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 周期参数、报告分派
# 工作原理：
#   1. 解析报告类型、统计周期或历史编号。
#   2. 分派报告服务，将已知异常转换为 HTTP 响应。
# ==================================================================

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from schemas import report_body as bd
from db_manager import get_db
from services import psych_report_service as psych_serv
from services import report_service as serv
report_router = APIRouter()

def invoke(fn, db, *args):
    try:
        return fn(db, *args)
    except (ValueError, SQLAlchemyError) as exc:
        db.rollback()
        if isinstance(exc, SQLAlchemyError):
            raise HTTPException(500, "数据库写入失败") from exc
        raise HTTPException(404 if isinstance(exc, serv.ReportNotFoundError) else 400, str(exc)) from exc

@report_router.post('/全域经营', response_model=bd.ReportResp, summary='生成全域客户经营分析报告')
def 全域经营(body: bd.ReportGenReq, db=Depends(get_db)):
    return invoke(serv.generate_full_report, db, body)

@report_router.post('/日报汇总_日', response_model=bd.ReportResp, summary='生成员工日报汇总（基础统计版）')
def 日报汇总_日(body: bd.BasicReportGenReq, db=Depends(get_db)):
    return invoke(serv.generate_basic_report, db, body, '日报汇总_日')

@report_router.post('/日报汇总_周', response_model=bd.ReportResp, summary='生成员工周报汇总（基础统计版）')
def 日报汇总_周(body: bd.BasicReportGenReq, db=Depends(get_db)):
    return invoke(serv.generate_basic_report, db, body, '日报汇总_周')

@report_router.post('/投诉周报', response_model=bd.ReportResp, summary='生成投诉处理周报（基础统计版）')
def 投诉周报(body: bd.BasicReportGenReq, db=Depends(get_db)):
    return invoke(serv.generate_basic_report, db, body, '投诉周报')

@report_router.post('/查询', response_model=bd.ReportResp, summary='查询历史报告（列表或按 id 取全文）')
def 查询(body: bd.ReportQueryReq, db=Depends(get_db)):
    return invoke(serv.query_reports, db, body)

@report_router.post('/心理周报', response_model=bd.ReportResp, summary='生成学生心理健康周报')
def 心理周报(body: bd.PsychWeeklyReportGenReq, db=Depends(get_db)):
    return invoke(psych_serv.generate_psych_weekly_report, db, body)
