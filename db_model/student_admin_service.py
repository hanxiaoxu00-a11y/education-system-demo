from sqlalchemy import Column, DateTime, Integer, String, Text

from db_manager import Base


class StudentAdminService(Base):
    """学生行政服务表（请假、考务查询等申请）

    approver_id 由 class_headteacher 映射填充班主任；
    related_academic_id 关联教务侧数据（DDL/考试等）。
    """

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
