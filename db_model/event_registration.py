from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from db_manager import Base


class EventRegistration(Base):
    """活动报名表（记录客户报名情况）"""

    __tablename__ = 'event_registration'

    id = Column(Integer, primary_key=True, comment='主键')
    event_id = Column(Integer, ForeignKey('event_lecture.id'), nullable=False,
                      comment='关联活动 ID（event_lecture.id）')
    customer_id = Column(Integer, nullable=False, comment='报名客户 ID')
    status = Column(String(20), nullable=False, default='已报名',
                    comment='报名状态：已报名/已取消/已签到')
    create_time = Column(DateTime, comment='创建时间')
