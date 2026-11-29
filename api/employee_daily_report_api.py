from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from api_body.employee_daily_report_body import (
    EmployeeDailyReportRead, EmployeeDailyReportCreate, EmployeeDailyReportUpdate
)
from dao.employee_daily_report_dao import (
    get_report_by_id, get_reports, create_report, delete_report, update_report
)
from db_manager import get_db
from utils.page import get_current_user_id

employee_daily_report_router = APIRouter()


# ============================================================
# 接口1：根据 id 查询单条员工日报
# 请求示例：GET /employee_daily_report/1  （请求头需带 x-user-id）
# ============================================================
@employee_daily_report_router.get(
    '/{report_id}',
    response_model=EmployeeDailyReportRead,
    summary="查询单条员工日报",
    description="根据日报编号查询员工日报详情"
)
def read_report(
        report_id: int,
        db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)
):
    report = get_report_by_id(db, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail='员工日报不存在')
    return report


# ============================================================
# 接口2：查询员工日报列表 + 分页 + 筛选
# 请求示例：GET /employee_daily_report/?employee_id=2&report_date=2026-11-27&page=1&page_size=10  （请求头需带 x-user-id）
# ============================================================
@employee_daily_report_router.get(
    '/',
    response_model=list[EmployeeDailyReportRead],
    summary="查询员工日报列表",
    description="支持按员工ID筛选、按日报日期筛选，带分页"
)
def read_reports(
        employee_id: int | None = None,
        report_date: str | None = None,
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=10, ge=1, le=100),
        db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)
):
    result = get_reports(
        db,
        employee_id=employee_id,
        report_date=report_date,
        page=page,
        page_size=page_size
    )
    return result


# ============================================================
# 接口3：新增员工日报
# 请求示例：POST /employee_daily_report/  （请求头需带 x-user-id: 2）
# 请求体：{"report_date":"2026-11-27","content":"【今日进展】电话回访6位家长，2位确定参加开放日。"}
# 规则：employee_id 可选传，不传则用请求头 x-user-id 的值
# ============================================================
@employee_daily_report_router.post(
    '/',
    response_model=EmployeeDailyReportRead,
    status_code=201,
    summary="新增员工日报",
    description="提交员工日报。员工ID可选，不传则由请求头x-user-id自动填充；日报编号由数据库自动生成"
)
def add_report(
        report_data: EmployeeDailyReportCreate,
        db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)
):
    try:
        # 把请求体转成字典
        data = report_data.model_dump()
        # 如果前端没传员工ID，就用当前登录员工的ID（从请求头 x-user-id 读取）
        if data.get('employee_id') is None:
            data['employee_id'] = current_user_id
        report = create_report(db, data)
        db.commit()
        db.refresh(report)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail='新增失败，数据不符合约束')
    except SQLAlchemyError:
        db.rollback()
        raise
    return report


# ============================================================
# 接口4：删除员工日报（物理删除）
# 请求示例：DELETE /employee_daily_report/1  （请求头需带 x-user-id）
# ============================================================
@employee_daily_report_router.delete(
    '/{report_id}',
    status_code=200,
    summary="删除员工日报",
    description="物理删除，直接从数据库中删除该日报记录"
)
def remove_report(
        report_id: int,
        db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)
):
    try:
        report = get_report_by_id(db, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail='员工日报不存在')
        delete_report(db, report)
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise
    return {'detail': '员工日报删除成功'}


# ============================================================
# 接口5：修改员工日报（PATCH 部分修改）
# 请求示例：PATCH /employee_daily_report/1  请求体：{"content":"今日跟进了5个客户，2个已签约"}  （请求头需带 x-user-id）
# ============================================================
@employee_daily_report_router.patch(
    "/{report_id}",
    response_model=EmployeeDailyReportRead,
    summary="修改员工日报",
    description="部分修改，只传要改的字段即可"
)
def modify_report(
        report_id: int,
        report_data: EmployeeDailyReportUpdate,
        db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)
):
    try:
        report = get_report_by_id(db, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="员工日报不存在")

        # 只取前端明确传了的字段
        data = report_data.model_dump(exclude_unset=True)

        # 这些是 NOT NULL 字段，不能被清空成 null
        for required_field in ("employee_id", "report_date", "content"):
            if required_field in data and data[required_field] is None:
                raise HTTPException(status_code=422, detail=f"{required_field} 不能为 null")

        report = update_report(db, report, data)
        db.commit()
        db.refresh(report)
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="修改失败，数据不符合约束")
    except SQLAlchemyError:
        db.rollback()
        raise
    return report
