from sqlalchemy import Column, Integer, String, Text, DateTime, text

from db_manager import Base, engine


# 意向客户表（对应 SQL 中的 crm_lead 表）
# 记录客户基本信息、跟进记录及当前状态
class CrmLead(Base):
    __tablename__ = 'crm_lead'
    __table_args__ = {'comment': '意向客户表'}

    # 主键，自增
    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment='主键'
    )

    # 客户姓名（家长或学生本人），NOT NULL
    customer_name = Column(
        String(50),
        nullable=False,
        comment='客户姓名（家长或学生本人）'
    )

    # 联系方式（手机号）
    contact_info = Column(
        String(50),
        nullable=True,
        comment='联系方式（手机号）'
    )

    # 客户背景与档案（年龄/学历/意向国家/预算）
    background_info = Column(
        Text,
        nullable=True,
        comment='客户背景与档案'
    )

    # 历史跟进记录（按时间倒序的长文本）
    follow_up_history = Column(
        Text,
        nullable=True,
        comment='历史跟进记录'
    )

    # 流转状态：新增意向/跟进中/已签约/已流失
    # 默认值 '新增意向'
    status = Column(
        String(20),
        nullable=False,
        default='新增意向',
        server_default=text("'新增意向'"),
        comment='流转状态：新增意向/跟进中/已签约/已流失'
    )

    # 来源渠道：官网/公众号/开放日/转介绍/电话
    source_channel = Column(
        String(30),
        nullable=True,
        comment='来源渠道'
    )

    # 负责员工ID（关联 sys_user.id），NOT NULL
    owner_employee_id = Column(
        Integer,
        nullable=False,
        index=True,
        comment='负责员工ID（关联 sys_user.id）'
    )

    # 创建时间：数据库自动填
    create_time = Column(
        DateTime,
        nullable=False,
        server_default=text('CURRENT_TIMESTAMP'),
        comment='创建时间'
    )

    # 更新时间：修改时自动刷新
    update_time = Column(
        DateTime,
        nullable=False,
        server_default=text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'),
        comment='更新时间'
    )


if __name__ == '__main__':
    Base.metadata.create_all(engine)
