from sqlalchemy import Column, Integer, String, Date, Text, DateTime, func

from db_manager import Base


class EmployeeDailyReport(Base):
    """员工日报表（只映射表结构，不改表）"""
    __tablename__ = 'employee_daily_report'

    id = Column(Integer, primary_key=True, autoincrement=True)
    employee_id = Column(Integer, nullable=False, comment="员工ID（sys_user.id）")
    report_date = Column(Date, nullable=False, comment="日报所属日期")
    content = Column(Text, nullable=False, comment="结构化日报文本")
    create_time = Column(DateTime, server_default=func.now(), nullable=False, comment="创建时间")