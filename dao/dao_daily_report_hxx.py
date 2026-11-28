from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from db_model.employee_daily_report import EmployeeDailyReport
from db_model.org import EmployeeInfo

# 领导岗位关键词
LEADER_KEYWORDS = ("经理", "总监", "主管")


# ==================== 员工身份识别 ====================

def resolve_employee(db: Session, real_name: str, dept_name: str = None):
    """按姓名（可带部门）识别员工

    返回 dict 或 None：
      user_id    : sys_user.id，为 None 表示没有系统账号
      real_name  : 姓名
      dept_name  : 部门名
      job_title  : 岗位
      is_leader  : 是否领导
      can_write  : 能否写日报（有 user_id）
    """
    q = db.query(EmployeeInfo).filter(
        EmployeeInfo.real_name == real_name,
        EmployeeInfo.is_deleted == 0,
        EmployeeInfo.employ_status.in_(["在职", "试用"]),
    )
    if dept_name:
        q = q.filter(EmployeeInfo.dept_name.like(f"%{dept_name}%"))

    emp = q.first()
    if not emp:
        return None

    title = emp.job_title or ""
    return {
        "user_id": emp.user_id,
        "real_name": emp.real_name,
        "dept_name": emp.dept_name,
        "job_title": title,
        "is_leader": any(k in title for k in LEADER_KEYWORDS),
        "can_write": emp.user_id is not None,
    }


def get_dept_members(db: Session, dept_name: str):
    """查某部门有系统账号的在职员工（用于部门日报查询）"""
    return (
        db.query(EmployeeInfo)
        .filter(
            EmployeeInfo.dept_name.like(f"%{dept_name}%"),
            EmployeeInfo.is_deleted == 0,
            EmployeeInfo.employ_status.in_(["在职", "试用"]),
            EmployeeInfo.user_id.isnot(None),
        )
        .all()
    )


# ==================== 写日报 ====================

def submit_daily_report(db: Session, real_name: str, dept_name: str,
                        report_date, content: str):
    """员工写日报（主入口，含身份识别 + 拒绝逻辑）

    返回 dict：
      ok   : 是否成功
      code : 0 成功 / 1001 未找到员工 / 1002 无系统账号
      msg  : 面向用户的话
      id   : 日报ID（成功时）
    """
    # 1. 识别员工
    emp = resolve_employee(db, real_name, dept_name)
    if not emp:
        return {
            "ok": False, "code": 1001,
            "msg": f"没有找到「{dept_name or ''}{real_name}」，请确认姓名和部门是否正确。",
        }

    # 2. 没系统账号 → 不能写日报
    if not emp["can_write"]:
        return {
            "ok": False, "code": 1002,
            "msg": f"{emp['real_name']}（{emp['dept_name']} / {emp['job_title']}）"
                   f"目前没有系统账号，暂时无法提交日报。如果确实需要使用，请联系 HR 开通账号。",
        }

    # 3. 写入
    report_id, is_new = create_report(db, emp["user_id"], report_date, content)
    action = "提交" if is_new else "更新"
    return {
        "ok": True, "code": 0,
        "msg": f"日报已{action}：{emp['real_name']}，日期 {report_date}",
        "id": report_id,
    }


def create_report(db: Session, employee_id: int, report_date, content: str):
    """底层写入：同一个人同一天只留一条，存在就更新

    返回 (report_id, is_new)
    """
    if isinstance(report_date, str):
        report_date = datetime.strptime(report_date, "%Y-%m-%d").date()

    existing = (
        db.query(EmployeeDailyReport)
        .filter(
            EmployeeDailyReport.employee_id == employee_id,
            EmployeeDailyReport.report_date == report_date,
        )
        .first()
    )

    if existing:
        existing.content = content
        db.commit()
        db.refresh(existing)
        return existing.id, False

    row = EmployeeDailyReport(
        employee_id=employee_id,
        report_date=report_date,
        content=content,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row.id, True


def update_report(db: Session, report_id: int, content: str):
    """按记录ID修改日报内容"""
    row = db.query(EmployeeDailyReport).filter(EmployeeDailyReport.id == report_id).first()
    if not row:
        return False
    row.content = content
    db.commit()
    return True


# ==================== 查日报 ====================

def get_report(db: Session, employee_id: int, report_date):
    """查某人某天的日报"""
    if isinstance(report_date, str):
        report_date = datetime.strptime(report_date, "%Y-%m-%d").date()
    return (
        db.query(EmployeeDailyReport)
        .filter(
            EmployeeDailyReport.employee_id == employee_id,
            EmployeeDailyReport.report_date == report_date,
        )
        .first()
    )


def query_reports(db: Session, employee_ids: list, start=None, end=None,
                  keyword: str = None, limit: int = 50):
    """按员工ID列表查日报

    - employee_ids：单个或多个
    - start/end   ：日期范围（date 或 'YYYY-MM-DD'）
    - keyword     ：content 模糊匹配，如 "周报" / "风险"
    """
    if not employee_ids:
        return []

    if start and isinstance(start, str):
        start = datetime.strptime(start, "%Y-%m-%d").date()
    if end and isinstance(end, str):
        end = datetime.strptime(end, "%Y-%m-%d").date()

    q = db.query(EmployeeDailyReport).filter(
        EmployeeDailyReport.employee_id.in_(employee_ids)
    )

    if start is not None:
        q = q.filter(EmployeeDailyReport.report_date >= start)
    if end is not None:
        q = q.filter(EmployeeDailyReport.report_date <= end)
    if keyword:
        q = q.filter(EmployeeDailyReport.content.like(f"%{keyword}%"))

    return (
        q.order_by(EmployeeDailyReport.report_date.desc(),
                   EmployeeDailyReport.id.desc())
        .limit(limit)
        .all()
    )


def query_weekly_reports(db: Session, employee_ids: list, start=None, end=None, limit: int = 20):
    """只查周报（content 含【周报】）"""
    return query_reports(db, employee_ids, start, end, keyword="【周报】", limit=limit)


def get_my_reports(db: Session, real_name: str, dept_name: str = None,
                   start=None, end=None, limit: int = 30):
    """员工查自己的日报（主入口，含身份识别）

    返回 (ok, msg, rows)
    """
    emp = resolve_employee(db, real_name, dept_name)
    if not emp:
        return False, f"没有找到「{dept_name or ''}{real_name}」，请确认姓名和部门。", []
    if not emp["can_write"]:
        return False, f"{emp['real_name']} 没有系统账号，无法查询日报记录。", []

    rows = query_reports(db, [emp["user_id"]], start, end, limit=limit)
    return True, f"{emp['real_name']} 共查到 {len(rows)} 条日报", rows


def get_dept_reports(db: Session, real_name: str, target_dept: str = None,
                     start=None, end=None, limit: int = 50):
    """领导查部门日报（主入口，含权限校验）

    - 只有领导（经理/总监/主管）能查部门
    - 不传 target_dept 时，默认查自己部门
    返回 (ok, msg, rows)
    """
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

    return True, (
        f"{dept} 共有 {len(members)} 名有账号员工"
        f"（{', '.join(m.real_name for m in members)}），"
        f"查到 {len(rows)} 条日报"
    ), rows


# ==================== 周报汇总素材 ====================

def get_week_daily_reports(db: Session, employee_id: int, today=None):
    """取某人本周（周一 ~ 今天）的日报，供 AI 生成周报用"""
    today = today or date.today()
    if isinstance(today, str):
        today = datetime.strptime(today, "%Y-%m-%d").date()
    monday = today - timedelta(days=today.weekday())
    return query_reports(db, [employee_id], start=monday, end=today, limit=10)


# if __name__ == "__main__":
#     from db_manager import session_maker
#
#     db = session_maker()
#     try:
#         print("=" * 50)
#         print("【1】身份识别")
#         for name in ("李思远", "刘海霞", "郭晓梅", "王建国"):
#             info = resolve_employee(db, name)
#             if info:
#                 print(f"  {name:6s} → user_id={info['user_id']}, "
#                       f"leader={info['is_leader']}, can_write={info['can_write']}")
#             else:
#                 print(f"  {name:6s} → 未找到")
#
#         print("=" * 50)
#         print("【2】查自己的日报")
#         ok, msg, rows = get_my_reports(db, "李思远")
#         print(f"  ok={ok}, {msg}")
#         for r in rows:
#             print(f"  {r.report_date} | {r.content[:40]}...")
#
#         print("=" * 50)
#         print("【3】无账号的人查日报")
#         ok, msg, rows = get_my_reports(db, "刘海霞")
#         print(f"  ok={ok}, {msg}")
#
#         print("=" * 50)
#         print("【4】非领导查部门")
#         ok, msg, rows = get_dept_reports(db, "李思远", "学历咨询部")
#         print(f"  ok={ok}, {msg}")
#
#         print("=" * 50)
#         print("【5】部门成员")
#         members = get_dept_members(db, "学历咨询部")
#         print(f"  成员：{[m.real_name for m in members]}")
#         print(f"  ids：{[m.user_id for m in members]}")
#
#         print("=" * 50)
#         print("【6】本周日报（给 AI 汇总用）")
#         week_rows = get_week_daily_reports(db, 2)
#         print(f"  李思远本周日报 {len(week_rows)} 条")
#
#     finally:
#         db.close()