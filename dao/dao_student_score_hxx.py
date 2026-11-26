from sqlalchemy import or_
from sqlalchemy.orm import Session

from db_model.StudentAffairs import StudentScore
from db_model.sys_user import SysUser


def get_score_wide_table(db: Session, query):
    """成绩宽表查询（联级：学生 + 成绩）"""
    result = (
        db.query(StudentScore, SysUser.real_name.label("student_name"))
        .select_from(StudentScore)
        .outerjoin(SysUser, SysUser.id == StudentScore.student_id)
    )

    if query.student_id is not None:
        result = result.filter(StudentScore.student_id == query.student_id)

    if query.student_name is not None:
        result = result.filter(SysUser.real_name.like(f"%{query.student_name}%"))

    if query.course_name is not None:
        result = result.filter(StudentScore.course_name.like(f"%{query.course_name}%"))

    if query.semester is not None:
        result = result.filter(StudentScore.semester.like(f"%{query.semester}%"))

    if query.min_score is not None:
        result = result.filter(StudentScore.score >= query.min_score)

    if query.max_score is not None:
        result = result.filter(StudentScore.score <= query.max_score)

    total = result.count()

    rows = (
        result.order_by(StudentScore.score.desc())
        .offset(query.offset)
        .limit(query.limit)
        .all()
    )

    data = []
    for score, student_name in rows:
        data.append({
            "id": score.id,
            "student_id": score.student_id,
            "student_name": student_name,
            "course_name": score.course_name,
            "score": float(score.score),
            "semester": score.semester,
            "create_time": score.create_time,
        })

    return total, data


def get_score_by_id(db: Session, score_id: int):
    return db.query(StudentScore).filter(StudentScore.id == score_id).first()


def create_score(db: Session, student_id: int, course_name: str, score: float, semester: str = None):
    row = StudentScore(
        student_id=student_id,
        course_name=course_name,
        score=score,
        semester=semester,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row.id


def update_score(db: Session, score_id: int, **kwargs):
    row = db.query(StudentScore).filter(StudentScore.id == score_id).first()
    if not row:
        return False

    allowed = {"student_id", "course_name", "score", "semester"}
    for k, v in kwargs.items():
        if k in allowed and v is not None:
            setattr(row, k, v)

    db.commit()
    return True


# if __name__ == "__main__":
#     from db_manager import session_maker
#
#     db = session_maker()
#     try:
#         total, data = get_score_wide_table(db, type("Q", (), {
#             "student_id": 5, "student_name": None, "course_name": None,
#             "semester": None, "min_score": None, "max_score": None,
#             "offset": 0, "limit": 20,
#         })())
#         print("总数:", total)
#         for d in data:
#             print(d)
#     finally:
#         db.close()