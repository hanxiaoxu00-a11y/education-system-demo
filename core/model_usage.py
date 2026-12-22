# ==================================================================
# core/model_usage.py — 模型用量统计
# ==================================================================
# 用途：按请求累计模型调用次数和令牌用量。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - ContextVar、调用上限、Token 用量
# 工作原理：
#   1. 从 ContextVar 取得计数器，检查单轮四次调用上限。
#   2. 读取 SDK 响应中的用量并累加重试消耗。
# ==================================================================

"""按请求累计 SDK 的实际用量，包括 JSON 解析失败后重试的调用。"""
from contextvars import ContextVar
import re
from contextlib import contextmanager
from time import monotonic

trace = ContextVar("employee_call_trace", default=None)
purpose = ContextVar("model_purpose", default="其他")
FIELDS = ("prompt_tokens", "completion_tokens", "total_tokens")


@contextmanager
def operation(label):
    """将业务用途关联到本次操作内的全部 SDK 尝试。"""
    token = purpose.set(label)
    calls = trace.get()
    start = len(calls) if calls is not None else 0
    try:
        yield
    except Exception:
        if calls and len(calls) > start and calls[-1]["status"] == "ok":
            calls[-1]["status"] = "invalid_result"
        raise
    finally:
        purpose.reset(token)


usage = ContextVar("model_usage", default=None)
secret = re.compile(r"(?i)(?:sk-[\w-]{12,}|bearer\s+[\w.-]{10,}|eyJ[\w-]+\.[\w-]+\.[\w-]+|(?:密码|password|api[_-]?key)\s*[:=：]\s*\S+)")

def begin_call():
    counts = usage.get()
    if counts is not None:
        if counts["total_tokens"] >= 8192:
            raise ValueError("单轮已报告用量达到预算")
        if counts["calls"] >= 4:
            raise ValueError("单轮模型调用已达上限")
        counts["calls"] += 1

@contextmanager
def attempt(model):
    """预算拦截不算实际调用。连接失败、超时等仍记录一次尝试。"""
    begin_call()
    calls = trace.get()
    if calls is None:
        yield
        return
    item = dict(seq=len(calls) + 1, purpose=purpose.get(), model=model[:128],
                status="failed", **dict.fromkeys(FIELDS))
    calls.append(item)
    started = monotonic()
    try:
        yield
        item["status"] = "ok"
    except Exception as exc:
        if "timeout" in type(exc).__name__.lower():
            item["status"] = "timeout"
        raise
    finally:
        item["elapsed_ms"] = round((monotonic() - started) * 1000)


def record(response):
    counts = usage.get()
    info = getattr(response, "usage", None)
    if counts is None or info is None:
        return
    values = {key: getattr(info, key, None) for key in FIELDS}
    if values["total_tokens"] is not None:
        counts["reported"] += 1
    for key, value in values.items():
        counts[key] += value or 0
    if calls := trace.get():
        calls[-1].update(values)


def invalid_json():
    if calls := trace.get():
        calls[-1]["status"] = "invalid_json"
