# -*- coding: utf-8 -*-
"""
活动与讲座表 的 SQLAlchemy 模型
对应 sqls/建库+建表+插入模拟数据.sql 中的 event_lecture 表
"""
from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.dialects.mysql import TINYINT

from db_manager import Base


class EventLecture(Base):
    # 表名
    __tablename__ = 'event_lecture'

    # 主键，自增
    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    # 逻辑删除标记：0=正常，1=已删除（查询时要过滤 is_deleted=0）
    is_deleted = Column(TINYINT, nullable=False, default=0, comment='是否删除：0否 1是')
    # 活动/讲座名称，必填
    event_name = Column(String(100), nullable=False, comment='活动/讲座名称')
    # 类型：线上/线下
    event_type = Column(String(20), nullable=True, comment='类型：线上/线下')
    # 开始时间，必填
    start_time = Column(DateTime, nullable=False, comment='开始时间')
    # 地点或线上链接
    location = Column(String(255), nullable=True, comment='地点或线上链接')
    # 最大报名人数
    max_participants = Column(Integer, nullable=True, comment='最大报名人数')
    # 当前报名人数
    current_participants = Column(Integer, nullable=False, default=0, comment='当前报名人数')

    def to_dict(self):
        """把对象转成字典，方便接口直接返回 JSON"""
        return {
            'id': self.id,
            'is_deleted': self.is_deleted,
            'event_name': self.event_name,
            'event_type': self.event_type,
            # 时间转成字符串，避免 JSON 序列化报错
            'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S') if self.start_time else None,
            'location': self.location,
            'max_participants': self.max_participants,
            'current_participants': self.current_participants,
        }
