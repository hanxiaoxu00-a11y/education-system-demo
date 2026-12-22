# ==================================================================
# models/org.py — 组织架构模型
# ==================================================================
# 用途：定义员工档案和部门信息的表映射。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 员工、部门
# 工作原理：
#   1. 声明 EmployeeInfo 与 DepartmentInfo。
#   2. 供通讯录、员工身份识别和部门统计使用。
# ==================================================================

from datetime import date,datetime
from sqlalchemy import Integer, String, Date, Text,DateTime, func
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.orm import Mapped, mapped_column
from db_manager import Base

class EmployeeInfo(Base):
    __tablename__ = 'employee_info'     # 员工信息表
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    emp_no: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, comment="工号:正编E开头/外包W开头")
    is_outsourced: Mapped[int] = mapped_column(TINYINT, nullable=False, default=0, comment="是否外包:0-正编 1-外包")
    user_id: Mapped[int | None] = mapped_column(Integer, comment="关联 sys_user.id,无账号为NULL")
    real_name: Mapped[str] = mapped_column(String(32), nullable=False, comment="姓名")
    gender: Mapped[str | None] = mapped_column(String(4), comment="性别")
    dept_id: Mapped[str] = mapped_column(String(16), nullable=False, comment="部门编码")
    dept_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="部门全称")
    job_title: Mapped[str] = mapped_column(String(64), nullable=False, comment="岗位:会计/保安/厨师")
    job_category: Mapped[str] = mapped_column(String(16), nullable=False, comment="岗位类别:技术/职能/业务/后勤/管理/外包服务")
    reports_to_emp_no: Mapped[str | None] = mapped_column(String(32), comment="直属上级工号")
    work_phone: Mapped[str | None] = mapped_column(String(32), comment="办公座机/分机")
    mobile: Mapped[str | None] = mapped_column(String(20), comment="个人手机")
    email: Mapped[str | None] = mapped_column(String(64), comment="企业邮箱")
    office_room: Mapped[str | None] = mapped_column(String(64), comment="办公位置")
    duty_desc: Mapped[str | None] = mapped_column(Text, comment="岗位职责简述")
    is_public: Mapped[int] = mapped_column(TINYINT, nullable=False, default=1, comment="0-仅HR 1-公开")
    hire_date: Mapped[date | None] = mapped_column(Date, comment="入职日期")
    employ_status: Mapped[str] = mapped_column(String(8), nullable=False, default="在职", comment="在职/试用/离职/退休")
    is_deleted: Mapped[int] = mapped_column(TINYINT, nullable=False, default=0, comment="逻辑删除:0-正常 1-已删除")
    create_time = mapped_column(DateTime, server_default=func.now(), nullable=False)
    update_time = mapped_column(DateTime, server_default=func.now(), server_onupdate=func.now(), nullable=False)
    remark: Mapped[str | None] = mapped_column(String(255))

class DepartmentInfo(Base):
    __tablename__ = 'department_info'     # 部门字典表
    dept_id: Mapped[str] = mapped_column(String(16), primary_key=True, comment="部门编码")
    dept_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="部门全称")
    parent_dept_id: Mapped[str | None] = mapped_column(String(16), comment="上级部门编码")
    level: Mapped[int] = mapped_column(Integer, nullable=False, default=1, comment="1-公司 2-中心 3-部门")
    leader_emp_no: Mapped[str | None] = mapped_column(String(32), comment="部门负责人工号")
    dept_duty: Mapped[str | None] = mapped_column(Text, comment="部门职能描述")
    location: Mapped[str | None] = mapped_column(String(128), comment="办公位置")
    is_deleted: Mapped[int] = mapped_column(TINYINT, nullable=False, default=0, comment="逻辑删除:0-正常 1-已删除")
    create_time: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    update_time: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), server_onupdate=func.now(), nullable=False)
