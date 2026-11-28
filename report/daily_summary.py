from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from config import settings
from db_manager import session_maker
from db_model.employee_daily_report import EmployeeDailyReport
from db_model.org import EmployeeInfo
from report.mail_sender import send_mail

LEADER_KEYWORDS = ("经理", "总监", "主管")
WEEKDAY_CN = ["一", "二", "三", "四", "五", "六", "日"]


# ==================== 数据获取 ====================

def _get_reports(db: Session, start: date, end: date):
    """取日期范围内的日报，附带员工姓名/部门/岗位"""
    return (
        db.query(EmployeeDailyReport, EmployeeInfo)
        .select_from(EmployeeDailyReport)
        .join(EmployeeInfo, EmployeeInfo.user_id == EmployeeDailyReport.employee_id)
        .filter(
            EmployeeDailyReport.report_date >= start,
            EmployeeDailyReport.report_date <= end,
            EmployeeInfo.is_deleted == 0,
        )
        .order_by(EmployeeDailyReport.report_date.desc(), EmployeeInfo.dept_name)
        .all()
    )


def _get_all_teams(db: Session):
    """部门 → 有账号成员列表"""
    rows = (
        db.query(EmployeeInfo)
        .filter(EmployeeInfo.is_deleted == 0, EmployeeInfo.user_id.isnot(None))
        .all()
    )
    teams = {}
    for e in rows:
        teams.setdefault(e.dept_name, []).append(e)
    return teams


def _get_leaders(db: Session):
    rows = (
        db.query(EmployeeInfo)
        .filter(EmployeeInfo.is_deleted == 0, EmployeeInfo.user_id.isnot(None))
        .all()
    )
    return [e for e in rows if any(k in (e.job_title or "") for k in LEADER_KEYWORDS)]


# ==================== 渲染 ====================

def _render_report_card(report, emp) -> str:
    content_html = (report.content or "").replace("\n", "<br>")
    return f"""
    <div style="border-left:4px solid #4a90d9;background:#fafafa;padding:10px 14px;margin:10px 0">
      <div style="font-size:13px;color:#666">
        <b>{emp.real_name}</b>（{emp.dept_name} / {emp.job_title}）
        <span style="float:right">{report.report_date}</span>
      </div>
      <div style="margin-top:6px;font-size:14px">{content_html}</div>
    </div>
    """


def _render_team_section(team_name, members, report_map) -> str:
    written = [m for m in members if m.user_id in report_map]
    missing = [m for m in members if m.user_id not in report_map]

    html = [f"<h4 style='margin:18px 0 8px'>{team_name}"
            f"（应提交 {len(members)} 人 / 已提交 {len(written)} 人）</h4>"]

    for m in written:
        for r in report_map[m.user_id]:
            html.append(_render_report_card(r, m))

    if missing:
        names = "、".join(m.real_name for m in missing)
        html.append(f"<p style='color:#c62828;font-size:13px'>⚠️ 未提交：{names}</p>")

    return "".join(html)


# ==================== 生成 ====================

def build_summary_html(db: Session, start: date, end: date, period: str = "day"):
    """生成日报/周报汇总

    period: 'day' 日报 / 'week' 周报
    返回 (subject, html)
    """
    now = datetime.now()
    rows = _get_reports(db, start, end)
    teams = _get_all_teams(db)

    report_map = {}
    for r, emp in rows:
        report_map.setdefault(r.employee_id, []).append(r)

    team_sections = []
    total_expected = total_submitted = 0
    for dept, members in sorted(teams.items()):
        written = [m for m in members if m.user_id in report_map]
        total_expected += len(members)
        total_submitted += len(written)
        team_sections.append(_render_team_section(dept, members, report_map))

    rate = f"{total_submitted / total_expected * 100:.0f}%" if total_expected else "—"

    if period == "week":
        title = f"员工周报汇总 · {start.strftime('%m-%d')} ~ {end.strftime('%m-%d')}"
        subject = f"【周报汇总】{start.strftime('%Y-%m-%d')} ~ {end.strftime('%m-%d')}"
    else:
        wd = WEEKDAY_CN[start.weekday()]
        title = f"员工日报汇总 · {start.strftime('%Y-%m-%d')}（周{wd}）"
        subject = f"【日报汇总】{start.strftime('%m-%d')}（周{wd}）"

    body = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"></head>
<body style="font-family:'Microsoft YaHei',Arial,sans-serif;color:#333;line-height:1.7;max-width:900px">

<h2 style="border-bottom:2px solid #4a90d9;padding-bottom:8px">{title}</h2>
<p style="color:#888">
  统计区间：{start} ~ {end}<br>
  生成时间：{now.strftime('%Y-%m-%d %H:%M:%S')}
</p>

<h3>一、汇总概览</h3>
<table border="1" cellspacing="0" cellpadding="8"
       style="border-collapse:collapse;font-size:14px;min-width:400px">
  <tr><td style="background:#f7f7f7">应提交人数</td><td><b>{total_expected}</b> 人</td></tr>
  <tr><td style="background:#f7f7f7">实际提交人数</td>
      <td style="color:#2e7d32"><b>{total_submitted}</b> 人</td></tr>
  <tr><td style="background:#f7f7f7">提交率</td><td><b>{rate}</b></td></tr>
  <tr><td style="background:#f7f7f7">日报条数</td><td><b>{len(rows)}</b> 条</td></tr>
</table>

<h3>二、各部门明细</h3>
{"".join(team_sections) if team_sections else "<p style='color:#999'>（本期无数据）</p>"}

<hr style="margin-top:24px;border:none;border-top:1px solid #eee">
<p style="color:#aaa;font-size:12px">
  本邮件由员工日报系统自动生成<br>
  仅统计有系统账号的在职员工；领导按岗位含"经理/总监/主管"识别
</p>
</body></html>"""

    return subject, body


# ==================== 发送 ====================

def send_summary(start: date, end: date, period: str = "day", to_addr: str = None):
    db = session_maker()
    try:
        subject, html = build_summary_html(db, start, end, period)
        send_mail(to_addr or settings.EMAIL_TO, subject, html)
        print(f"[汇总] 已发送：{subject}")
        return True
    except Exception as e:
        print(f"[汇总] 发送失败：{e}")
        return False
    finally:
        db.close()


def auto_send_by_weekday(target_date: date = None, force_period: str = None,
                         force_date: date = None):
    """按星期自动决定发什么

    - 周日        → 不发
    - 周一        → 上周（上周一~上周日）周报汇总
    - 周二~周六   → 昨天日报汇总

    force_period: 'day' / 'week'，演示时强制指定
    force_date:   演示时指定汇总某个日期
    """
    today = target_date or date.today()

    # 演示强制：指定了日期就直接发对应周期
    if force_period == "day" and force_date:
        send_summary(force_date, force_date, "day")
        return
    if force_period == "week" and force_date:
        end = force_date
        start = end - timedelta(days=6)
        send_summary(start, end, "week")
        return

    wd = today.weekday()   # 0=周一 … 6=周日

    if wd == 6:
        print("[汇总] 今天是周日，不发送")
        return

    if wd == 0:            # 周一 → 上周
        end = today - timedelta(days=1)      # 上周日
        start = end - timedelta(days=6)      # 上周一
        send_summary(start, end, "week")
    else:                  # 周二~周六 → 昨天
        yesterday = today - timedelta(days=1)
        send_summary(yesterday, yesterday, "day")


# if __name__ == "__main__":
#     # ---------- 预览模式（不发送） ----------
#     from pathlib import Path
#
#     db = session_maker()
#     try:
#         out_dir = Path(__file__).parent / "preview"
#         out_dir.mkdir(exist_ok=True)
#
#         today = date.today()
#
#         # 昨日日报
#         y = today - timedelta(days=1)
#         subject, html = build_summary_html(db, y, y, "day")
#         p = out_dir / "daily_preview.html"
#         p.write_text(html, encoding="utf-8")
#         print(f"日报预览：{subject}\n  → {p}")
#
#         # 上周周报
#         last_sun = today - timedelta(days=1)
#         last_mon = last_sun - timedelta(days=6)
#         subject2, html2 = build_summary_html(db, last_mon, last_sun, "week")
#         p2 = out_dir / "weekly_preview.html"
#         p2.write_text(html2, encoding="utf-8")
#         print(f"周报预览：{subject2}\n  → {p2}")
#     finally:
#         db.close()