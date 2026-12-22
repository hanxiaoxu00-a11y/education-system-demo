# ==================================================================
# models/employee_daily_report.py — 员工日报模型
# ==================================================================
# 用途：定义日报作者、所属日期和正文的存储字段。
# 难度：⭐（1 星）
# ==================================================================
# 核心概念：
#   - 员工编号、报告日期
# 工作原理：
#   1. 将日报字段映射到 EmployeeDailyReport。
#   2. 供日报管理与汇总查询使用。
# ==================================================================

from sqlalchemy import Column, Integer, String, Text, Date, DateTime, text
from db_manager import Base, engine

class EmployeeDailyReport(Base):
    __tablename__ = 'employee_daily_report'
    __table_args__ = {'comment': '员工日报表'}
    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    employee_id = Column(Integer, nullable=False, index=True, comment='员工ID（关联 sys_user.id）')
    report_date = Column(Date, nullable=False, comment='日报所属日期')
    content = Column(Text, nullable=False, comment='结构化后的日报文本')
    create_time = Column(DateTime, nullable=False, server_default=text('CURRENT_TIMESTAMP'), comment='创建时间')
if __name__ == '__main__':
    Base.metadata.create_all(engine)
