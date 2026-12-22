# -*- coding: utf-8 -*-
# ==================================================================
# tests/test_my_modules_hxx.py — 企业接口用例
# ==================================================================
# 用途：验证通讯录查询和请假时间校验。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 边界输入、状态码
# 工作原理：
#   1. 分别发送匹配、未匹配及时间倒置的请求。
#   2. 检查查询结果、未找到响应和日期错误。
# ==================================================================

"""企业侧模块接口测试（员工通讯录 / 请假）。

覆盖三类情况：
    1. 正常路径：按关键词能查到联系人
    2. 业务兜底：查不到时返回 404，而不是空列表
    3. 边界校验：请假开始时间晚于结束时间，必须 400 拒绝

运行前提：先用 `python main.py` 启动后端（默认 http://127.0.0.1:8000）。
运行方式：
    python -m pytest tests/test_my_modules.py -v

可用环境变量 MY_API_BASE 覆盖地址，例如：
    $env:MY_API_BASE = "http://192.168.1.10:8000"
"""
import os

import requests

# 测试一律直连本地服务：本机开着系统代理（如 Clash）时，requests 会把 localhost
# 请求也发给代理导致连接被中断，故显式绕过（与 tests/conftest.py 保持一致）
os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1")
os.environ.setdefault("no_proxy", "localhost,127.0.0.1")

BASE_URL = os.environ.get("MY_API_BASE", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT = 10

# 演示数据中「张伟」的 sys_user.id，请假用例复用它
STUDENT_ID = 5


# ============================================================
# 测试 1：按关键词查联系人，正常能查到
# ============================================================
def test_contacts_found_by_keyword():
    """输入「运维」，应返回 200，结构正确，且结果里带联系方式。

    对应实现：controllers/contact.py -> services/contact.py -> dao/contact.py
    """
    resp = requests.get(
        f"{BASE_URL}/employee/contacts",
        params={"keyword": "运维"},
        timeout=TIMEOUT,
    )

    assert resp.status_code == 200, resp.text
    body = resp.json()

    # 统一返回结构：code=0 表示成功
    assert body["code"] == 0
    assert body["keyword"] == "运维"
    # 演示数据里「IT运维管理员」「运维工程师」都应命中
    assert body["count"] >= 1
    assert body["count"] == len(body["data"])

    # 每条记录都带齐 7 个字段，且至少有一条留下联系方式
    expected_fields = {
        "real_name", "dept_name", "job_title",
        "work_phone", "mobile", "email", "office_room",
    }
    for item in body["data"]:
        assert expected_fields <= set(item.keys())

    assert any(item.get("mobile") or item.get("work_phone") for item in body["data"])


# ============================================================
# 测试 2：关键词查不到时，必须 404，而不是返回空列表
# ============================================================
def test_contacts_not_found_returns_404():
    """一个肯定不存在的关键词，应返回 404 并给出明确提示。

    对应实现：contact.py 中 `if not rows: raise HTTPException(404, ...)`
    这条规则的意义：让上游（如 Dify 工作流）能区分"查无此人"和"接口异常"。
    """
    resp = requests.get(
        f"{BASE_URL}/employee/contacts",
        params={"keyword": "完全不存在的部门xyzxyz"},
        timeout=TIMEOUT,
    )

    assert resp.status_code == 404, resp.text
    assert "未查询到相关联系人" in resp.text


# ============================================================
# 测试 3：请假开始时间晚于结束时间，必须 400 拒绝
# ============================================================
def test_leave_reject_start_after_end():
    """开始时间 12:00 晚于结束时间 09:00，接口应拒绝且不建单。

    对应实现：api/student_leave.py 中
        `if body.start_time >= body.end_time: raise HTTPException(400, ...)`
    这条校验必须在落库之前，否则会写入一张时间倒挂的请假单。
    """
    payload = {
        "student_id": STUDENT_ID,
        "start_time": "2026-12-01 12:00:00",
        "end_time": "2026-12-01 09:00:00",  # 故意倒挂
        "reason": "pytest-时间倒挂用例",
    }
    resp = requests.post(
        f"{BASE_URL}/student/leaves",
        json=payload,
        timeout=TIMEOUT,
    )

    assert resp.status_code == 400, resp.text
    assert "开始时间必须早于结束时间" in resp.text

    # 反向验证：这张单不应该被建出来
    listed = requests.get(
        f"{BASE_URL}/student/leaves",
        params={"student_id": STUDENT_ID, "limit": 100},
        timeout=TIMEOUT,
    )
    assert listed.status_code == 200, listed.text
    reasons = [row.get("reason") for row in listed.json()["data"]]
    assert "pytest-时间倒挂用例" not in reasons
