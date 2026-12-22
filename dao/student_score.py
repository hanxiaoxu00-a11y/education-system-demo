# ==================================================================
# dao/student_score.py — 成绩关联查询
# ==================================================================
# 用途：将成绩与学生姓名关联并支持组合筛选。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 外连接、组合查询、分页
# 工作原理：
#   1. 外连接用户表，按课程、学期和分数区间筛选。
#   2. 统计总数，按成绩降序分页或按编号查找。
# ==================================================================

from sqlalchemy.orm import Session
from models.education import StudentScore
from models.sys_user import SysUser

def get_score_wide_table(db: Session, query):
    result = (db.query(StudentScore, SysUser.real_name.label("student_name")).select_from(StudentScore)
        .outerjoin(SysUser, SysUser.id == StudentScore.student_id))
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
    rows = (result.order_by(StudentScore.score.desc()) .offset(query.offset) .limit(query.limit) .all())
    data = []
    for score, student_name in rows:
        data.append({"id": score.id, "student_id": score.student_id, "student_name": student_name,
            "course_name": score.course_name, "score": float(score.score), "semester": score.semester,
            "create_time": score.create_time,})
    return total, data

def get_score_by_id(db: Session, score_id: int):
    return db.query(StudentScore).filter(StudentScore.id == score_id).first()
