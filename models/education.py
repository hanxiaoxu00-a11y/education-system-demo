# ==================================================================
# models/education.py — 教务与行政模型
# ==================================================================
# 用途：映射班主任、学业节点、留学申请、成绩和行政事务。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 班主任映射、成绩、行政事项
# 工作原理：
#   1. 定义各类记录的标识、时间及业务字段。
#   2. 供学业查询、进度追踪和审批读取或更新。
# ==================================================================

from sqlalchemy import Column, DateTime, Integer, Numeric, SmallInteger, String, Text
from db_manager import Base

class ClassHeadteacher(Base):
    """班级-班主任映射表"""
    __tablename__ = 'class_headteacher'
    id = Column(Integer, primary_key=True, comment='主键')
    class_name = Column(String(50), nullable=False, unique=True, comment='班级（对应 sys_user.department）')
    teacher_id = Column(Integer, nullable=False, comment='班主任（sys_user.id）')
    create_time = Column(DateTime, comment='创建时间')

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

class StudentApplication(Base):
    """留学申请进度表"""
    __tablename__ = 'student_application'
    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID')
    stage = Column(String(20), nullable=False, comment='申请阶段：准备/递交/等待 等')
    status = Column(String(20), nullable=False, comment='阶段状态：进行中/已完成/已截止')
    progress_note = Column(String(255), comment='当前进度备注')
    update_time = Column(DateTime, comment='更新时间')

class StudentScore(Base):
    """学生成绩表"""
    __tablename__ = 'student_score'
    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID')
    course_name = Column(String(50), nullable=False, comment='课程名称')
    score = Column(Numeric(5, 2), nullable=False, comment='成绩（支持小数）')
    semester = Column(String(20), comment='学期')
    create_time = Column(DateTime, comment='创建时间')

class StudentAdminService(Base):
    """学生行政服务表（请假、考务查询等申请）"""
    __tablename__ = 'student_admin_service'
    id = Column(Integer, primary_key=True, comment='主键')
    student_id = Column(Integer, nullable=False, comment='学生 ID（sys_user.id）')
    service_type = Column(String(20), nullable=False, comment='服务类型：请假/考务查询 等')
    start_time = Column(DateTime, comment='开始时间（请假用）')
    end_time = Column(DateTime, comment='结束时间（请假用）')
    reason = Column(String(255), comment='申请事由')
    status = Column(String(20), nullable=False, default='待审批', comment='审批状态：待审批/已通过/已驳回')
    approver_id = Column(Integer, comment='审批人/班主任 ID（sys_user.id）')
    related_academic_id = Column(Integer, comment='关联教务数据 ID（如 DDL/考试 ID）')
    approve_comment = Column(String(500), comment='审批意见（不落库前仅进邮件）')
    approve_time = Column(DateTime, comment='审批时间（approve_time，非 update_time）')
    create_time = Column(DateTime, comment='创建时间')
    update_time = Column(DateTime, comment='更新时间')
