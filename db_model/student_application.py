from sqlalchemy import Column, DateTime, Integer, String

from db_manager import Base


class StudentApplication(Base):
    """留学申请进度表"""

    __tablename__ = 'student_application'

    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID')
    stage = Column(String(20), nullable=False, comment='申请阶段：准备/递交/等待 等')
    status = Column(String(20), nullable=False, comment='阶段状态：进行中/已完成/已截止')
    progress_note = Column(String(255), comment='当前进度备注')
    update_time = Column(DateTime, comment='更新时间')
