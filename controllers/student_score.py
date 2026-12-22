# ==================================================================
# controllers/student_score.py — 成绩管理接口
# ==================================================================
# 用途：提供成绩的查询、录入与修改入口。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 成绩筛选、分页
# 工作原理：
#   1. 校验成绩查询或写入参数。
#   2. 调用成绩服务并返回分页数据或处理结果。
# ==================================================================

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from schemas.stu_org import (ScoreQuery, ScoreCreate, ScoreUpdate, ScorePageOut, ScoreResultOut,)
from services.student_score import get_score_wide_table, get_score_by_id, create_score, update_score
from db_manager import get_db
router = APIRouter(prefix="/student", tags=["学生综管-成绩模块-韩晓旭"])

@router.get("/scores", response_model=ScorePageOut, summary="成绩联级查询")
def api_query_scores(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
    student_id: int | None = Query(None), student_name: str | None = Query(None),
    course_name: str | None = Query(None), semester: str | None = Query(None),
    min_score: float | None = Query(None), max_score: float | None = Query(None), db: Session = Depends(get_db),):
    query = ScoreQuery(student_id=student_id, student_name=student_name, course_name=course_name,
        semester=semester, min_score=min_score, max_score=max_score, offset=offset, limit=limit,)
    total, data = get_score_wide_table(db, query)
    return {"total": total, "offset": offset, "limit": limit, "data": data}

@router.post("/scores", response_model=ScoreResultOut, summary="录入成绩")
def api_create_score(body: ScoreCreate, db: Session = Depends(get_db)):
    new_id = create_score(db, student_id=body.student_id, course_name=body.course_name, score=body.score,
        semester=body.semester,)
    return {"code": 0, "msg": "录入成功", "id": new_id}

@router.put("/scores/{score_id}", response_model=ScoreResultOut, summary="修改成绩")
def api_update_score(score_id: int, body: ScoreUpdate, db: Session = Depends(get_db)):
    data = body.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=400, detail="没有要修改的字段")
    ok = update_score(db, score_id, **data)
    if not ok:
        raise HTTPException(status_code=404, detail="成绩记录不存在")
    return {"code": 0, "msg": "修改成功", "id": score_id}
