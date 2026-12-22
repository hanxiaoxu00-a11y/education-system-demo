# ==================================================================
# dao/contact.py — 员工通讯录查询
# ==================================================================
# 用途：按关键词检索员工与部门信息。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 员工与部门、可见字段
# 工作原理：
#   1. 以员工和部门映射构造查询。
#   2. 应用关键词条件，返回联系人信息。
# ==================================================================

from sqlalchemy import or_
from sqlalchemy.orm import Session
from models.org import EmployeeInfo

def query_contacts(db: Session, keyword: str, limit: int = 10, *, public_only=False):
    visibility = [EmployeeInfo.is_public == 1] if public_only else []
    rows = (db.query(EmployeeInfo.real_name, EmployeeInfo.dept_name, EmployeeInfo.job_title,
            EmployeeInfo.work_phone, EmployeeInfo.mobile, EmployeeInfo.email, EmployeeInfo.office_room)
        .filter(*visibility, EmployeeInfo.is_deleted == 0, EmployeeInfo.employ_status == "在职", or_(
                EmployeeInfo.real_name.contains(keyword, autoescape=True),
                EmployeeInfo.job_title.contains(keyword, autoescape=True),
                EmployeeInfo.dept_name.contains(keyword, autoescape=True),
                EmployeeInfo.duty_desc.contains(keyword, autoescape=True),),).limit(limit).all())
    return [{"real_name": r.real_name, "dept_name": r.dept_name, "job_title": r.job_title,
            "work_phone": r.work_phone, "mobile": r.mobile, "email": r.email, "office_room": r.office_room}
        for r in rows]
