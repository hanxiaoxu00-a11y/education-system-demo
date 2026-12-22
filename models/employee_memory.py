"""企业助手记忆。任务和摘要按会话隔离，明确偏好按员工隔离。"""
from sqlalchemy import BigInteger, Column, String, JSON
from db_manager import Base


class SessionKey:
    user_id = Column(BigInteger, primary_key=True, autoincrement=False)
    session_key = Column(String(64), primary_key=True)


class PendingTask(SessionKey, Base):
    __tablename__ = "employee_agent_task"
    payload = Column(JSON, nullable=False)
    expires_at = Column(BigInteger, nullable=False)


class Digest(SessionKey, Base):
    __tablename__ = "employee_agent_summary"
    covered_until_turn = Column(BigInteger, nullable=False)
    version = Column(BigInteger, nullable=False)
    payload = Column(JSON, nullable=False)


class Preference(Base):
    __tablename__ = "employee_agent_preference"
    user_id = Column(BigInteger, primary_key=True, autoincrement=False)
    payload = Column(JSON, nullable=False)


MEMORY_TABLES = [model.__table__ for model in (PendingTask, Digest, Preference)]
