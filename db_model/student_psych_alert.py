from sqlalchemy import Column, DateTime, Integer, String, Text

from db_manager import Base


class StudentPsychAlert(Base):
    """心理预警表（触发高危预警明细）

    teacher_id 由 class_headteacher 映射分配跟进老师。
    """

    __tablename__ = 'student_psych_alert'

    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID')
    trigger_reason = Column(Text, nullable=False, comment='触发原因（AI 提取的关键词或原句）')
    risk_level = Column(String(10), nullable=False, comment='风险等级：高/中/低')
    status = Column(String(20), nullable=False, default='未处理', comment='处理状态：未处理/跟进中/已解除')
    teacher_id = Column(Integer, comment='负责跟进的老师 ID（sys_user.id）')
    create_time = Column(DateTime, comment='创建时间')
