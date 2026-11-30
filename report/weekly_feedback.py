import json
from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import Session

from config import settings
from db_manager import session_maker
from db_model.student_feedback_ticket import StudentFeedbackTicket
from db_model.org import EmployeeInfo
from report.mail_sender import send_mail


# ==================== 时间范围 ====================

def _week_range(today: datetime):
    """本周一 00:00 ~ 本周日 23:59:59"""
    monday = today - timedelta(days=today.weekday())
    monday = monday.replace(hour=0, minute=0, second=0, microsecond=0)
    sunday = monday + timedelta(days=6, hours=23, minutes=59, seconds=59)
    return monday, sunday


def _month_range(today: datetime):
    first = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if today.month == 12:
        nxt = today.replace(year=today.year + 1, month=1, day=1,
                            hour=0, minute=0, second=0, microsecond=0)
    else:
        nxt = today.replace(month=today.month + 1, day=1,
                            hour=0, minute=0, second=0, microsecond=0)
    return first, nxt - timedelta(seconds=1)


def _year_range(today: datetime):
    first = today.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    nxt = today.replace(year=today.year + 1, month=1, day=1,
                        hour=0, minute=0, second=0, microsecond=0)
    return first, nxt - timedelta(seconds=1)


# ==================== 统计函数 ====================

def _count(db: Session, start=None, end=None, status=None) -> int:
    q = db.query(StudentFeedbackTicket)
    if start is not None:
        q = q.filter(StudentFeedbackTicket.create_time >= start)
    if end is not None:
        q = q.filter(StudentFeedbackTicket.create_time <= end)
    if status is not None:
        q = q.filter(StudentFeedbackTicket.status == status)
    return q.count()


def _count_resolved_in(db: Session, start, end) -> int:
    """区间内解决的（按 update_time 近似）"""
    return (
        db.query(StudentFeedbackTicket)
        .filter(StudentFeedbackTicket.status == "已解决",
                StudentFeedbackTicket.update_time >= start,
                StudentFeedbackTicket.update_time <= end)
        .count()
    )


def _resolve_department(db: Session, operator: str):
    """从 operator 里识别员工姓名，返回 (姓名, 部门)"""
    if not operator:
        return None
    emps = (
        db.query(EmployeeInfo.real_name, EmployeeInfo.dept_name)
        .filter(EmployeeInfo.is_deleted == 0)
        .all()
    )
    for name, dept in sorted(emps, key=lambda x: len(x[0]), reverse=True):
        if name and name in operator:
            return name, dept
    return None


def _dept_handling_stats(db: Session, start, end):
    """统计区间内各处理部门的接单量"""
    rows = (
        db.query(StudentFeedbackTicket)
        .filter(StudentFeedbackTicket.create_time >= start,
                StudentFeedbackTicket.create_time <= end)
        .all()
    )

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
    q = (
        db.query(StudentFeedbackTicket)
        .filter(StudentFeedbackTicket.create_time >= start,
                StudentFeedbackTicket.create_time <= end)
    )
    if status:
        q = q.filter(StudentFeedbackTicket.status == status)
    rows = q.order_by(StudentFeedbackTicket.id.desc()).limit(limit).all()

    if not rows:
        return "<p style='color:#999'>（无）</p>"

    html = ["<table border='1' cellspacing='0' cellpadding='6' "
            "style='border-collapse:collapse;font-size:13px'>",
            "<tr style='background:#f0f0f0'>"
            "<th>ID</th><th>学号</th><th>内容</th><th>状态</th><th>提交时间</th></tr>"]
    for r in rows:
        html.append(
            f"<tr><td>{r.id}</td><td>{r.student_id}</td>"
            f"<td>{r.content}</td><td>{r.status}</td>"
            f"<td>{r.create_time.strftime('%m-%d %H:%M') if r.create_time else '-'}</td></tr>"
        )
    html.append("</table>")
    return "".join(html)


def _pending_all(db: Session, limit=30):
    rows = (
        db.query(StudentFeedbackTicket)
        .filter(StudentFeedbackTicket.status == "待处理")
        .order_by(StudentFeedbackTicket.create_time.asc())
        .limit(limit).all()
    )
    if not rows:
        return "<p style='color:#999'>（无待处理投诉）</p>"

    now = datetime.now()
    html = ["<table border='1' cellspacing='0' cellpadding='6' "
            "style='border-collapse:collapse;font-size:13px'>",
            "<tr style='background:#f0f0f0'>"
            "<th>ID</th><th>学号</th><th>内容</th><th>提交时间</th><th>已等待</th></tr>"]
    for r in rows:
        waited = (now - r.create_time).days if r.create_time else "-"
        html.append(
            f"<tr><td>{r.id}</td><td>{r.student_id}</td>"
            f"<td>{r.content}</td>"
            f"<td>{r.create_time.strftime('%m-%d %H:%M') if r.create_time else '-'}</td>"
            f"<td>{waited} 天</td></tr>"
        )
    html.append("</table>")
    return "".join(html)


def build_weekly_metrics(db: Session, start: date, end: date,
                         now: datetime = None, pending_days: int = 7) -> dict:
    """投诉周报基础统计；新增与解决分口径，周期均为 [start, end)。"""
    now = now or datetime.now()
    start_dt = datetime.combine(start, time.min)
    end_dt = datetime.combine(end, time.min)

    new_tickets = (
        db.query(StudentFeedbackTicket)
        .filter(StudentFeedbackTicket.create_time >= start_dt,
                StudentFeedbackTicket.create_time < end_dt)
        .order_by(StudentFeedbackTicket.id.desc())
        .all()
    )
    status_counts = {status: 0 for status in ('待处理', '处理中', '已解决')}
    for ticket in new_tickets:
        if ticket.status in status_counts:
            status_counts[ticket.status] += 1

    resolved_during = (
        db.query(StudentFeedbackTicket)
        .filter(StudentFeedbackTicket.status == '已解决',
                StudentFeedbackTicket.update_time >= start_dt,
                StudentFeedbackTicket.update_time < end_dt)
        .count()
    )
    all_pending = _count(db, status='待处理')

    employees = (
        db.query(EmployeeInfo.real_name, EmployeeInfo.dept_name)
        .filter(EmployeeInfo.is_deleted == 0)
        .all()
    )
    employees = sorted(employees, key=lambda item: len(item[0] or ''), reverse=True)
    dept_counter = {}
    unknown_handlings = 0
    history_tickets = (
        db.query(StudentFeedbackTicket)
        .filter(StudentFeedbackTicket.process_history.isnot(None))
        .all()
    )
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
            found = next(((name, dept) for name, dept in employees
                          if name and name in operator), None)
            if found:
                dept_counter[found[1]] = dept_counter.get(found[1], 0) + 1
            else:
                unknown_handlings += 1

    threshold = now - timedelta(days=pending_days)
    long_pending = (
        db.query(StudentFeedbackTicket)
        .filter(StudentFeedbackTicket.status != '已解决',
                StudentFeedbackTicket.create_time < threshold)
        .order_by(StudentFeedbackTicket.create_time.asc())
        .limit(50)
        .all()
    )

    def ticket_item(ticket):
        return {
            'id': ticket.id,
            '学生ID': ticket.student_id,
            '内容': ticket.content,
            '状态': ticket.status,
            '提交时间': ticket.create_time.strftime('%Y-%m-%d %H:%M:%S') if ticket.create_time else None,
        }

    new_count = len(new_tickets)
    resolved_in_new = status_counts['已解决']
    return {
        '概览': {
            '新增投诉': new_count,
            **status_counts,
            '新增工单解决率': f'{resolved_in_new / new_count * 100:.1f}%' if new_count else None,
            '期间解决工单数': resolved_during,
            '全库待处理': all_pending,
        },
        '部门处理统计': [{'部门': dept, '处理次数': count}
                       for dept, count in sorted(dept_counter.items(), key=lambda item: -item[1])],
        '未识别处理记录数': unknown_handlings,
        '新增投诉清单': [ticket_item(ticket) for ticket in new_tickets[:100]],
        '长期未决清单': [{**ticket_item(ticket),
                       '未决天数': max(0, (now - ticket.create_time).days) if ticket.create_time else None}
                      for ticket in long_pending],
        '口径说明': {
            '统计范围': '新增投诉按 create_time ∈ [start, end)；状态为生成报告时的当前状态',
            '新增工单解决率': '本期新增且当前已解决 / 本期新增，不含处理中，不混入往期工单',
            '期间解决工单数': '当前已解决且 update_time 落在本期的工单数，可能包含往期新增',
            '部门处理统计': '处理履历 time 落在本期的非待处理记录，按操作人匹配员工部门',
            '长期未决清单': f'截至生成时间仍未解决且已提交超过 {pending_days} 天，最多展示 50 条',
            '新增投诉清单': '按 ID 倒序，最多展示 100 条',
        },
    }


# ==================== 生成 + 发送 ====================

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
        f"<tr><td>{d}</td><td>{c} 次</td></tr>"
        for d, c in sorted(dept_stats.items(), key=lambda x: -x[1])
    ) or "<tr><td colspan='2' style='color:#999'>本周暂无处理记录</td></tr>"

    subject = f"【投诉周报】{w_start.strftime('%m-%d')} ~ {w_end.strftime('%m-%d')}（第 {week_no} 周）"

    body = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"></head>
<body style="font-family:'Microsoft YaHei',Arial,sans-serif;color:#333;line-height:1.7;max-width:900px">

<h2 style="border-bottom:2px solid #4a90d9;padding-bottom:8px">
  学生投诉周报 · 第 {week_no} 周
</h2>
<p style="color:#888">
  统计区间：{w_start.strftime('%Y-%m-%d 00:00')} ~ {w_end.strftime('%Y-%m-%d 23:59')}<br>
  生成时间：{today.strftime('%Y-%m-%d %H:%M:%S')}
</p>

<h3>一、本周概览</h3>
<table border="1" cellspacing="0" cellpadding="8"
       style="border-collapse:collapse;font-size:14px;min-width:420px">
  <tr><td style="background:#f7f7f7">本周新增投诉</td><td><b>{week_new}</b> 条</td></tr>
  <tr><td style="background:#f7f7f7">其中已解决</td>
      <td style="color:#2e7d32"><b>{week_resolved}</b> 条</td></tr>
  <tr><td style="background:#f7f7f7">其中处理中</td>
      <td style="color:#ef6c00"><b>{week_doing}</b> 条</td></tr>
  <tr><td style="background:#f7f7f7">其中待处理</td>
      <td style="color:#c62828"><b>{week_pending}</b> 条</td></tr>
  <tr><td style="background:#f7f7f7">全库累计待处理</td>
      <td><b>{all_pending}</b> 条（全库共 {all_total} 条）</td></tr>
</table>

<h3>二、处理完成率</h3>
<p style="color:#888;font-size:13px">口径：（已解决 + 处理中）/ 当期新增</p>
<table border="1" cellspacing="0" cellpadding="8"
       style="border-collapse:collapse;font-size:14px;min-width:520px">
  <tr style="background:#f7f7f7">
    <th>周期</th><th>新增</th><th>已解决</th><th>处理中</th><th>完成率</th>
  </tr>
  <tr><td>本周</td><td>{week_new}</td><td>{week_resolved}</td>
      <td>{week_doing}</td><td><b>{week_rate}</b></td></tr>
  <tr><td>本月</td><td>{month_new}</td><td>{month_resolved}</td>
      <td>{month_doing}</td><td><b>{month_rate}</b></td></tr>
  <tr><td>本年</td><td>{year_new}</td><td>{year_resolved}</td>
      <td>{year_doing}</td><td><b>{year_rate}</b></td></tr>
</table>

<h3>三、处理部门接单量（本周）</h3>
<table border="1" cellspacing="0" cellpadding="8"
       style="border-collapse:collapse;font-size:14px;min-width:360px">
  <tr style="background:#f7f7f7"><th>部门</th><th>处理次数</th></tr>
  {dept_rows}
</table>
{"" if not unknown else f"<p style='color:#999;font-size:12px'>另有 {unknown} 条处理记录未识别出部门</p>"}

<h3>四、本周新增投诉清单</h3>
{_ticket_table(db, w_start, w_end)}

<h3>五、全部待处理投诉</h3>
{_pending_all(db)}

<hr style="margin-top:24px;border:none;border-top:1px solid #eee">
<p style="color:#aaa;font-size:12px">
  本邮件由学生综管系统自动生成<br>
  统计口径：本周为自然周（周一 00:00 至周日 23:59）；"已解决"按状态变更时间统计；
  部门接单量按处理记录中的操作人反查员工表部门
</p>
</body></html>"""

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