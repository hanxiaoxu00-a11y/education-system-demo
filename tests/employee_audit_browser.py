"""隔离 MySQL + 本机 Chrome 验证真实用量、超时和本地指令的调试面板。"""
import os
from unittest.mock import patch
from uuid import uuid4
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from employee_live import engine, seed, get_db
from main import app
from models.model_audit import ModelAudit


def run():
    if engine.url.host not in ("localhost", "127.0.0.1") or engine.dialect.name != "mysql":
        raise RuntimeError("只允许本机 MySQL")
    os.environ.update(EMPLOYEE_AGENT_ENABLED="1", EMPLOYEE_AGENT_MYSQL_MEMORY="1", EMPLOYEE_AGENT_LLM="1")
    name = "employee_agent_test_" + uuid4().hex[:12]
    with engine.connect() as conn:
        conn.exec_driver_sql(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4")
    print("isolated", name, flush=True)
    test = create_engine(engine.url.set(database=name), hide_parameters=True)
    with test.connect() as conn:
        seed(conn, temporary=False)

    def database():
        with Session(test) as db:
            yield db

    app.dependency_overrides[get_db] = database
    with TestClient(app) as client, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.set_default_timeout(12000)
        def dispatch(route):
            req = route.request
            if not req.url.startswith("http://127.0.0.1/"):
                return route.abort()
            headers = {k:v for k,v in req.headers.items() if k in ("authorization","content-type")}
            r = client.request(req.method, req.url, headers=headers, content=req.post_data_buffer)
            route.fulfill(status=r.status_code, body=r.content, content_type=r.headers.get("content-type","text/plain"))

        page.route("**/*", dispatch)
        page.goto("http://127.0.0.1/")
        page.click('[data-entry="EMPLOYEE"]')
        page.fill('[name="username"]', "demo1")
        page.fill('[name="password"]', "test-only")
        page.click("#loginForm .primary")
        page.locator("#moduleGrid button").filter(has_text="老师智能助手").click()

        def send(message, index):
            page.fill("#chatInput", message)
            page.click("#chatForm button")
            panel = page.locator(".usage-panel").nth(index)
            panel.locator("summary").click(timeout=45000)
            return panel.inner_text()

        assert "本轮未调用模型" in send("你好", 0)
        data = send("我想找财务部门的同事，能给我办公号码吗", 1)
        assert "意图识别" in data and "成功" in data
        page.set_viewport_size({"width":390, "height":844})
        with patch("core.utils.llm._build_openai_client", side_effect=TimeoutError):
            error = send("请帮我找负责财务的同事", 2)
        assert "超时" in error and "未知" in error
        assert page.locator(".usage-panel").last.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
        with Session(test) as db:
            rows = db.query(ModelAudit).all()
            assert any(r.status == "timeout" and r.total_tokens is None for r in rows)
            assert any(r.status == "ok" and f"{r.total_tokens:,} Token" in data for r in rows)
            print("PASS Chrome / mobile, audit rows", len(rows), "tokens", sum(r.total_tokens or 0 for r in rows))
        browser.close()
    test.dispose()


if __name__ == "__main__":
    run()
