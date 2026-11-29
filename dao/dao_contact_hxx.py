from sqlalchemy import or_
from sqlalchemy.orm import Session

from db_model.org import EmployeeInfo


def query_contacts(db: Session, keyword: str, limit: int = 10):
    like = f"%{keyword}%"

    rows = (
        db.query(
            EmployeeInfo.real_name,
            EmployeeInfo.dept_name,
            EmployeeInfo.job_title,
            EmployeeInfo.work_phone,
            EmployeeInfo.mobile,
            EmployeeInfo.email,
            EmployeeInfo.office_room
        )
        .filter(
            EmployeeInfo.is_deleted == 0,
            EmployeeInfo.employ_status == "在职",
            or_(
                EmployeeInfo.real_name.like(like),
                EmployeeInfo.job_title.like(like),
                EmployeeInfo.dept_name.like(like),
                EmployeeInfo.duty_desc.like(like),
            ),
        )
        .limit(limit)
        .all()
    )

    return [
        {
            "real_name": r.real_name,
            "dept_name": r.dept_name,
            "job_title": r.job_title,
            "work_phone": r.work_phone,
            "mobile": r.mobile,
            "email": r.email,
            "office_room": r.office_room
        }
        for r in rows
    ]



# 测试数据
# if __name__ == "__main__":
#     from db_manager import session_maker
#
#     db = session_maker()
#     try:
#         result = query_contacts(db, "运维")
#         for r in result:
#             print(r)
#         print("条数:", len(result))
#     finally:
#         db.close()




