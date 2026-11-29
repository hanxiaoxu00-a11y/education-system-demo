from sqlalchemy import Column, DateTime, Integer, String

from db_manager import Base


class EventLecture(Base):
    """活动与讲座表（活动报名与查询）"""

    __tablename__ = 'event_lecture'

    id = Column(Integer, primary_key=True, comment='主键')
    event_name = Column(String(100), nullable=False, comment='活动/讲座名称')
    event_type = Column(String(20), comment='类型：线上/线下')
    start_time = Column(DateTime, nullable=False, comment='开始时间')
    location = Column(String(200), comment='地点或线上链接')
    max_participants = Column(Integer, comment='最大报名人数')
    current_participants = Column(Integer, default=0, comment='当前报名人数')
