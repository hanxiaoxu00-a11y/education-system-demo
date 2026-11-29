# -*- coding: utf-8 -*-
"""
活动报名表 的 SQLAlchemy 模型
对应 sqls/建库+建表+插入模拟数据.sql 中的 event_registration 表

说明：本表不再通过 customer_id 关联 crm_lead.id，
      而是直接存客户的身份证号、姓名和电话，
      这样即使客户信息不在 crm_lead 里也能正常报名。
"""
from sqlalchemy import Column, DateTime, Integer, String, func
from sqlalchemy.dialects.mysql import TINYINT

from db_manager import Base


class EventRegistration(Base):
    # 表名
    __tablename__ = 'event_registration'

    # 主键，自增
    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    # 逻辑删除标记：0=正常，1=已删除（查询时要过滤 is_deleted=0）
    is_deleted = Column(TINYINT, nullable=False, default=0, comment='是否删除：0否 1是')
    # 关联活动ID（event_lecture.id），必填
    event_id = Column(Integer, nullable=False, comment='关联活动ID')
    # 报名客户身份证号，必填
    customer_id_card = Column(String(18), nullable=False, comment='报名客户身份证号')
    # 报名客户姓名，必填
    customer_name = Column(String(50), nullable=False, comment='报名客户姓名')
    # 报名客户电话，必填
    customer_phone = Column(String(20), nullable=False, comment='报名客户电话')
    # 报名状态：已报名/已签到/已取消
    status = Column(String(20), nullable=False, default='已报名', comment='报名状态')
    # 创建时间，数据库默认 CURRENT_TIMESTAMP
    create_time = Column(DateTime, nullable=False, server_default=func.now(), comment='创建时间')

    def to_dict(self):
        """把对象转成字典，方便接口直接返回 JSON"""
        return {
            'id': self.id,
            'is_deleted': self.is_deleted,
            'event_id': self.event_id,
            'customer_id_card': self.customer_id_card,
            'customer_name': self.customer_name,
            'customer_phone': self.customer_phone,
            'status': self.status,
            # 时间转成字符串，避免 JSON 序列化报错
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None,
        }
