# ==================================================================
# services/student_score.py — 成绩服务
# ==================================================================
# 用途：录入学生成绩并按记录编号修改成绩。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 事务边界、字段更新
# 工作原理：
#   1. 创建成绩对象或定位待更新记录。
#   2. 写入课程、分数等字段，通过事务装饰器提交。
# ==================================================================

from sqlalchemy.orm import Session
from models.education import StudentScore
from models.sys_user import SysUser
from core.transactions import transactional
from dao.student_score import get_score_wide_table, get_score_by_id

@transactional
def create_score(db: Session, student_id: int, course_name: str, score: float, semester: str = None):
    row = StudentScore(student_id=student_id, course_name=course_name, score=score, semester=semester,)
    db.add(row)
    db.flush()
    db.refresh(row)
    return row.id

@transactional
def update_score(db: Session, score_id: int, **kwargs):
    row = get_score_by_id(db, score_id)
    if not row:
        return False
    allowed = {"student_id", "course_name", "score", "semester"}
    for k, v in kwargs.items():
        if k in allowed and v is not None:
            setattr(row, k, v)
    db.flush()
    return True
