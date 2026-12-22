# ==================================================================
# models/care.py — 关怀与反馈模型
# ==================================================================
# 用途：映射情绪日志、反馈工单、心理预警、画像和对话轮次。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 情绪记录、预警、会话流水
# 工作原理：
#   1. 为不同记录声明对应字段和约束。
#   2. 供对话、工单与周报模块读写相关记录。
# ==================================================================

from sqlalchemy import BigInteger, Column, Date, DateTime, Integer, JSON, String, Text, UniqueConstraint
from db_manager import Base
from sqlalchemy.dialects.mysql import TINYINT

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
    profile_snapshot = Column(JSON)
    session_id = Column(String(64))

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
    conversation_history = Column(JSON)
    session_id = Column(String(64))

class StudentPsychAlert(Base):
    """心理预警表（触发高危预警明细）"""
    __tablename__ = 'student_psych_alert'
    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID')
    trigger_reason = Column(Text, nullable=False, comment='触发原因（AI 提取的关键词或原句）')
    risk_level = Column(String(10), nullable=False, comment='风险等级：高/中/低')
    status = Column(String(20), nullable=False, default='未处理', comment='处理状态：未处理/跟进中/已解除')
    teacher_id = Column(Integer, comment='负责跟进的老师 ID（sys_user.id）')
    create_time = Column(DateTime, comment='创建时间')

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
    profile_json = Column(JSON)
    version = Column(Integer, nullable=False, default=0, server_default="0")

class DialogueTurn(Base):
    __tablename__ = 'student_dialogue_turn'
    __table_args__ = (UniqueConstraint('student_id','topic','session_id','request_id'),
                      UniqueConstraint('student_id','topic','session_id','turn_no'),
                      {'mysql_charset':'utf8mb4','mysql_collate':'utf8mb4_bin'})
    id = Column(BigInteger().with_variant(Integer, 'sqlite'), primary_key=True)
    student_id = Column(Integer, nullable=False)
    topic = Column(String(16), nullable=False)
    session_id = Column(String(64), nullable=False)
    request_id = Column(String(64), nullable=False)
    turn_no = Column(Integer, nullable=False)
    payload = Column(JSON, nullable=False)
    created_at = Column(DateTime, nullable=False)
