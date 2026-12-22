# ==================================================================
# dao/employee_access.py — 员工身份与行锁
# ==================================================================
# 用途：为企业助手核实在职身份并锁定待写入的记录。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 在职身份、行级锁
# 工作原理：
#   1. 查询有效账号、员工档案、部门成员或学生。
#   2. 确认写入前按日期或主键取得行锁。
# ==================================================================

from models.org import EmployeeInfo as Employee
from models.sys_user import SysUser
from models.employee_daily_report import EmployeeDailyReport

def lock_report(db, uid, day):
    db.query(EmployeeDailyReport).filter_by(employee_id=uid, report_date=day).with_for_update().all()

def lock_by_id(db, model, rid):
    return db.query(model).filter_by(id=rid).with_for_update().one_or_none()

def identity(db, uid):
    user = db.query(SysUser).filter_by(id=uid, user_type="EMPLOYEE", status="正常").one_or_none()
    emp = db.query(Employee).filter_by(user_id=uid, is_deleted=0, employ_status="在职").one_or_none()
    return user, emp

def department(db, dept_id):
    return {x.user_id: x.real_name for x in db.query(Employee).filter_by(
        dept_id=dept_id, is_deleted=0, employ_status="在职") if x.user_id}

def students(db, name):
    return db.query(SysUser).filter_by(user_type="STUDENT", real_name=name).limit(10).all()

def student(db, sid):
    return db.query(SysUser).filter_by(id=sid, user_type="STUDENT").one_or_none()
