from sqlalchemy import Column, DateTime, Integer, String

from db_manager import Base


class ClassHeadteacher(Base):
    """班级-班主任映射表

    key 是 class_name（= sys_user.department），值是 teacher_id（sys_user.id）。
    请假审批人和心理高危跟进老师均由此表确定。
    """

    __tablename__ = 'class_headteacher'

    id = Column(Integer, primary_key=True, comment='主键')
    class_name = Column(String(50), nullable=False, unique=True, comment='班级（对应 sys_user.department）')
    teacher_id = Column(Integer, nullable=False, comment='班主任（sys_user.id）')
    create_time = Column(DateTime, comment='创建时间')
