"""单进程 MVP。只保存待补参数及确认快照，确认一次即消费。"""
import logging
from datetime import datetime, timezone, timedelta
from threading import Lock
from time import monotonic
from agent.router import draft, route
from agent.tools import Action, Denied, Missing, employee, lock_target, prepare

_pending = {}
_guard = Lock()
_locks = [Lock() for _ in range(128)]
log = logging.getLogger(__name__)


def converse(db, uid, body):
    with _locks[uid % len(_locks)]:
        try:
            return turn(db, uid, body)
        except Denied:
            return result(body, "denied", "身份或权限不符，或记录已不可操作。", "failed")
        except Exception as exc:
            db.rollback()
            log.warning("企业助手处理异常 %s", type(exc).__name__)
            return result(body, "error", "处理失败，如涉及提交请先查询记录核实结果。", "failed")


def result(body, intent, reply, status="completed", sources=None):
    return {"code": 1 if status == "failed" else 0, "data": {
        "session_id": body.session_id, "intent": intent, "reply": reply, "status": status,
        "need_confirmation": status == "waiting_confirmation", "sources": sources or []}}


def turn(db, uid, body):
    key = uid, body.session_id
    message = body.message
    with _guard:
        now = monotonic()
        for k in [k for k, v in _pending.items() if v[0] <= now]:
            del _pending[k]
        _, previous, preview = _pending.pop(key, (0, None, None))

    confirming = message in ("确认", "确认提交", "确认执行", "确认覆盖")
    if confirming and preview:
        # MySQL 可重复读下，在建立本轮查询快照之前先锁定待确认记录。
        lock_target(db, uid, previous)
    emp, role = employee(db, uid)
    if message in ("取消", "算了", "取消操作"):
        return result(body, "cancel", "当前任务已取消。", "cancelled")
    if confirming and not preview:
        return result(body, "unknown", "没有待确认操作，请重新发起。", "failed")
    today = datetime.now(timezone(timedelta(hours=8))).date()
    task = previous if confirming else draft(route(message, previous if not preview else None, today))
    if task.day is None:
        task.day = today
    intent = task.intent
    if intent == "hello":
        return result(body, intent, "你好！我可以查办公联系方式、解答入职问题、查询或提交日报，并按权限办理客户和教务业务。")
    if intent == "unknown":
        return result(body, intent, "未识别该操作。可以试试“财务怎么联系”“查询今天的日报”或“提交日报”。")
    if intent == "guide":
        from knowledge.employee import answer
        try:
            text, sources = answer(message)
            return result(body, intent, text, sources=sources)
        except Exception as exc:
            log.warning("入职检索不可用 %s", type(exc).__name__)
            return result(body, intent, "入职知识库暂不可用，请联系行政部门。", "failed")
    try:
        action = prepare(db, emp, role, task)
    except Missing as exc:
        reply, snapshot, status = str(exc), None, "waiting_input"
    else:
        if not isinstance(action, Action):
            return result(body, intent, action)
        if confirming:
            if preview != action.preview:
                return result(body, intent, "目标记录已变化，请重新发起。", "failed")
            saved = action.execute()
            if not saved:
                return result(body, intent, "未完成操作，请重新查询。", "failed")
            suffix = "" if saved is True else f"（记录 #{saved}）"
            return result(body, intent, "操作成功" + suffix)
        snapshot = action.preview
        reply = snapshot + "\n请回复“确认提交”或“取消”。"
        status = "waiting_confirmation"
    with _guard:
        if len(_pending) >= 2048:
            return result(body, intent, "待处理会话已满，请稍后重试。", "failed")
        _pending[key] = monotonic() + 1800, task, snapshot
    return result(body, intent, reply, status)
