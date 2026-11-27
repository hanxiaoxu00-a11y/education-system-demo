from sqlalchemy import Column, Integer, String, Float, DateTime, func,Text

from db_manager import Base

# =================成绩板块=========================
class StudentScore(Base):
    __tablename__ = 'student_score'

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, nullable=False, comment="学生ID")
    course_name = Column(String(50), nullable=False, comment="课程名称")
    score = Column(Float, nullable=False, comment="成绩")
    semester = Column(String(20), comment="学期")
    create_time = Column(DateTime, server_default=func.now(), nullable=False, comment="创建时间")



# =====================请假板块======================

class StudentAdminService(Base):
    __tablename__ = 'student_admin_service'

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, nullable=False, comment="学生ID")
    service_type = Column(String(20), nullable=False, comment="服务类型：请假/考务查询")
    start_time = Column(DateTime, comment="开始时间")
    end_time = Column(DateTime, comment="结束时间")
    reason = Column(String(255), comment="申请事由")
    status = Column(String(20), default="待审批", nullable=False, comment="待审批/已通过/已驳回")
    approver_id = Column(Integer, comment="审批人ID")
    related_academic_id = Column(Integer, comment="关联教务节点ID")
    create_time = Column(DateTime, server_default=func.now(), nullable=False)
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)


# ====================投诉模块======================
class StudentFeedbackTicket(Base):
    __tablename__ = 'student_feedback_ticket'

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, nullable=False, comment="学生ID")
    content = Column(String(255), nullable=False, comment="投诉/反馈内容摘要")
    detail = Column(Text, comment="详细反馈内容")
    status = Column(String(20), nullable=False, default="待处理", comment="待处理/处理中/已解决")
    solution = Column(Text, comment="最终解决方案")
    process_history = Column(Text, comment="处理履历，JSON数组")
    is_notified = Column(Integer, nullable=False, default=0, comment="是否已通知学生：0否 1是")
    create_time = Column(DateTime, server_default=func.now(), nullable=False, comment="创建时间")
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False, comment="修改时间")











