# ==================================================================
# services/reports/daily_summary.py — 日报汇总与邮件
# ==================================================================
# 用途：统计团队日报提交情况并生成日、周汇总邮件。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 提交率、分组渲染
# 工作原理：
#   1. 按团队比对应交成员与实际日报。
#   2. 渲染团队和个人内容，发送入口将 HTML 交给邮件模块。
# ==================================================================

from pathlib import Path
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from config import settings
from db_manager import session_maker
from services.reports.mail_sender import send_mail
WEEKDAY_CN = ["一", "二", "三", "四", "五", "六", "日"]
from dao.report_sources import _get_reports, active_members

TEMPLATE = Path(__file__).with_suffix(".html").read_text(encoding="utf8")

def _get_all_teams(db: Session):
    """部门 → 有账号成员列表"""
    rows = active_members(db)
    teams = {}
    for e in rows:
        teams.setdefault(e.dept_name, []).append(e)
    return teams

def build_summary_metrics(db: Session, start: date, end: date) -> dict:
    """员工日/周汇总结构化指标，周期为 [start, end)。"""
    rows = _get_reports(db, start, end, end_inclusive=False)
    teams = _get_all_teams(db)
    report_map = {}
    for report, _ in rows:
        report_map.setdefault(report.employee_id, []).append(report)
    department_stats = []
    missing = []
    total_expected = total_submitted = 0
    for dept, members in sorted(teams.items()):
        submitted_members = [m for m in members if m.user_id in report_map]
        report_count = sum(len(report_map[m.user_id]) for m in submitted_members)
        expected = len(members)
        submitted = len(submitted_members)
        total_expected += expected
        total_submitted += submitted
        department_stats.append({'部门': dept, '应提交人数': expected, '提交人数': submitted,
            '覆盖率': f'{submitted / expected * 100:.1f}%' if expected else None, '日报条数': report_count,})
        for member in members:
            if member.user_id not in report_map:
                missing.append({'员工ID': member.user_id, '姓名': member.real_name, '部门': dept, '岗位': member.job_title})
    details = [{'id': report.id, '员工ID': report.employee_id, '姓名': employee.real_name,
        '部门': employee.dept_name, '岗位': employee.job_title, '日期': str(report.report_date),
        '内容': report.content or '',} for report, employee in rows]
    return {'汇总': {'应提交人数': total_expected, '提交人数': total_submitted,
            '覆盖率': f'{total_submitted / total_expected * 100:.1f}%' if total_expected else None,
            '日报条数': len(rows),}, '部门统计': department_stats, '未提交名单': missing, '日报明细': details, '口径说明': {
            '统计范围': '仅统计未删除且有系统账号的员工，日报日期 ∈ [start, end)', '提交人数/覆盖率': '周期内至少提交一篇日报的人数及其占应提交人数的比例；周报不是每日提交率',
            '未提交名单': '整个统计周期内没有任何日报的员工',},}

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
    html = [f"<h4 style='margin:18px 0 8px'>{team_name}" f"（应提交 {len(members)} 人 / 已提交 {len(written)} 人）</h4>"]
    for m in written:
        for r in report_map[m.user_id]:
            html.append(_render_report_card(r, m))
    if missing:
        names = "、".join(m.real_name for m in missing)
        html.append(f"<p style='color:#c62828;font-size:13px'>⚠️ 未提交：{names}</p>")
    return "".join(html)

def build_summary_html(db: Session, start: date, end: date, period: str = "day"):
    """生成日报/周报汇总"""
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
    sections = "".join(team_sections) if team_sections else "<p style='color:#999'>（本期无数据）</p>"
    row_count = len(rows)
    body = TEMPLATE.format_map(locals())
    return subject, body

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

def auto_send_by_weekday(target_date: date = None, force_period: str = None, force_date: date = None):
    """按星期自动决定发什么"""
    today = target_date or date.today()
    if force_period in ("day", "week") and force_date:
        period, end = force_period, force_date
    elif today.weekday() == 6:
        print("[汇总] 今天是周日，不发送")
        return
    else:
        period = "week" if today.weekday() == 0 else "day"
        end = today - timedelta(days=1)
    start = end - timedelta(days=6) if period == "week" else end
    send_summary(start, end, period)
