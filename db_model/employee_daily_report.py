from sqlalchemy import Column, Integer, String, Text, Date, DateTime, text

from db_manager import Base, engine


# 员工日报表（对应 SQL 中的 employee_daily_report 表）
# 存储员工的工作汇报内容、提交时间
class EmployeeDailyReport(Base):
    __tablename__ = 'employee_daily_report'
    __table_args__ = {'comment': '员工日报表'}

    # 主键，自增
    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment='主键'
    )

    # 员工ID（关联 sys_user.id），NOT NULL
    employee_id = Column(
        Integer,
        nullable=False,
        index=True,
        comment='员工ID（关联 sys_user.id）'
    )

    # 日报所属日期，NOT NULL
    report_date = Column(
        Date,
        nullable=False,
        comment='日报所属日期'
    )

    # 结构化后的日报文本，NOT NULL
    content = Column(
        Text,
        nullable=False,
        comment='结构化后的日报文本'
    )

    # 创建时间：数据库自动填
    create_time = Column(
        DateTime,
        nullable=False,
        server_default=text('CURRENT_TIMESTAMP'),
        comment='创建时间'
    )


if __name__ == '__main__':
    Base.metadata.create_all(engine)
