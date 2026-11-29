from sqlalchemy import Column, Date, DateTime, Integer, String, Text

from db_manager import Base


class EmployeeDailyReport(Base):
    """员工日报表"""

    __tablename__ = 'employee_daily_report'

    id = Column(Integer, primary_key=True, comment='主键')
    employee_id = Column(Integer, nullable=False, comment='员工 ID（sys_user.id）')
    report_date = Column(Date, nullable=False, comment='日报所属日期')
    content = Column(Text, nullable=False, comment='结构化后的日报文本')
    create_time = Column(DateTime, comment='创建时间')
