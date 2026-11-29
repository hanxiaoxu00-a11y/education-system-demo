from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.mysql import TINYINT

from db_manager import Base


class StudentFeedbackTicket(Base):
    """售后反馈工单表（投诉与建议）"""

    __tablename__ = 'student_feedback_ticket'

    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID')
    content = Column(String(255), nullable=False, comment='投诉/反馈内容摘要')
    detail = Column(Text, comment='详细反馈内容')
    status = Column(String(20), nullable=False, default='待处理', comment='处理进度：待处理/处理中/已解决')
    solution = Column(Text, comment='最终解决方案')
    process_history = Column(Text, comment='处理过程记录（JSON/文本）')
    is_notified = Column(TINYINT, nullable=False, default=0, comment='是否已通知学生：0 否/1 是')
    create_time = Column(DateTime, comment='创建时间')
    update_time = Column(DateTime, comment='更新时间')
