from sqlalchemy import Column, Integer, String, Text

from db_manager import Base


class CourseProject(Base):
    """课程与项目表（客服推荐留学方案与课程）"""

    __tablename__ = 'course_project'

    id = Column(Integer, primary_key=True, comment='主键')
    project_name = Column(String(100), nullable=False, comment='项目/课程名称')
    category = Column(String(50), comment='类别：语言培训/背景提升/硕博连读 等')
    description = Column(Text, comment='项目详情介绍')
    target_audience = Column(Text, comment='适合人群/学历要求')
    tuition_range = Column(String(50), comment='学费区间（人话描述，便于直接回答）')
