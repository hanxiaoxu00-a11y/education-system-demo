from datetime import date, datetime

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from api_body.stu_org import DailyCreate, DailyOut, DailyListOut, DailyResultOut
from dao.dao_daily_report_hxx import (
    submit_daily_report,
    get_my_reports,
    get_dept_reports,
    get_week_daily_reports,
    resolve_employee,
)
from db_manager import get_db

router = APIRouter(prefix="/daily", tags=["员工日报"])


def _to_out(row, name_map: dict = None):
    """ORM 行 → dict（附带姓名）"""
    return {
        "id": row.id,
        "employee_id": row.employee_id,
        "real_name": (name_map or {}).get(row.employee_id),
        "report_date": row.report_date,
        "content": row.content,
        "create_time": row.create_time,
    }


def _build_name_map(db: Session, employee_ids: list) -> dict:
    """employee_id(sys_user.id) → 姓名"""
    from db_model.org import EmployeeInfo
    if not employee_ids:
        return {}
    rows = (
        db.query(EmployeeInfo.user_id, EmployeeInfo.real_name)
        .filter(EmployeeInfo.user_id.in_(employee_ids),
                EmployeeInfo.is_deleted == 0)
        .all()
    )
    return {uid: name for uid, name in rows}


# ==================== 写日报 ====================

@router.post("", response_model=DailyResultOut, summary="提交日报")
def api_create_daily(body: DailyCreate, db: Session = Depends(get_db)):
    result = submit_daily_report(
        db,
        real_name=body.real_name,
        dept_name=body.dept_name,
        report_date=body.report_date,
        content=body.content,
    )
    if not result["ok"]:
        raise HTTPException(status_code=400, detail=result["msg"])
    return {"code": 0, "msg": result["msg"], "id": result["id"]}


# ==================== 查自己的日报 ====================

@router.get("/mine", response_model=DailyListOut, summary="查询自己的日报")
def api_my_reports(
    real_name: str = Query(..., description="员工姓名，如 李思远"),
    dept_name: str | None = Query(None, description="部门名，可选"),
    start: date | None = Query(None, description="开始日期 YYYY-MM-DD"),
    end: date | None = Query(None, description="结束日期 YYYY-MM-DD"),
    limit: int = Query(30, ge=1, le=200),
    db: Session = Depends(get_db),
):
    ok, msg, rows = get_my_reports(db, real_name, dept_name, start, end, limit=limit)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    name_map = _build_name_map(db, [r.employee_id for r in rows])
    return {"msg": msg, "count": len(rows), "data": [_to_out(r, name_map) for r in rows]}


# ==================== 查部门日报（领导） ====================

@router.get("/dept", response_model=DailyListOut, summary="查询部门日报（仅领导）")
def api_dept_reports(
    real_name: str = Query(..., description="发起查询的人，如 王建国"),
    target_dept: str | None = Query(None, description="要查的部门，不传则查自己部门"),
    start: date | None = Query(None),
    end: date | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    ok, msg, rows = get_dept_reports(db, real_name, target_dept, start, end, limit=limit)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    name_map = _build_name_map(db, [r.employee_id for r in rows])
    return {"msg": msg, "count": len(rows), "data": [_to_out(r, name_map) for r in rows]}


# ==================== 本周素材（给 AI 写周报用） ====================

@router.get("/weekly/source", response_model=DailyListOut, summary="取本周日报素材，供 AI 汇总周报")
def api_weekly_source(
    real_name: str = Query(..., description="员工姓名"),
    dept_name: str | None = Query(None),
    db: Session = Depends(get_db),
):
    emp = resolve_employee(db, real_name, dept_name)
    if not emp:
        raise HTTPException(status_code=400, detail=f"没有找到「{dept_name or ''}{real_name}」")
    if not emp["can_write"]:
        raise HTTPException(status_code=400, detail=f"{emp['real_name']} 没有系统账号")

    rows = get_week_daily_reports(db, emp["user_id"])
    return {
        "msg": f"{emp['real_name']} 本周共 {len(rows)} 篇日报，可用于生成周报",
        "count": len(rows),
        "data": [_to_out(r, {emp["user_id"]: emp["real_name"]}) for r in rows],
    }