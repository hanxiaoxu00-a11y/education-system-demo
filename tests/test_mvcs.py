# ==================================================================
# tests/test_mvcs.py — 分层与事务测试
# ==================================================================
# 用途：检查项目分层、跨入口业务一致性和事务回滚。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 内存数据库、事务一致性
# 工作原理：
#   1. 准备内存数据库和测试客户端。
#   2. 对照不同入口结果，模拟失败并检查报名计数是否回滚。
# ==================================================================

"""在同一内存数据库中验证跨入口的业务规则。"""
from pathlib import Path
import ast
from datetime import date

import pytest
from fastapi.testclient import TestClient
from services.sys_user_service import _hash_password
from sqlalchemy import create_engine
from types import SimpleNamespace
from datetime import datetime
from models.events import EventLecture
from models.events import EventRegistration
from services import customer_service_service as events
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from db_manager import get_db
from main import app
from core.auth import issue
from models.sys_user import SysUser
from models.org import EmployeeInfo
from models.employee_daily_report import EmployeeDailyReport
from models.care import StudentFeedbackTicket
from models.education import StudentAdminService
from services.reports.daily_summary import build_summary_metrics
from services.reports.weekly_feedback import build_weekly_metrics


@compiles(TINYINT, "sqlite")
def tiny(*args, **kwargs):
    return "INTEGER"


@pytest.fixture
def client():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    for model in (SysUser, EmployeeInfo, EmployeeDailyReport, StudentFeedbackTicket, StudentAdminService):
        model.__table__.create(engine)
    with Session(engine) as db:
        db.add(SysUser(id=1, username="demo", real_name="测试主管", user_type="EMPLOYEE", password_hash=_hash_password("test-only")))
        db.add(EmployeeInfo(user_id=1, real_name="测试主管", emp_no="E1", dept_id="A",
                            dept_name="财务", job_title="主管", job_category="职能"))
        db.commit()

    def session():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = session
    try:
        with TestClient(app, headers={"Authorization": "Bearer " + issue(1)}) as c:
            yield c, engine
    finally:
        app.dependency_overrides.pop(get_db)
        engine.dispose()


def test_shared_daily(client):
    c, engine = client
    day = "2026-01-01"
    first = c.post("/daily", json=dict(real_name="测试主管", report_date=day, content="初稿"))
    assert first.status_code == 200, first.text
    updated = c.post("/employee_daily_report/", json=dict(report_date=day, content="终稿"))
    assert updated.status_code == 201, updated.text
    assert updated.json()["id"] == first.json()["id"]
    with Session(engine) as db:
        assert db.query(EmployeeDailyReport).one().content == "终稿"
        assert build_summary_metrics(db, date(2026, 1, 1), date(2026, 1, 2))
    assert c.get("/employee_daily_report/987").status_code == 404


def test_leave_and_ticket(client):
    c, engine = client
    data = dict(student_id=3, start_time="2026-01-02T10:00", end_time="2026-01-01T10:00")
    assert c.post("/student/leaves", json=data).status_code == 400
    data["end_time"] = "2026-01-03T10:00"
    assert c.post("/student/leaves", json=data).json()["id"] == 1
    assert c.put("/student/leaves/1/approve", json=dict(approver_id=1, action="已通过")).is_success
    assert c.get("/student/leaves/1").json()["status"] == "已通过"
    assert c.post("/student/tickets", json=dict(student_id=3, content="模拟反馈")).is_success
    assert c.put("/student/tickets/1/status", json=dict(status="处理中")).is_success
    with Session(engine) as db:
        assert "处理中" in db.get(StudentFeedbackTicket, 1).process_history
        assert build_weekly_metrics(db, date(2026, 1, 1), date(2026, 1, 8))


def test_structure(client):
    c, _ = client
    assert c.get("/").is_success
    assert c.get("/static/sqls/sysuser增加email.sql").status_code == 404
    assert "/employee_agent/chat" in c.get("/openapi.json").json()["paths"]
    for path, methods in c.get("/openapi.json").json()["paths"].items():
        if path != "/sys/user/login":
            assert all(op.get("security") for op in methods.values()), path
    root = Path(__file__).resolve().parents[1]
    for folder in ("controllers", "services", "dao", "agents", "reports"):
        for path in (root / folder).rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8-sig"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and folder == "controllers":
                    assert (node.module or "").split(".")[0] != "dao", path
                if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "db":
                    forbidden = {"commit", "rollback"} if folder == "dao" else {"query", "execute", "scalar", "scalars"}
                    assert node.attr not in forbidden, path


def test_registration_rolls_back_with_counter(client, monkeypatch):
    _, engine = client
    for model in (EventLecture, EventRegistration):
        model.__table__.create(engine)
    with Session(engine) as db:
        db.add(EventLecture(event_name="模拟讲座", start_time=datetime(2027, 1, 1)))
        db.commit()
        payload = SimpleNamespace(event_id=1, customer_id_card="demo", customer_name="测试",
                                  customer_phone="000", status=None)
        def fail(*args):
            raise RuntimeError("模拟更新失败")
        with monkeypatch.context() as patch:
            patch.setattr(events.dao.events, "update", fail)
            with pytest.raises(RuntimeError, match="模拟更新失败"):
                events.event_registration_add(db, payload)
        assert db.query(EventRegistration).count() == 0
        events.event_registration_add(db, payload)
        assert db.query(EventRegistration).count() == db.get(EventLecture, 1).current_participants == 1
