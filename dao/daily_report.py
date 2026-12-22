# ==================================================================
# dao/daily_report.py — 组织日报查询
# ==================================================================
# 用途：为按人和部门统计日报提供人员与日期数据。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 人员匹配、周期查询
# 工作原理：
#   1. 定位员工及部门成员。
#   2. 按日期查找日报，提供员工编号到姓名的映射。
# ==================================================================

from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from models.employee_daily_report import EmployeeDailyReport
from models.org import EmployeeInfo

def find_employee(db, real_name, dept_name):
    q = db.query(EmployeeInfo).filter(EmployeeInfo.real_name == real_name, EmployeeInfo.is_deleted == 0,
        EmployeeInfo.employ_status.in_(["在职", "试用"]),)
    if dept_name:
        q = q.filter(EmployeeInfo.dept_name.like(f"%{dept_name}%"))
    return q.first()

def get_dept_members(db: Session, dept_name: str):
    return (db.query(EmployeeInfo).filter(EmployeeInfo.dept_name.like(f"%{dept_name}%"),
            EmployeeInfo.is_deleted == 0, EmployeeInfo.employ_status.in_(["在职", "试用"]),
            EmployeeInfo.user_id.isnot(None),).all())

def get_report(db: Session, employee_id: int, report_date):
    if isinstance(report_date, str):
        report_date = datetime.strptime(report_date, "%Y-%m-%d").date()
    return (db.query(EmployeeDailyReport).filter(EmployeeDailyReport.employee_id == employee_id,
            EmployeeDailyReport.report_date == report_date,).first())

def query_reports(db: Session, employee_ids: list, start=None, end=None, keyword: str = None, limit: int = 50):
    if not employee_ids:
        return []
    if start and isinstance(start, str):
        start = datetime.strptime(start, "%Y-%m-%d").date()
    if end and isinstance(end, str):
        end = datetime.strptime(end, "%Y-%m-%d").date()
    q = db.query(EmployeeDailyReport).filter(EmployeeDailyReport.employee_id.in_(employee_ids))
    if start is not None:
        q = q.filter(EmployeeDailyReport.report_date >= start)
    if end is not None:
        q = q.filter(EmployeeDailyReport.report_date <= end)
    if keyword:
        q = q.filter(EmployeeDailyReport.content.like(f"%{keyword}%"))
    return (q.order_by(EmployeeDailyReport.report_date.desc(), EmployeeDailyReport.id.desc()).limit(limit).all())

def employee_names(db: Session, employee_ids: list) -> dict:
    from models.org import EmployeeInfo
    if not employee_ids:
        return {}
    rows = (db.query(EmployeeInfo.user_id, EmployeeInfo.real_name)
        .filter(EmployeeInfo.user_id.in_(employee_ids), EmployeeInfo.is_deleted == 0).all())
    return {uid: name for uid, name in rows}
