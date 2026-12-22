"""每次模型尝试一行。失败轮次可能复用轮号，用 trace_id 区分请求。"""
from sqlalchemy import BigInteger, Column, Integer, String, DateTime, Index, func
from db_manager import Base


class ModelAudit(Base):
    __tablename__ = "employee_model_call_audit"
    trace_id = Column(String(32), primary_key=True)
    seq = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=False)
    session_key = Column(String(64), nullable=False)
    turn_no = Column(BigInteger, nullable=False)
    turn_status = Column(String(32), nullable=False)
    purpose = Column(String(32), nullable=False)
    model = Column(String(128), nullable=False)
    status = Column(String(32), nullable=False)
    elapsed_ms = Column(Integer, nullable=False)
    prompt_tokens = Column(Integer)
    completion_tokens = Column(Integer)
    total_tokens = Column(Integer)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    __table_args__ = (Index("ix_employee_call_time", "user_id", "created_at"),)
