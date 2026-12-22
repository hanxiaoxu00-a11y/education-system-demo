# ==================================================================
# models/sys_user.py — 平台账号模型
# ==================================================================
# 用途：定义用户账号、身份类型、角色与状态字段。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 用户类型、账号状态
# 工作原理：
#   1. 声明 SysUser 的数据库映射。
#   2. 供登录、身份核验和学生信息关联使用。
# ==================================================================

from sqlalchemy import Column, Integer, String, DateTime, func
from db_manager import Base

class SysUser(Base):
    """统一用户表"""
    __tablename__ = 'sys_user'
    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    username = Column(String(50), nullable=False,unique=True, comment='登录账号/学号')
    password_hash = Column(String(128), nullable=False, comment='加密后的密码')
    real_name = Column(String(50), nullable=False, comment='真实姓名')
    user_type = Column(String(20), nullable=False, comment='用户大类：STUDENT/EMPLOYEE')
    employee_role = Column(String(20), comment='员工角色（仅 EMPLOYEE 有效）：普通员工/领导/管理员')
    department = Column(String(50), comment='所属院系/班级（学生即班级名）')
    contact_info = Column(String(50), comment='联系方式（手机号/邮箱）')
    email = Column(String(50), comment='邮件通知地址，优先用于通知')
    status = Column(String(10), default='正常', comment='账号状态：正常/禁用')
    create_time = Column(DateTime, server_default=func.now(), nullable=False, comment='创建时间')
    update_time = Column(DateTime, server_default=func.now(), server_onupdate=func.now(), nullable=False, comment='更新时间')
