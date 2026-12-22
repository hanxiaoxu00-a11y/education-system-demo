# ==================================================================
# dao/report_sources.py — 汇总报告数据源
# ==================================================================
# 用途：为日报统计和投诉分析提供业务记录。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 统计周期、处理履历
# 工作原理：
#   1. 按时间范围检索人员、日报和工单。
#   2. 区分新增、解决、待办及超期记录。
# ==================================================================

from datetime import date
from sqlalchemy.orm import Session
from models.care import StudentFeedbackTicket
from models.employee_daily_report import EmployeeDailyReport
from models.org import EmployeeInfo

def _get_reports(db: Session, start: date, end: date, end_inclusive: bool = True):
    end_condition = (EmployeeDailyReport.report_date <= end if end_inclusive
                     else EmployeeDailyReport.report_date < end)
    return (db.query(EmployeeDailyReport, EmployeeInfo).select_from(EmployeeDailyReport)
        .join(EmployeeInfo, EmployeeInfo.user_id == EmployeeDailyReport.employee_id).filter(
            EmployeeDailyReport.report_date >= start, end_condition, EmployeeInfo.is_deleted == 0,)
        .order_by(EmployeeDailyReport.report_date.desc(), EmployeeInfo.dept_name).all())

def active_members(db):
    return (db.query(EmployeeInfo).filter(EmployeeInfo.is_deleted == 0, EmployeeInfo.user_id.isnot(None)).all())

def _count(db: Session, start=None, end=None, status=None) -> int:
    q = db.query(StudentFeedbackTicket)
    if start is not None:
        q = q.filter(StudentFeedbackTicket.create_time >= start)
    if end is not None:
        q = q.filter(StudentFeedbackTicket.create_time <= end)
    if status is not None:
        q = q.filter(StudentFeedbackTicket.status == status)
    return q.count()

def _count_resolved_in(db: Session, start, end) -> int:
    return (db.query(StudentFeedbackTicket).filter(StudentFeedbackTicket.status == "已解决",
                StudentFeedbackTicket.update_time >= start, StudentFeedbackTicket.update_time <= end).count())

def tickets_in_range(db, start, end, status, limit):
    q = (db.query(StudentFeedbackTicket).filter(StudentFeedbackTicket.create_time >= start,
                StudentFeedbackTicket.create_time <= end))
    if status:
        q = q.filter(StudentFeedbackTicket.status == status)
    return q.order_by(StudentFeedbackTicket.id.desc()).limit(limit).all()

def operator_departments(db):
    return (db.query(EmployeeInfo.real_name, EmployeeInfo.dept_name).filter(EmployeeInfo.is_deleted == 0).all())

def handled_tickets(db, end, start):
    return (db.query(StudentFeedbackTicket).filter(StudentFeedbackTicket.create_time >= start,
                StudentFeedbackTicket.create_time <= end).all())

def pending_tickets(db, limit):
    return (db.query(StudentFeedbackTicket).filter(StudentFeedbackTicket.status == "待处理")
        .order_by(StudentFeedbackTicket.create_time.asc()).limit(limit).all())

def new_in_period(db, end_dt, start_dt):
    return (db.query(StudentFeedbackTicket).filter(StudentFeedbackTicket.create_time >= start_dt,
                StudentFeedbackTicket.create_time < end_dt).order_by(StudentFeedbackTicket.id.desc()).all())

def resolved_in_period(db, end_dt, start_dt):
    return (db.query(StudentFeedbackTicket).filter(StudentFeedbackTicket.status == '已解决',
                StudentFeedbackTicket.update_time >= start_dt, StudentFeedbackTicket.update_time < end_dt).count())

def tickets_with_history(db):
    return (db.query(StudentFeedbackTicket) .filter(StudentFeedbackTicket.process_history.isnot(None)) .all())

def overdue_tickets(db, threshold):
    return (db.query(StudentFeedbackTicket).filter(StudentFeedbackTicket.status != '已解决',
                StudentFeedbackTicket.create_time < threshold)
        .order_by(StudentFeedbackTicket.create_time.asc()).limit(50).all())
