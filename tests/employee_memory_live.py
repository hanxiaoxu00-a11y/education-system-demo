"""仅在自动生成的本机隔离库中跨进程恢复草稿，并发确认同一个请求。"""
from concurrent.futures import ThreadPoolExecutor
import os
import re
import subprocess
import sys
from uuid import uuid4
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from employee_live import engine, seed, EmployeeDailyReport
from agents.employee.workflow import converse
from schemas.employee_agent_body import Chat
from models.employee_memory import PendingTask
from dao.employee_memory import page

os.environ.update(EMPLOYEE_AGENT_MYSQL_MEMORY="1", EMPLOYEE_AGENT_LLM="0")
assert engine.url.host in ("127.0.0.1", "localhost") and engine.url.drivername.startswith("mysql")
name = sys.argv[1] if len(sys.argv) > 1 else "employee_agent_test_" + uuid4().hex[:12]
assert re.fullmatch(r"employee_agent_test_[a-f0-9]{12}", name) and name != engine.url.database
test = create_engine(engine.url.set(database=name), hide_parameters=True)


def send(message, request_id=None, sid="restore"):
    with Session(test) as db:
        result = converse(db, 1, Chat(session_id=sid, message=message), request_id)
        return result["data"]


if __name__ == "__main__":
    if len(sys.argv) == 1:
        with engine.connect() as conn:
            conn.exec_driver_sql(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4")
        print("isolated", name, flush=True)
        with test.connect() as conn:
            seed(conn, temporary=False)
        assert send("记住日报格式为分点式")["memory_saved"]
        assert send("提交日报")["status"] == "waiting_input"
        for stage in ("preview", "confirm"):
            subprocess.run([sys.executable, "-B", __file__, name, stage], check=True)
    elif sys.argv[2] == "preview":
        assert "分点式" in send("查询偏好", sid="other")["reply"]
        assert send("完成三个项目")["status"] == "waiting_confirmation"
    else:
        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(lambda _: send("确认提交", "repeat"), range(2)))
        assert replies[0] == replies[1] and replies[0]["status"] == "completed"
        assert send("确认提交")["status"] == "failed"
        with Session(test) as db:
            assert db.query(EmployeeDailyReport).count() == 1
            assert db.query(PendingTask).count() == 0
            assert [n for n, _ in page(db, (1, "restore"), after=2)] == [3, 4]
        assert send("忘记偏好")["memory_saved"]
        assert "未设置" in send("查询偏好", sid="other")["reply"]
        print("PASS restart, concurrent replay, one write, pagination, preferences")
