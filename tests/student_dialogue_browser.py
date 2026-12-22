# ==================================================================
# tests/student_dialogue_browser.py — 学生浏览器回归
# ==================================================================
# 用途：用 Chrome 检查学生登录、投诉和关怀操作。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - Playwright、请求拦截
# 工作原理：
#   1. 将页面请求转给绑定隔离数据库的 TestClient。
#   2. 操作登录、刷新、确认和撤回，断言界面提示。
# ==================================================================

"""本机 Chrome 界面回归。HTTP 请求只路由给隔离 TestClient，拦截第三方页面。"""
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from uuid import uuid4
from main import app
from db_manager import engine, get_db
from models.sys_user import SysUser
from services.sys_user_service import _hash_password
import os

def run():
    name = os.environ['DIALOGUE_TEST_DB']
    assert name.startswith('student_dialogue_test_') and name[22:].isdigit() and name != engine.url.database
    assert engine.url.host in ('127.0.0.1','localhost')
    test = create_engine(engine.url.set(database=name))
    username = 'browser'+uuid4().hex[:10]
    with Session(test) as db:
        db.add(SysUser(username=username, real_name='测试', password_hash=_hash_password('test-only'),user_type='STUDENT'))
        db.commit()
    def database():
        with Session(test) as db:
            yield db
    app.dependency_overrides[get_db] = database
    with TestClient(app) as client, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.set_default_timeout(3500)
        def dispatch(route):
            req = route.request
            if not req.url.startswith("http://127.0.0.1/"):
                return route.abort()
            headers = {k:v for k,v in req.headers.items() if k in ('authorization','content-type')}
            r = client.request(req.method, req.url, headers=headers, content=req.post_data_buffer)
            route.fulfill(status=r.status_code, body=r.content, content_type=r.headers.get("content-type","text/plain"))
        page.route("**/*", dispatch)
        page.goto("http://127.0.0.1/")
        page.click('[data-entry="STUDENT"]')
        page.fill('[name="username"]', username)
        page.fill('[name="password"]', 'test-only')
        page.click('#loginForm .primary')
        dialog = page.locator('#messages')

        def module(label):
            page.locator('#moduleGrid button').filter(has_text=label).click()

        def click(label):
            dialog.get_by_role('button', name=label, exact=True).last.click()

        def send(message):
            page.fill('#chatInput', message)
            page.click('#chatForm button')

        module("意见与建议")
        dialog.get_by_text("请描述遇到的问题", exact=False).wait_for()
        send("进度未更新")
        dialog.get_by_text("已记录问题",exact=False).wait_for()
        page.reload()
        page.locator('[data-nav="desk"]').click()
        module("意见与建议")
        dialog.get_by_text("进度未更新",exact=True).wait_for()
        send("希望告知最新时间")
        click("确认提交")
        dialog.get_by_text("已提交工单",exact=False).wait_for()
        page.locator('[data-nav="desk"]').click()
        module("心理关怀")
        click("已阅读并同意")
        dialog.get_by_role("button", name="撤回同意").wait_for()
        send("最近考试紧张")
        dialog.get_by_text("学业压力",exact=False).wait_for()
        click("撤回同意")
        dialog.get_by_text("已停止",exact=False).wait_for()
        print("PASS Chrome login, refresh, submit, opt-in, care, withdrawal")
        browser.close()
    test.dispose()

if __name__ == "__main__":
    run()
