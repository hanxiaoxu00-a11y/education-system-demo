from sqlalchemy.orm import Session

from db_model.employee_daily_report_model import EmployeeDailyReport


# 根据 id 查询单条员工日报
def get_report_by_id(db: Session, report_id: int):
    return db.query(EmployeeDailyReport).filter(EmployeeDailyReport.id == report_id).first()


# 查询员工日报列表 + 分页 + 筛选
# 支持按员工ID筛选、按日报日期筛选
def get_reports(
        db: Session,
        employee_id: int | None = None,
        report_date: str | None = None,
        page: int = 1,
        page_size: int = 10
):
    # 基础查询
    query = db.query(EmployeeDailyReport)

    # 按员工ID筛选
    if employee_id is not None:
        query = query.filter(EmployeeDailyReport.employee_id == employee_id)

    # 按日报日期筛选
    if report_date:
        query = query.filter(EmployeeDailyReport.report_date == report_date)

    # 计算跳过多少条
    offset = (page - 1) * page_size

    # 执行查询：按日报日期降序（最新的在前），再分页
    result = (
        query
        .order_by(EmployeeDailyReport.report_date.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )
    return result


# 新增员工日报
# report_data 是一个字典（已包含 employee_id，由 API 层从请求头填充）
def create_report(db: Session, report_data: dict):
    report = EmployeeDailyReport(**report_data)
    db.add(report)
    db.flush()  # 预执行，拿到自增 id
    return report


# 删除员工日报（物理删除，直接从数据库删掉）
def delete_report(db: Session, report: EmployeeDailyReport):
    db.delete(report)
    db.flush()


# 修改员工日报（只改前端传了的字段）
def update_report(db: Session, report: EmployeeDailyReport, data: dict):
    for field, value in data.items():
        setattr(report, field, value)
    db.flush()
    return report
