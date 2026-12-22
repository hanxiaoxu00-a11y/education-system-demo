# ==================================================================
# services/reports/weekly_feedback.py — 投诉周报统计
# ==================================================================
# 用途：汇总工单处理情况、部门表现及待办事项。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 统计口径、工单状态、HTML 模板
# 工作原理：
#   1. 按统计区间提取新增、处理和未结工单。
#   2. 计算指标并渲染周报，发送入口调用报告邮件模块。
# ==================================================================

from pathlib import Path
from dao.report_sources import (_count, _count_resolved_in, operator_departments, handled_tickets,
    pending_tickets, new_in_period, resolved_in_period, tickets_with_history, overdue_tickets, tickets_in_range)
import json
from datetime import date, datetime, time, timedelta
from sqlalchemy.orm import Session
from config import settings
from db_manager import session_maker
from services.reports.mail_sender import send_mail

TEMPLATE = Path(__file__).with_suffix(".html").read_text(encoding="utf8")

def _week_range(today: datetime):
    """本周一 00:00 ~ 本周日 23:59:59"""
    monday = today - timedelta(days=today.weekday())
    monday = monday.replace(hour=0, minute=0, second=0, microsecond=0)
    sunday = monday + timedelta(days=6, hours=23, minutes=59, seconds=59)
    return monday, sunday

def _month_range(today: datetime):
    first = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if today.month == 12:
        nxt = today.replace(year=today.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        nxt = today.replace(month=today.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0)
    return first, nxt - timedelta(seconds=1)

def _year_range(today: datetime):
    first = today.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    nxt = today.replace(year=today.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    return first, nxt - timedelta(seconds=1)

def _resolve_department(db: Session, operator: str):
    """从 operator 里识别员工姓名，返回 (姓名, 部门)"""
    if not operator:
        return None
    emps = operator_departments(db)
    for name, dept in sorted(emps, key=lambda x: len(x[0]), reverse=True):
        if name and name in operator:
            return name, dept
    return None

def _dept_handling_stats(db: Session, start, end):
    """统计区间内各处理部门的接单量"""
    rows = handled_tickets(db, end, start)
    dept_counter = {}
    unknown = 0
    for t in rows:
        if not t.process_history:
            continue
        try:
            history = json.loads(t.process_history)
        except Exception:
            continue
        for h in history:
            op = (h.get("operator") or "").strip()
            if not op or h.get("status") == "待处理":
                continue
            found = _resolve_department(db, op)
            if found:
                dept_counter[found[1]] = dept_counter.get(found[1], 0) + 1
            else:
                unknown += 1
    return dept_counter, unknown

def _ticket_table(db: Session, start, end, status=None, limit=20):
    rows = tickets_in_range(db, start, end, status, limit)
    if not rows:
        return "<p style='color:#999'>（无）</p>"
    html = ["<table border='1' cellspacing='0' cellpadding='6' "
            "style='border-collapse:collapse;font-size:13px'>", "<tr style='background:#f0f0f0'>"
            "<th>ID</th><th>学号</th><th>内容</th><th>状态</th><th>提交时间</th></tr>"]
    for r in rows:
        html.append(f"<tr><td>{r.id}</td><td>{r.student_id}</td>" f"<td>{r.content}</td><td>{r.status}</td>"
            f"<td>{r.create_time.strftime('%m-%d %H:%M') if r.create_time else '-'}</td></tr>")
    html.append("</table>")
    return "".join(html)

def _pending_all(db: Session, limit=30):
    rows = pending_tickets(db, limit)
    if not rows:
        return "<p style='color:#999'>（无待处理投诉）</p>"
    now = datetime.now()
    html = ["<table border='1' cellspacing='0' cellpadding='6' "
            "style='border-collapse:collapse;font-size:13px'>", "<tr style='background:#f0f0f0'>"
            "<th>ID</th><th>学号</th><th>内容</th><th>提交时间</th><th>已等待</th></tr>"]
    for r in rows:
        waited = (now - r.create_time).days if r.create_time else "-"
        html.append(f"<tr><td>{r.id}</td><td>{r.student_id}</td>" f"<td>{r.content}</td>"
            f"<td>{r.create_time.strftime('%m-%d %H:%M') if r.create_time else '-'}</td>" f"<td>{waited} 天</td></tr>")
    html.append("</table>")
    return "".join(html)

def build_weekly_metrics(db: Session, start: date, end: date, now: datetime = None, pending_days: int = 7) -> dict:
    """投诉周报基础统计；新增与解决分口径，周期均为 [start, end)。"""
    now = now or datetime.now()
    start_dt = datetime.combine(start, time.min)
    end_dt = datetime.combine(end, time.min)
    new_tickets = new_in_period(db, end_dt, start_dt)
    status_counts = {status: 0 for status in ('待处理', '处理中', '已解决')}
    for ticket in new_tickets:
        if ticket.status in status_counts:
            status_counts[ticket.status] += 1
    resolved_during = resolved_in_period(db, end_dt, start_dt)
    all_pending = _count(db, status='待处理')
    employees = operator_departments(db)
    employees = sorted(employees, key=lambda item: len(item[0] or ''), reverse=True)
    dept_counter = {}
    unknown_handlings = 0
    history_tickets = tickets_with_history(db)
    for ticket in history_tickets:
        try:
            history = json.loads(ticket.process_history or '[]')
        except (TypeError, ValueError):
            continue
        if not isinstance(history, list):
            continue
        for item in history:
            if not isinstance(item, dict) or item.get('status') == '待处理':
                continue
            try:
                handled_at = datetime.strptime(item.get('time') or '', '%Y-%m-%d %H:%M:%S')
            except ValueError:
                continue
            if not (start_dt <= handled_at < end_dt):
                continue
            operator = (item.get('operator') or '').strip()
            if not operator:
                continue
            found = next(((name, dept) for name, dept in employees if name and name in operator), None)
            if found:
                dept_counter[found[1]] = dept_counter.get(found[1], 0) + 1
            else:
                unknown_handlings += 1
    threshold = now - timedelta(days=pending_days)
    long_pending = overdue_tickets(db, threshold)
    def ticket_item(ticket):
        return {'id': ticket.id, '学生ID': ticket.student_id, '内容': ticket.content, '状态': ticket.status,
            '提交时间': ticket.create_time.strftime('%Y-%m-%d %H:%M:%S') if ticket.create_time else None,}
    new_count = len(new_tickets)
    resolved_in_new = status_counts['已解决']
    return {'概览': {'新增投诉': new_count, **status_counts,
            '新增工单解决率': f'{resolved_in_new / new_count * 100:.1f}%' if new_count else None,
            '期间解决工单数': resolved_during, '全库待处理': all_pending,}, '部门处理统计': [{'部门': dept, '处理次数': count}
                       for dept, count in sorted(dept_counter.items(), key=lambda item: -item[1])],
        '未识别处理记录数': unknown_handlings, '新增投诉清单': [ticket_item(ticket) for ticket in new_tickets[:100]],
        '长期未决清单': [{**ticket_item(ticket),
                       '未决天数': max(0, (now - ticket.create_time).days) if ticket.create_time else None}
                      for ticket in long_pending], '口径说明': {'统计范围': '新增投诉按 create_time ∈ [start, end)；状态为生成报告时的当前状态',
            '新增工单解决率': '本期新增且当前已解决 / 本期新增，不含处理中，不混入往期工单', '期间解决工单数': '当前已解决且 update_time 落在本期的工单数，可能包含往期新增',
            '部门处理统计': '处理履历 time 落在本期的非待处理记录，按操作人匹配员工部门',
            '长期未决清单': f'截至生成时间仍未解决且已提交超过 {pending_days} 天，最多展示 50 条', '新增投诉清单': '按 ID 倒序，最多展示 100 条',},}

def build_weekly_html(db: Session, today: datetime = None) -> tuple[str, str]:
    today = today or datetime.now()
    w_start, w_end = _week_range(today)
    m_start, m_end = _month_range(today)
    y_start, y_end = _year_range(today)
    week_new = _count(db, w_start, w_end)
    week_pending = _count(db, w_start, w_end, "待处理")
    week_resolved = _count_resolved_in(db, w_start, w_end)
    week_doing = _count(db, w_start, w_end, "处理中")
    month_new = _count(db, m_start, m_end)
    month_doing = _count(db, m_start, m_end, "处理中")
    month_resolved = _count_resolved_in(db, m_start, m_end)
    year_new = _count(db, y_start, y_end)
    year_doing = _count(db, y_start, y_end, "处理中")
    year_resolved = _count_resolved_in(db, y_start, y_end)
    all_pending = _count(db, status="待处理")
    all_total = _count(db)
    def rate(resolved, doing, total):
        return f"{((resolved + doing) / total * 100):.1f}%" if total else "0.0%"
    week_rate = rate(week_resolved, week_doing, week_new)
    month_rate = rate(month_resolved, month_doing, month_new)
    year_rate = rate(year_resolved, year_doing, year_new)
    dept_stats, unknown = _dept_handling_stats(db, w_start, w_end)
    week_no = today.isocalendar()[1]
    dept_rows = "".join(
        f"<tr><td>{d}</td><td>{c} 次</td></tr>" for d, c in sorted(dept_stats.items(), key=lambda x: -x[1])
    ) or "<tr><td colspan='2' style='color:#999'>本周暂无处理记录</td></tr>"
    subject = f"【投诉周报】{w_start.strftime('%m-%d')} ~ {w_end.strftime('%m-%d')}（第 {week_no} 周）"
    unknown_note = "" if not unknown else f"<p style='color:#999;font-size:12px'>另有 {unknown} 条处理记录未识别出部门</p>"
    ticket_table = _ticket_table(db, w_start, w_end)
    pending_table = _pending_all(db)
    body = TEMPLATE.format_map(locals())
    return subject, body

def send_weekly_report():
    """生成并发送本周投诉周报"""
    db = session_maker()
    try:
        subject, body = build_weekly_html(db)
        send_mail(settings.EMAIL_TO, subject, body)
        print(f"[周报] 已发送至 {settings.EMAIL_TO}：{subject}")
        return True
    except Exception as e:
        print(f"[周报] 发送失败：{e}")
        return False
    finally:
        db.close()
if __name__ == "__main__":
    send_weekly_report()
