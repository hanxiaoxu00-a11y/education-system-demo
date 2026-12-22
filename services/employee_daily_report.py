# ==================================================================
# services/employee_daily_report.py — 日报记录服务
# ==================================================================
# 用途：封装日报详情、列表、录入、局部修改和删除。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 字段补全、部分更新
# 工作原理：
#   1. 新增时补齐员工编号并复用 daily_report.create_report。
#   2. 更新时过滤未提交字段，检查必填列并在事务内保存。
# ==================================================================

from core.transactions import write_operation
from core.errors import BusinessError
from dao.employee_daily_report_dao import (get_report_by_id, get_reports, delete_report, update_report)
from services.daily_report import create_report

def read_report(report_id, db, current_user_id):
    report = get_report_by_id(db, report_id)
    if report is None:
        raise BusinessError(status_code=404, detail='员工日报不存在')
    return report

def read_reports(employee_id, report_date, page, page_size, db, current_user_id):
    return get_reports(db, employee_id=employee_id, report_date=report_date, page=page, page_size=page_size)

def add_report(report_data, db, current_user_id):
    data = report_data.model_dump()
    data["employee_id"] = data.get("employee_id") or current_user_id
    rid, _ = create_report(db, **data)
    return get_report_by_id(db, rid)

def remove_report(report_id, db, current_user_id):
    with write_operation(db, "删除"):
        report = read_report(report_id, db, current_user_id)
        delete_report(db, report)
    return {'detail': '员工日报删除成功'}

def modify_report(report_id, report_data, db, current_user_id):
    with write_operation(db, "修改"):
        report = read_report(report_id, db, current_user_id)
        data = report_data.model_dump(exclude_unset=True)
        # 这些是 NOT NULL 字段，不能被清空成 null
        for required_field in ("employee_id", "report_date", "content"):
            if required_field in data and data[required_field] is None:
                raise BusinessError(status_code=422, detail=f"{required_field} 不能为 null")
        report = update_report(db, report, data)
    return report
