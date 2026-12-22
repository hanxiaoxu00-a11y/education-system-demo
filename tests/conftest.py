# ==================================================================
# tests/conftest.py — 接口测试夹具
# ==================================================================
# 用途：复用学生接口调用和测试数据构造逻辑。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - pytest 夹具、测试数据
# 工作原理：
#   1. 准备请求帮助函数及唯一测试文本。
#   2. 为测试创建请假申请和反馈工单。
# ==================================================================

"""学生智能助手 API 测试的公共配置与构造器

运行前提：`python main.py` 已启动。
可用环境变量 STUDENT_API_BASE 覆盖接口地址（默认 http://127.0.0.1:8000/student_agent）。
"""
import os
import uuid

import requests

# 测试一律直连本地服务：本机开着系统代理（如 Clash）时，requests 会把 localhost
# 请求也发给代理导致 Connection aborted（ISSUE-033），故显式绕过
os.environ.setdefault('NO_PROXY', 'localhost,127.0.0.1')
os.environ.setdefault('no_proxy', 'localhost,127.0.0.1')

BASE_URL = os.environ.get('STUDENT_API_BASE', 'http://127.0.0.1:8000/student_agent')
TIMEOUT = 90  # 部分接口会发邮件，SMTP 耗时较长

HEADTEACHER_ID = 1  # 王建国，4 个演示班级的班主任
OTHER_TEACHER_ID = 2  # 李思远，非班主任
TEST_STUDENT = 'zhangwei'  # 张伟，邮箱指向测试邮箱


def api_post(path: str, payload: dict | None = None, params: dict | None = None):
    return requests.post(f'{BASE_URL}{path}', json=payload, params=params, timeout=TIMEOUT)


def unique_text(prefix: str) -> str:
    return f'{prefix}-{uuid.uuid4().hex[:8]}'


def create_leave(student=TEST_STUDENT, **overrides) -> dict:
    """创建一条请假单，返回 (response, 单号)。事由默认带随机后缀防止与历史数据混淆"""
    payload = {
        'student_id': student,
        'reason': unique_text('pytest请假'),
        'start_time': '2026-12-01 09:00:00',
        'end_time': '2026-12-01 12:00:00',
    }
    payload.update(overrides)
    resp = api_post('/请假', payload)
    assert resp.status_code == 200, resp.text
    return resp, resp.json()['data']['id']


def create_ticket(student=TEST_STUDENT, content=None) -> int:
    resp = api_post('/投诉或建议', {
        'student_id': student,
        'content': content or unique_text('pytest投诉'),
    })
    assert resp.status_code == 200, resp.text
    return resp.json()['data']['id']
