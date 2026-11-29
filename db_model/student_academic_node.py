from sqlalchemy import Column, DateTime, Integer, SmallInteger, String

from db_manager import Base


class StudentAcademicNode(Base):
    """学业节点表（考试/DDL/答辩等可提醒时间点）"""

    __tablename__ = 'student_academic_node'

    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID')
    node_type = Column(String(20), nullable=False, comment='节点类型：考试/DDL/答辩 等')
    title = Column(String(100), nullable=False, comment='节点标题')
    course_name = Column(String(50), comment='所属课程')
    node_time = Column(DateTime, nullable=False, comment='节点时间')
    reminded = Column(SmallInteger, nullable=False, default=0, comment='是否已提醒：0 否/1 是')
