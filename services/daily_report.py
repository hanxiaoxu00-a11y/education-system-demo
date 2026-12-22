# ==================================================================
# services/daily_report.py — 员工与部门日报
# ==================================================================
# 用途：按姓名和部门定位员工，办理日报与周报取材。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 同名消歧、部门权限
# 工作原理：
#   1. 解析同名员工、部门及查询权限。
#   2. 复用日报创建规则，按人员与日期组织查询结果。
# ==================================================================

from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
LEADER_KEYWORDS = ("经理", "总监", "主管")
from dao.daily_report import find_employee, get_dept_members, get_report, query_reports, employee_names
from dao import employee_daily_report_dao as records
from core.transactions import transactional

def resolve_employee(db: Session, real_name: str, dept_name: str = None):
    """按姓名（可带部门）识别员工"""
    emp = find_employee(db, real_name, dept_name)
    if not emp:
        return None
    title = emp.job_title or ""
    return {"user_id": emp.user_id, "real_name": emp.real_name, "dept_name": emp.dept_name,
        "job_title": title, "is_leader": any(k in title for k in LEADER_KEYWORDS),
        "can_write": emp.user_id is not None,}

def submit_daily_report(db: Session, real_name: str, dept_name: str, report_date, content: str):
    """员工写日报（主入口，含身份识别 + 拒绝逻辑）"""
    emp = resolve_employee(db, real_name, dept_name)
    if not emp:
        return {"ok": False, "code": 1001, "msg": f"没有找到「{dept_name or ''}{real_name}」，请确认姓名和部门是否正确。",}
    # 2. 没系统账号 → 不能写日报
    if not emp["can_write"]:
        return {"ok": False, "code": 1002, "msg": f"{emp['real_name']}（{emp['dept_name']} / {emp['job_title']}）"
                   f"目前没有系统账号，暂时无法提交日报。如果确实需要使用，请联系 HR 开通账号。",}
    report_id, is_new = create_report(db, emp["user_id"], report_date, content)
    action = "提交" if is_new else "更新"
    return {"ok": True, "code": 0, "msg": f"日报已{action}：{emp['real_name']}，日期 {report_date}", "id": report_id,}

@transactional
def create_report(db, employee_id, report_date, content):
    """沿用 hxx 规则，同一员工同一天更新已有日报。"""
    row = get_report(db, employee_id, report_date)
    is_new = row is None
    if is_new:
        row = records.create_report(db, dict(employee_id=employee_id, report_date=report_date, content=content))
    else:
        row.content = content
    return row.id, is_new

def query_weekly_reports(db: Session, employee_ids: list, start=None, end=None, limit: int = 20):
    """只查周报（content 含【周报】）"""
    return query_reports(db, employee_ids, start, end, keyword="【周报】", limit=limit)

def get_my_reports(db: Session, real_name: str, dept_name: str = None, start=None, end=None, limit: int = 30):
    """员工查自己的日报（主入口，含身份识别）"""
    emp = resolve_employee(db, real_name, dept_name)
    if not emp:
        return False, f"没有找到「{dept_name or ''}{real_name}」，请确认姓名和部门。", []
    if not emp["can_write"]:
        return False, f"{emp['real_name']} 没有系统账号，无法查询日报记录。", []
    rows = query_reports(db, [emp["user_id"]], start, end, limit=limit)
    return True, f"{emp['real_name']} 共查到 {len(rows)} 条日报", rows

def get_dept_reports(db: Session, real_name: str, target_dept: str = None, start=None, end=None, limit: int = 50):
    """领导查部门日报（主入口，含权限校验）"""
    me = resolve_employee(db, real_name)
    if not me:
        return False, f"没有找到「{real_name}」，请确认姓名。", []
    if not me["is_leader"]:
        return False, f"{me['real_name']}（{me['job_title']}）不是管理层，只能查看自己的日报。", []
    dept = target_dept or me["dept_name"]
    members = get_dept_members(db, dept)
    if not members:
        return False, f"「{dept}」下没有可查询日报的员工（需要系统账号）。", []
    ids = [m.user_id for m in members]
    rows = query_reports(db, ids, start, end, limit=limit)
    return True, (f"{dept} 共有 {len(members)} 名有账号员工"
        f"（{', '.join(m.real_name for m in members)}），" f"查到 {len(rows)} 条日报"), rows

def get_week_daily_reports(db: Session, employee_id: int, today=None):
    """取某人本周（周一 ~ 今天）的日报，供 AI 生成周报用"""
    today = today or date.today()
    if isinstance(today, str):
        today = datetime.strptime(today, "%Y-%m-%d").date()
    monday = today - timedelta(days=today.weekday())
    return query_reports(db, [employee_id], start=monday, end=today, limit=10)
