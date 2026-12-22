"""固定工具分支。每次确认重新加载目标，禁止持久化 ORM 对象或数据库会话。"""
from datetime import timedelta
from dataclasses import dataclass
from typing import Callable
from sqlalchemy import or_
from api_body.crm_lead_body import CrmLeadCreate
from api_body.stu_org import ScoreQuery
from dao import crm_lead_dao as crm, dao_daily_report_hxx as reports
from dao import dao_student_score_hxx as scores, dao_student_leave_hxx as leaves
from dao import dao_student_feedback_hxx as tickets
from db_model.org import EmployeeInfo as Employee
from db_model.sys_user import SysUser
from db_model.employee_daily_report import EmployeeDailyReport


class Denied(Exception):
    pass


class Missing(Exception):
    pass


@dataclass
class Action:
    preview: str
    execute: Callable


def lock_target(db, uid, task):
    if task.intent == "submit":
        db.query(EmployeeDailyReport).filter_by(
            employee_id=uid, report_date=task.day).with_for_update().all()
        return
    model = {"lead_status": crm.CrmLead, "edit_score": scores.StudentScore,
             "approve": leaves.StudentAdminService, "handle": tickets.StudentFeedbackTicket}.get(task.intent)
    if model:
        row = db.query(model).filter_by(id=task.record_id).with_for_update().one_or_none()
        if row is None:
            raise Denied


def require(condition, hint):
    if not condition:
        raise Missing(hint)


def employee(db, uid):
    user = db.query(SysUser).filter_by(id=uid, user_type="EMPLOYEE", status="正常").one_or_none()
    emp = db.query(Employee).filter_by(user_id=uid, is_deleted=0, employ_status="在职").one_or_none()
    if not user or not emp:
        raise Denied
    return emp, user.employee_role


def lines(rows):
    return "\n".join(rows) or "没有查到匹配记录。"


def contacts(db, keyword):
    if keyword and len(keyword) > 2 and keyword.endswith("部门"):
        keyword = keyword[:-2]
    require(keyword and keyword.strip("%_ "), "请提供姓名、部门或岗位。")
    fields = (Employee.real_name, Employee.dept_name, Employee.job_title, Employee.duty_desc)
    rows = db.query(Employee).filter_by(is_public=1, is_deleted=0, employ_status="在职").filter(
        or_(*(field.contains(keyword, autoescape=True) for field in fields))).limit(10)
    return lines(" · ".join(filter(None, [r.real_name, r.dept_name, r.job_title,
                                        r.work_phone, r.email, r.office_room])) for r in rows)


def daily(db, emp, role, t):
    uid = emp.user_id
    if t.intent == "submit":
        require(t.content, "请补充当天完成的工作和计划，或回复取消。")
        old = reports.get_report(db, uid, t.day)
        text = f"{t.day} 本人日报\n{t.content}"
        if old:
            text = f"将覆盖原日报 #{old.id}：{old.content}\n新内容：{text}"

        def save():
            if old:
                updated = db.query(EmployeeDailyReport).filter_by(
                    id=old.id, employee_id=uid, report_date=t.day, content=old.content
                ).update({"content": t.content}, synchronize_session=False)
                if updated != 1:
                    raise ValueError("日报已变化")
                db.commit()
                return old.id
            row = EmployeeDailyReport(employee_id=uid, report_date=t.day, content=t.content)
            db.add(row)
            db.flush()
            rid = row.id
            db.commit()
            return rid
        return Action(text, save)
    names = {uid: emp.real_name}
    if t.intent == "team":
        if role not in ("领导", "管理员"):
            raise Denied
        names = {x.user_id: x.real_name for x in db.query(Employee).filter_by(
            dept_id=emp.dept_id, is_deleted=0, employ_status="在职") if x.user_id}
    rows = reports.query_reports(db, list(names), t.day - timedelta(days=t.days - 1), t.day)
    return lines(f"{r.report_date} {names[r.employee_id]}：{r.content}" for r in rows)


def leads(db, uid, t):
    if t.intent == "leads":
        rows = crm.get_leads(db, t.keyword, t.status, uid)
        return lines(f"#{r.id} {r.customer_name} {r.status} {r.follow_up_history or ''}" for r in rows)
    if t.intent == "add_lead":
        require(t.keyword, "请补充客户姓名。")
        data = CrmLeadCreate(customer_name=t.keyword, contact_info=t.contact,
                             background_info=t.content, owner_employee_id=uid)
        def save():
            rid = crm.create_lead(db, data.model_dump()).id
            db.commit()
            return rid
        return Action(f"新增意向客户 {t.keyword} {t.contact or ''} {t.content or ''}", save)
    require(t.record_id and t.status in ("新增意向", "跟进中", "已签约", "已流失"),
            "请提供客户记录编号和目标状态（新增意向、跟进中、已签约、已流失）。")
    r = crm.get_lead_by_id(db, t.record_id)
    if not r or r.owner_employee_id != uid:
        raise Denied
    def update():
        crm.update_lead(db, r, {"status": t.status})
        db.commit()
        return t.record_id
    return Action(f"客户 #{r.id} {r.customer_name}：{r.status} → {t.status}", update)


def academic(db, emp, role, t):
    if role != "管理员":
        raise Denied
    rid = t.record_id
    sid = t.student_id
    if t.keyword and not sid and t.intent in ("scores", "leaves", "tickets", "add_score"):
        matches = db.query(SysUser).filter_by(user_type="STUDENT", real_name=t.keyword).limit(10).all()
        require(len(matches) == 1, "请指定学生编号。匹配编号：" + "、".join(str(x.id) for x in matches))
        sid = matches[0].id
    if t.intent == "scores":
        require(sid, "请提供学生姓名或编号。")
        _, rows = scores.get_score_wide_table(db, ScoreQuery(student_id=sid, course_name=t.course))
        return lines(f"#{r['id']} {r['student_name']} {r['course_name']} {r['score']}" for r in rows)
    if t.intent == "add_score":
        require(sid and t.course and t.score is not None, "请提供学生编号、课程和分数。")
        student = db.query(SysUser).filter_by(id=sid, user_type="STUDENT").one_or_none()
        require(student, "请核对学生编号。")
        return Action(f"新增成绩 学生 #{sid} {student.real_name} {t.course} {t.score}",
                      lambda: scores.create_score(db, sid, t.course, t.score))
    if t.intent == "edit_score":
        require(rid and t.score is not None, "请提供成绩记录编号及新分数。")
        r = scores.get_score_by_id(db, rid)
        require(r, "未找到成绩，请核对编号。")
        return Action(f"成绩 #{rid} 学生 #{r.student_id} {r.course_name}：{r.score} → {t.score}",
                      lambda: scores.update_score(db, rid, score=t.score))
    if t.intent == "leaves":
        rows = leaves.query_leaves(db, sid, t.status)
        return lines(f"请假 #{r.id} 学生 #{r.student_id} {r.start_time} 至 {r.end_time} {r.status}" for r in rows)
    if t.intent == "approve":
        require(rid and t.status in ("已通过", "已驳回"), "请提供请假单编号及通过或驳回。")
        r = leaves.get_leave_by_id(db, rid)
        if not r or r.approver_id != emp.user_id or r.status != "待审批":
            raise Denied
        return Action(f"请假 #{rid} 学生 #{r.student_id} {r.start_time} 至 {r.end_time} → {t.status}",
                      lambda: leaves.approve_leave(db, rid, emp.user_id, t.status))
    if t.intent == "tickets":
        rows = tickets.query_tickets(db, sid, t.status)
        return lines(f"投诉 #{r.id} 学生 #{r.student_id} {r.status} {r.content}" for r in rows)
    if t.intent == "handle":
        require(rid and t.status in ("处理中", "已解决"), "请提供投诉单编号及处理中或已解决。")
        require(t.status != "已解决" or t.content, "请补充解决方案。")
        r = tickets.get_ticket_by_id(db, rid)
        require(r and r.status != "已解决", "请提供未解决的投诉单编号。")
        def handle():
            if t.status == "处理中":
                return tickets.update_ticket_status(db, rid, t.status, operator=emp.real_name, note=t.content)
            # 原 DAO 结单同时标记已通知。此入口没有推送通道，保留待通知状态。
            r.status = t.status
            r.solution = t.content
            r.is_notified = 0
            tickets._append_history(r, t.status, emp.real_name, t.content)
            db.commit()
            return True
        return Action(f"投诉 #{rid} {r.content} {r.status} → {t.status} {t.content or ''}", handle)
    raise Denied


def prepare(db, emp, role, task):
    if task.intent == "contact":
        return contacts(db, task.keyword)
    if task.intent in ("submit", "daily", "team"):
        return daily(db, emp, role, task)
    if task.intent in ("leads", "add_lead", "lead_status"):
        return leads(db, emp.user_id, task)
    return academic(db, emp, role, task)
