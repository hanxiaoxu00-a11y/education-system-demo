# ==================================================================
# controllers/employee_daily_report_api.py — 日报记录接口
# ==================================================================
# 用途：按日报编号或筛选条件管理员工日报。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 路径参数、分页、PATCH
# 工作原理：
#   1. 接收员工身份、分页条件或修改字段。
#   2. 调用日报记录服务并返回单条或列表。
# ==================================================================

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from schemas.employee_daily_report_body import (
    EmployeeDailyReportRead, EmployeeDailyReportCreate, EmployeeDailyReportUpdate)
from services import employee_daily_report as business
from db_manager import get_db
from core.utils.page import get_current_user_id
employee_daily_report_router = APIRouter()

@employee_daily_report_router.get('/{report_id}', response_model=EmployeeDailyReportRead, summary="查询单条员工日报",
    description="根据日报编号查询员工日报详情")

def read_report(report_id: int, db: Session = Depends(get_db), current_user_id: int = Depends(get_current_user_id)):
    return business.read_report(report_id, db, current_user_id)

@employee_daily_report_router.get('/', response_model=list[EmployeeDailyReportRead], summary="查询员工日报列表",
    description="支持按员工ID筛选、按日报日期筛选，带分页")

def read_reports(employee_id: int | None = None, report_date: str | None = None,
        page: int = Query(default=1, ge=1), page_size: int = Query(default=10, ge=1, le=100),
        db: Session = Depends(get_db), current_user_id: int = Depends(get_current_user_id)):
    return business.read_reports(employee_id, report_date, page, page_size, db, current_user_id)
# 请求体：{"report_date":"2026-11-27","content":"【今日进展】电话回访6位家长，2位确定参加开放日。"}
@employee_daily_report_router.post('/', response_model=EmployeeDailyReportRead, status_code=201,
    summary="新增员工日报", description="提交员工日报。员工ID可选，不传则由请求头x-user-id自动填充；日报编号由数据库自动生成")

def add_report(report_data: EmployeeDailyReportCreate, db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)):
    return business.add_report(report_data, db, current_user_id)

@employee_daily_report_router.delete('/{report_id}', status_code=200, summary="删除员工日报",
    description="物理删除，直接从数据库中删除该日报记录")

def remove_report(report_id: int, db: Session = Depends(get_db), current_user_id: int = Depends(get_current_user_id)):
    return business.remove_report(report_id, db, current_user_id)

@employee_daily_report_router.patch("/{report_id}", response_model=EmployeeDailyReportRead, summary="修改员工日报",
    description="部分修改，只传要改的字段即可")

def modify_report(report_id: int, report_data: EmployeeDailyReportUpdate, db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)):
    return business.modify_report(report_id, report_data, db, current_user_id)
