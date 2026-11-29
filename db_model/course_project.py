# -*- coding: utf-8 -*-
"""
课程与项目表 的 SQLAlchemy 模型
对应 sqls/建库+建表+插入模拟数据.sql 中的 course_project 表
"""
from sqlalchemy import Column, Integer, String, Text

from db_manager import Base


class CourseProject(Base):
    """课程与项目表（客服推荐留学方案与课程）"""

    __tablename__ = 'course_project'

    # 主键，自增
    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    # 逻辑删除标记：0=正常，1=已删除（查询时要过滤 is_deleted=0）
    is_deleted = Column(Integer, nullable=False, default=0, comment='是否删除：0否 1是')
    # 项目/课程名称，必填
    project_name = Column(String(100), nullable=False, comment='项目/课程名称')
    category = Column(String(50), comment='类别：语言培训/背景提升/硕博连读 等')
    description = Column(Text, comment='项目详情介绍')
    target_audience = Column(Text, comment='适合人群/学历要求')
    tuition_range = Column(String(50), comment='学费区间（人话描述，便于直接回答）')
    # 类别：学历提升/职业教育/语言培训/背景提升
    category = Column(String(30), nullable=True, comment='类别')
    # 项目详情介绍
    description = Column(Text, nullable=True, comment='项目详情介绍')
    # 适合人群/学历要求/年龄区间
    target_audience = Column(String(255), nullable=True, comment='适合人群/学历要求/年龄区间')
    # 学费区间（人话描述，便于直接回答）
    tuition_range = Column(String(50), nullable=True, comment='学费区间')

    def to_dict(self):
        """把对象转成字典，方便接口直接返回 JSON"""
        return {
            'id': self.id,
            'is_deleted': self.is_deleted,
            'project_name': self.project_name,
            'category': self.category,
            'description': self.description,
            'target_audience': self.target_audience,
            'tuition_range': self.tuition_range,
        }
