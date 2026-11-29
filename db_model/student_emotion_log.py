from sqlalchemy import Column, Date, Integer, String, Text
from sqlalchemy.dialects.mysql import TINYINT

from db_manager import Base


class StudentEmotionLog(Base):
    """情绪打卡流水表"""

    __tablename__ = 'student_emotion_log'

    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID')
    log_date = Column(Date, nullable=False, comment='打卡日期')
    emotion_tag = Column(String(20), nullable=False, comment='情绪标签：焦虑/平稳/愉悦 等')
    emotion_score = Column(TINYINT, nullable=False, comment='情绪分值 0-100')
    source = Column(String(20), nullable=False, comment='来源：对话/主动打卡')
    remark = Column(String(255), comment='备注')
    risk_level = Column(String(10), nullable=True, comment='风险等级：高/中/低（B 阶段结构化落库，可空兼容历史数据）')
    risk_dimensions = Column(Text, nullable=True, comment='风险维度 JSON 数组：学业压力/孤独感/文化冲突/睡眠食欲异常/绝望感/人际困扰')
