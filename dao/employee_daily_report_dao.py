# ==================================================================
# dao/employee_daily_report_dao.py — 日报数据访问
# ==================================================================
# 用途：封装员工日报的单条读写与列表查询。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 主键查询、分页
# 工作原理：
#   1. 按编号定位或按员工和日期筛选。
#   2. 读取分页结果或执行日报变更。
# ==================================================================

from sqlalchemy.orm import Session
from models.employee_daily_report import EmployeeDailyReport

def get_report_by_id(db: Session, report_id: int):
    return db.query(EmployeeDailyReport).filter(EmployeeDailyReport.id == report_id).first()

def get_reports(db: Session, employee_id: int | None = None, report_date: str | None = None, page: int = 1,
        page_size: int = 10):
    query = db.query(EmployeeDailyReport)
    if employee_id is not None:
        query = query.filter(EmployeeDailyReport.employee_id == employee_id)
    if report_date:
        query = query.filter(EmployeeDailyReport.report_date == report_date)
    offset = (page - 1) * page_size
    return query.order_by(EmployeeDailyReport.report_date.desc()).offset(offset).limit(page_size).all()

def create_report(db: Session, report_data: dict):
    report = EmployeeDailyReport(**report_data)
    db.add(report)
    db.flush()  # 预执行，拿到自增 id
    return report

def delete_report(db: Session, report: EmployeeDailyReport):
    db.delete(report)
    db.flush()

def update_report(db: Session, report: EmployeeDailyReport, data: dict):
    for field, value in data.items():
        setattr(report, field, value)
    db.flush()
    return report
