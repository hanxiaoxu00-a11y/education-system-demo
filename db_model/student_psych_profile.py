from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.mysql import TINYINT

from db_manager import Base


class StudentPsychProfile(Base):
    """学生心理健康画像表（长期情绪状态）"""

    __tablename__ = 'student_psych_profile'

    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, unique=True, comment='学生 ID（唯一）')
    latest_emotion_tag = Column(String(20), comment='最新情绪标签：焦虑/平稳 等')
    emotion_score = Column(TINYINT, comment='情绪分值 0-100')
    last_interaction_time = Column(DateTime, comment='最近一次交互时间')
    emotion_history = Column(Text, comment='历史情绪波动数据（JSON 字符串）')
    update_time = Column(DateTime, comment='更新时间')
