"""独立进程中运行，隔离项目初始化、真实配置和网络。"""
import sys
from types import ModuleType
from unittest.mock import Mock
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.mysql import TINYINT
from fastapi.testclient import TestClient

if "db_manager" in sys.modules:
    raise RuntimeError("必须在独立进程中运行")

dbm = ModuleType("db_manager")
dbm.Base = declarative_base()
dbm.engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
sys.modules["db_manager"] = dbm


def get_db():
    with Session(dbm.engine) as db:
        yield db


dbm.get_db = get_db
from api.employee_agent_api import create_demo_app
from agent.tools import SysUser, Employee, EmployeeDailyReport, scores, tickets, leaves, crm
from service import employee_agent_service as service
from knowledge import employee as kb


@compiles(TINYINT, "sqlite")
def tiny(*args, **kwargs):
    return "INTEGER"


app = create_demo_app()
client = TestClient(app)
tables = [m.__table__ for m in (SysUser, Employee, EmployeeDailyReport, scores.StudentScore,
                                 tickets.StudentFeedbackTicket, leaves.StudentAdminService, crm.CrmLead)]
crm.CrmLead.__table__.c.update_time.server_default.arg = text("CURRENT_TIMESTAMP")


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    service._pending.clear()
    monkeypatch.setenv("EMPLOYEE_AGENT_ENABLED", "1")
    monkeypatch.setenv("EMPLOYEE_AGENT_LLM", "0")
    dbm.Base.metadata.drop_all(dbm.engine, tables=tables)
    dbm.Base.metadata.create_all(dbm.engine, tables=tables)
    with Session(dbm.engine) as db:
        for uid in range(1, 5):
            db.add(SysUser(id=uid, username=str(uid), real_name="学生甲" if uid > 2 else "测试员工",
                           password_hash="unused", user_type="EMPLOYEE" if uid <= 2 else "STUDENT",
                           employee_role="管理员" if uid == 1 else "普通员工"))
            if uid <= 2:
                db.add(Employee(user_id=uid, real_name=f"员工{uid}", emp_no=str(uid), dept_id="A",
                                dept_name="财务", job_title="会计", work_phone="123", mobile="999",
                                job_category="职能", is_public=int(uid == 1)))
        db.add(leaves.StudentAdminService(student_id=3, service_type="请假", approver_id=1, status="待审批"))
        db.add(tickets.StudentFeedbackTicket(student_id=3, content="测试工单"))
        db.commit()


def chat(message, uid=1, session="demo", status="completed"):
    res = client.post("/employee_agent/chat", headers={"x-user-id": str(uid)},
                      json={"message": message, "session_id": session})
    data = res.json()["data"]
    assert data["status"] == status, data
    return data["reply"]


def write(message):
    chat(message, status="waiting_confirmation")
    assert "成功" in chat("确认提交")


def test_api(monkeypatch):
    assert "/employee_agent/chat" in app.openapi()["paths"]
    assert client.post("/employee_agent/chat", json={}).status_code == 422
    chat("你好", 3, status="failed")
    monkeypatch.delenv("EMPLOYEE_AGENT_ENABLED")
    assert client.post("/employee_agent/chat", headers={"x-user-id": "1"},
                       json={"message": "你好", "session_id": "demo"}).status_code == 503


def test_contact():
    reply = chat("财务怎么联系")
    assert "123" in reply and "999" not in reply and "员工2" not in reply


def test_report():
    chat("帮我写今天的日报", status="waiting_input")
    chat("跟进三个客户", status="waiting_confirmation")
    chat("确认", 2, status="failed")
    chat("确认", session="other", status="failed")
    chat("确认")
    chat("确认", status="failed")
    assert "三个" in chat("查询最近一周的日报")
    assert "覆盖" in chat("提交日报：四个", status="waiting_confirmation")
    chat("取消", status="cancelled")
    assert "三个" in chat("今天的日报")
    write("提交日报：五个")
    assert "五个" in chat("查询部门日报")
    chat("查询部门日报", 2, status="failed")


def test_change_and_expire(monkeypatch):
    chat("提交日报：草稿", status="waiting_confirmation")
    write_other = lambda msg, state: chat(msg, session="other", status=state)
    write_other("提交日报：新记录", "waiting_confirmation")
    write_other("确认", "completed")
    chat("确认", status="failed")
    chat("提交日报：第二版", status="waiting_confirmation")
    monkeypatch.setattr(service, "monotonic", lambda: 10**15)
    chat("确认", status="failed")
    assert "新记录" in chat("今天的日报")


def test_crm():
    write("新增客户 小王")
    assert "小王" in chat("查询客户")
    chat("客户1已签约", 2, status="failed")
    write("客户1已签约")
    assert "已签约" in chat("查询客户")


def test_academic():
    chat("查询成绩3", 2, status="failed")
    write("录入成绩 3 数学 91")
    write("修改成绩 1 89")
    chat("查询学生甲的成绩", status="waiting_input")
    assert "89" in chat("3")
    write("请假1已通过")
    assert "已通过" in chat("查询请假")
    chat("请假1已驳回", status="failed")
    write("投诉1处理中")
    assert "处理中" in chat("查询投诉")
    write("投诉1已解决 完成回访")
    with Session(dbm.engine) as db:
        record = tickets.get_ticket_by_id(db, 1)
        assert record.is_notified == 0 and record.solution == "完成回访"


def test_switch():
    chat("提交日报：草稿", status="waiting_confirmation")
    chat("查询投诉")
    chat("确认", status="failed")
    assert "没有" in chat("查询今天的日报")


def test_draft(monkeypatch):
    fake = ModuleType("utils.llm")
    fake.ask_deepseek_json = Mock(return_value={"content": "已完成：跟进三人"})
    monkeypatch.setitem(sys.modules, "utils.llm", fake)
    monkeypatch.setenv("EMPLOYEE_AGENT_LLM", "1")
    assert "已完成" in chat("提交日报：跟进三人", status="waiting_confirmation")
    chat("确认")
    assert "已完成" in chat("今天的日报")
    fake.ask_deepseek_json.assert_called_once()


def test_rag(monkeypatch):
    db = Mock()
    db.has_collection.return_value = False
    monkeypatch.setattr(kb, "client", lambda: db)
    monkeypatch.setattr(kb, "embed", lambda texts: [[1.0] * 512 for _ in texts])
    name, count = kb.ingest(db)
    assert count > 0 and name.startswith("employee_knowledge_")
    assert sum(len(c.kwargs["data"]) for c in db.upsert.call_args_list) == count
    first = db.upsert.call_args_list.copy()
    db.has_collection.return_value = True
    assert kb.ingest(db) == (name, count)
    assert db.upsert.call_args_list == first * 2
    db.create_collection.assert_called_once()
    db.search.return_value = [[]]
    assert "未找到" in chat("入职手续")
    db.search.return_value = [[{"distance": .9, "id": 1, "entity": {
        "source": "指南", "section": "入职", "content": "模拟答案"}}]]
    assert "模拟答案" in chat("入职手续")
    db.search.side_effect = TimeoutError
    chat("入职手续", status="failed")
    chat("你好")


def test_llm(monkeypatch):
    fake = ModuleType("utils.llm")
    fake.ask_deepseek_json = Mock(return_value={"intent": "contact", "keyword": "财务"})
    monkeypatch.setitem(sys.modules, "utils.llm", fake)
    monkeypatch.setenv("EMPLOYEE_AGENT_LLM", "1")
    assert "123" in chat("会计在哪儿")
    fake.ask_deepseek_json.return_value = {"intent": "delete"}
    chat("执行未知操作", status="failed")


def test_embedding_contract(monkeypatch):
    response = Mock()
    monkeypatch.setattr(kb.httpx, "post", Mock(return_value=response))
    response.json.return_value = {"data": [{"index": 1, "embedding": [2.0] * 512},
                                            {"index": 0, "embedding": [1.0] * 512}]}
    assert kb.embed(["甲", "乙"])[0][0] == 1.0
    response.json.return_value = {"data": [{"index": 0, "embedding": [1]}]}
    with pytest.raises(ValueError):
        kb.embed(["甲"])
