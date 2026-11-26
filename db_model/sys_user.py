from sqlalchemy import Column, Integer, String, DateTime, func

from db_manager import Base

class SysUser(Base):
    __tablename__ = 'sys_user'

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), nullable=False,unique=True)
    password_hash = Column(String(255), nullable=False)
    real_name = Column(String(50), nullable=False)
    user_type = Column(String(20), nullable=False)
    employee_role = Column(String(20))
    department = Column(String(64))
    contact_info = Column(String(100))
    status = Column(String(8), default="正常")
    create_time = Column(DateTime, server_default=func.now(), nullable=False)
    update_time = Column(DateTime, server_default=func.now(), server_onupdate=func.now(), nullable=False)