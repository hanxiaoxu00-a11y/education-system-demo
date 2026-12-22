# ==================================================================
# models/events.py — 课程活动模型
# ==================================================================
# 用途：映射课程项目、活动讲座和报名记录。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 共享字段、记录转字典
# 工作原理：
#   1. 提取共用字段并声明各类业务列。
#   2. 通过 to_dict 将记录转换为字典。
# ==================================================================

from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, String, Text, func
from db_manager import Base
from sqlalchemy.dialects.mysql import TINYINT

class EventFields:
    """只输出显式列出的字段，统一活动时间和报名时间的格式。"""
    def to_dict(self):
        data = {name: getattr(self, name) for name in self.public_fields}
        return {k: v.strftime('%Y-%m-%d %H:%M:%S') if isinstance(v, datetime) else v for k, v in data.items()}

class CourseProject(EventFields, Base):
    """课程与项目表（客服推荐留学方案与课程）"""
    __tablename__ = 'course_project'
    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    is_deleted = Column(TINYINT, nullable=False, default=0, comment='是否删除：0否 1是')
    project_name = Column(String(100), nullable=False, comment='项目/课程名称')
    # 类别：学历提升/职业教育/语言培训/背景提升
    category = Column(String(30), nullable=True, comment='类别')
    description = Column(Text, nullable=True, comment='项目详情介绍')
    target_audience = Column(String(255), nullable=True, comment='适合人群/学历要求/年龄区间')
    # 学费区间（人话描述，便于直接回答）
    tuition_range = Column(String(50), nullable=True, comment='学费区间')
    public_fields = 'id is_deleted project_name category description target_audience tuition_range'.split()

class EventLecture(EventFields, Base):
    __tablename__ = 'event_lecture'
    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    is_deleted = Column(TINYINT, nullable=False, default=0, comment='是否删除：0否 1是')
    event_name = Column(String(100), nullable=False, comment='活动/讲座名称')
    event_type = Column(String(20), nullable=True, comment='类型：线上/线下')
    start_time = Column(DateTime, nullable=False, comment='开始时间')
    location = Column(String(255), nullable=True, comment='地点或线上链接')
    max_participants = Column(Integer, nullable=True, comment='最大报名人数')
    current_participants = Column(Integer, nullable=False, default=0, comment='当前报名人数')
    public_fields = 'id is_deleted event_name event_type start_time location max_participants current_participants'.split()

class EventRegistration(EventFields, Base):
    __tablename__ = 'event_registration'
    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    is_deleted = Column(TINYINT, nullable=False, default=0, comment='是否删除：0否 1是')
    event_id = Column(Integer, nullable=False, comment='关联活动ID')
    customer_id_card = Column(String(18), nullable=False, comment='报名客户身份证号')
    customer_name = Column(String(50), nullable=False, comment='报名客户姓名')
    customer_phone = Column(String(20), nullable=False, comment='报名客户电话')
    # 报名状态：已报名/已签到/已取消
    status = Column(String(20), nullable=False, default='已报名', comment='报名状态')
    create_time = Column(DateTime, nullable=False, server_default=func.now(), comment='创建时间')
    public_fields = 'id is_deleted event_id customer_id_card customer_name customer_phone status create_time'.split()
