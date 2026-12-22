# ==================================================================
# tests/employee_live.py — 企业助手本机联调
# ==================================================================
# 用途：在本机独立 MySQL 库中检查真实业务链路。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 临时数据库、联调
# 工作原理：
#   1. 搭建隔离表并替换数据库依赖。
#   2. 发送对话和写入请求，核对返回与持久化结果。
# ==================================================================

"""手动联调。仅本机 MySQL，独立随机库和临时表，绝不调用 main.py。"""
import os
import uuid
from datetime import datetime
from fastapi.testclient import TestClient
from services.sys_user_service import _hash_password
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateTable
from controllers.employee_agent_api import create_demo_app
from services.employee_operations import SysUser, Employee, EmployeeDailyReport, scores, leaves, tickets, crm
from db_manager import engine, get_db


def seed(conn, temporary=True):
    from pathlib import Path
    ddl = (Path("sqls") / "employee_memory.sql").read_text(encoding="utf8")
    conn.exec_driver_sql(ddl)
    conn.exec_driver_sql(Path("sqls/employee_model_call_audit.sql").read_text("utf8"))
    from models.employee_memory import MEMORY_TABLES
    for table in MEMORY_TABLES:
        table.create(conn)
    models = (SysUser, Employee, EmployeeDailyReport, scores.StudentScore, leaves.StudentAdminService,
              tickets.StudentFeedbackTicket, crm.CrmLead)
    for model in models:
        ddl = str(CreateTable(model.__table__).compile(dialect=conn.dialect))
        conn.exec_driver_sql(ddl.replace("CREATE TABLE", "CREATE TEMPORARY TABLE", 1) if temporary else ddl)
    conn.commit()
    with Session(conn) as session:
        for uid in (1, 2, 3, 4):
            session.add(SysUser(id=uid, username="demo"+str(uid), real_name="测试学生" if uid>2 else "测试员工",
                                user_type="STUDENT" if uid>2 else "EMPLOYEE", password_hash=_hash_password("test-only"),
                                employee_role="管理员" if uid == 1 else "普通员工"))
            if uid <= 2:
                session.add(Employee(user_id=uid, emp_no="demo"+str(uid), real_name="员工"+str(uid),
                                     dept_id="A", dept_name="财务", job_category="职能", job_title="会计",
                                     work_phone="123", is_public=int(uid==1)))
        session.add(leaves.StudentAdminService(student_id=3, service_type="请假", approver_id=1,
                                              status="待审批", start_time=datetime(2026,1,1)))
        session.add(tickets.StudentFeedbackTicket(student_id=3, content="模拟工单"))
        session.commit()


def run(conn):
    seed(conn)

    def database():
        with Session(conn) as session:
            yield session

    app = create_demo_app()
    app.dependency_overrides[get_db] = database
    os.environ["EMPLOYEE_AGENT_ENABLED"] = "1"
    os.environ["EMPLOYEE_AGENT_LLM"] = "0"
    client = TestClient(app)
    checks = []
    tokens = {}
    for uid in (1, 2):
        login = client.post("/sys/user/login", json={"username": f"demo{uid}", "password": "test-only"})
        assert login.status_code == 200
        tokens[uid] = login.json()["access_token"]

    def ask(msg, expected="", state="completed", uid=1):
        res = client.post("/employee_agent/chat", headers={"Authorization": "Bearer " + tokens[uid]},
                          json={"message": msg, "session_id": "live"})
        assert res.status_code == 200, res.status_code
        data = res.json()["data"]
        assert data["status"] == state and expected in data["reply"], (msg, data["status"], data["intent"])
        if state != "failed":
            assert data["memory_saved"]
        if data["usage"]["calls"]:
            assert data["usage"]["total_tokens"] > 0
            assert data["audit_saved"] and data["usage"]["calls"] == len(data["call_details"])
            print("usage", data["usage"], [c["purpose"] for c in data["call_details"]])
        checks.append(data["intent"])
        return data

    def save(msg):
        ask(msg, state="waiting_confirmation")
        ask("确认提交", "成功")

    ask("你好", "办公")
    ask("财务怎么联系", "123")
    ask("提交日报", state="waiting_input")
    ask("跟进三位客户", state="waiting_confirmation")
    ask("确认", state="failed", uid=2)
    ask("确认", "成功")
    ask("确认", state="failed")
    ask("查询最近一周的日报", "三位")
    ask("提交日报：测试覆盖", "覆盖", "waiting_confirmation")
    ask("取消", state="cancelled")
    ask("查询部门日报", "三位")
    ask("查询部门日报", state="failed", uid=2)
    save("提交日报：已完成复盘")
    ask("今天的日报", "复盘")
    save("新增客户 小王")
    ask("客户1已签约", state="failed", uid=2)
    save("客户1已签约")
    ask("查询客户", "已签约")
    save("录入成绩 3 数学 91")
    save("修改成绩 1 89")
    ask("查询测试学生的成绩", state="waiting_input")
    ask("3", "89")
    ask("查询成绩3", state="failed", uid=2)
    save("请假1已通过")
    ask("查询请假", "已通过")
    ask("请假1已驳回", state="failed")
    save("投诉1处理中")
    save("投诉1已解决 完成回访")
    ask("查询投诉", "已解决")
    with Session(conn) as s:
        assert s.query(EmployeeDailyReport).count() == 1
        assert s.get(tickets.StudentFeedbackTicket, 1).is_notified == 0
    print("MySQL + FastAPI:", len(checks), "requests passed")
    if os.getenv("LIVE_RAG") == "1":
        answer = ask("新人入职需要准备什么")
        assert answer["sources"]
        assert "工牌" in answer["reply"]
        ask("如何报销", "未找到")
        print("RAG sources:", len(answer["sources"]))
    if os.getenv("LIVE_DEEPSEEK") == "1":
        os.environ["EMPLOYEE_AGENT_LLM"] = "1"
        assert ask("我想找财务部门的同事，能给我办公号码吗", "123")["intent"] == "contact"
        if os.getenv("LIVE_RAG") == "1":
            guide = ask("新同事的门禁卡什么时候领取？")
            assert guide["intent"] == "guide" and guide["sources"] and "门禁卡" in guide["reply"]
        preview = ask("提交日报：今天整理三个项目", state="waiting_confirmation")
        assert "项目" in preview["reply"] and "工作记录：今天整理三个项目" not in preview["reply"]
        ask("确认提交", "成功")
        ask("今天的日报", "项目")
        from dao.employee_memory import load
        with Session(conn) as session:
            number, history, summary = load(session, (1, "live"))
            assert number > 5 and len(history) == 5 and sum(summary.values()) == number-5
            print("stored", number, "summary", sum(summary.values()))
        print("DeepSeek: routing + draft passed")


if __name__ == "__main__":
    if engine.url.host not in ("localhost", "127.0.0.1") or not engine.url.drivername.startswith("mysql"):
        raise RuntimeError("只允许本机 MySQL")
    name = "employee_agent_test_" + uuid.uuid4().hex[:12]
    with engine.connect() as db:
        db.exec_driver_sql(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4")
    print("Isolated test database:", name)
    test = create_engine(engine.url.set(database=name), hide_parameters=True)
    try:
        with test.connect() as connection:
            run(connection)
    finally:
        test.dispose()
