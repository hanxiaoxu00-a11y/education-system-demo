from sqlalchemy import Column, Date, Integer, String

from db_manager import Base


class StudentEmotionLog(Base):
    """情绪打卡流水表"""

    __tablename__ = 'student_emotion_log'

    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID')
    log_date = Column(Date, nullable=False, comment='打卡日期')
    emotion_tag = Column(String(20), nullable=False, comment='情绪标签：焦虑/平稳/愉悦 等')
    emotion_score = Column(Integer, nullable=False, comment='情绪分值 0-100')
    source = Column(String(20), nullable=False, comment='来源：对话/主动打卡')
    remark = Column(String(255), comment='备注')
