from sqlalchemy import Column, DateTime, Integer, Numeric, String

from db_manager import Base


class StudentScore(Base):
    """学生成绩表"""

    __tablename__ = 'student_score'

    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID')
    course_name = Column(String(50), nullable=False, comment='课程名称')
    score = Column(Numeric(5, 2), nullable=False, comment='成绩（支持小数）')
    semester = Column(String(20), comment='学期')
    create_time = Column(DateTime, comment='创建时间')
