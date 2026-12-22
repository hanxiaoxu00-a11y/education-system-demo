# ==================================================================
# agents/employee/workflow.py — 企业对话编排
# ==================================================================
# 用途：协调多轮补充、写入预览、确认和取消。
# 难度：⭐⭐⭐⭐⭐（5 星）
# ==================================================================
# 核心概念：
#   - 会话锁、待确认快照、权限复核
# 工作原理：
#   1. 按员工加锁，读取待办并校验角色。
#   2. 分派知识检索或业务工具，确认时重新比对目标快照。
# ==================================================================

"""最近五轮记忆和独立确认快照，确认一次即消费。"""
import logging
from datetime import datetime, timezone, timedelta
from threading import Lock
from time import monotonic
from agents.employee.middleware.audit import audited
from agents.employee.middleware import allowed, blocked
from agents.employee.memory.manager import observe
from agents.employee.memory.preference import command
from agents.employee.router import draft, route
from services.employee_operations import Action, Denied, Missing, employee, lock_target, prepare
_locks = [Lock() for _ in range(128)]
log = logging.getLogger(__name__)

@audited
def converse(db, uid, body, request_id=None):
    def execute(db, history):
        try:
            return turn(db, uid, body, history)
        except Denied:
            return result(body, "denied", "身份或权限不符，或记录已不可操作。", "failed")
        except Exception as exc:
            log.warning("企业助手处理异常 %s", type(exc).__name__)
            return result(body, "error", "处理失败，如涉及提交请先查询记录核实结果。", "failed")
    with _locks[uid % len(_locks)]:
        try:
            return observe((uid, body.session_id), body.message, execute, monotonic(), db, request_id)
        except Exception as exc:
            db.rollback()
            log.error("employee_agent unavailable=%s", type(exc).__name__)
            failure = result(body, "error", "会话保存失败，请重新查询状态后再操作。", "failed")
            failure["data"].update(turn=0, memory_turns=0, elapsed_ms=0, summarized_turns=0,
                                   memory_saved=False, usage={})
            return failure

def result(body, intent, reply, status="completed", sources=None):
    return {"code": 1 if status == "failed" else 0, "data": {
        "session_id": body.session_id, "intent": intent, "reply": reply, "status": status,
        "need_confirmation": status == "waiting_confirmation", "sources": sources or []}}

def turn(db, uid, body, history):
    message = body.message
    previous, preview = history.pending
    if blocked(message):
        return result(body, "blocked", "请移除凭据或越权指令后重新发送。当前待办已取消。", "failed")
    confirming = message in ("确认", "确认提交", "确认执行", "确认覆盖")
    if confirming and preview:
        # MySQL 可重复读下，确认前锁定目标并重新读取业务数据。
        lock_target(db, uid, previous)
    emp, role = employee(db, uid)
    if response := command(message, history.profile):
        history.next_task = history.pending
        return result(body, "preference", response)
    if message in ("取消", "算了", "取消操作"):
        return result(body, "cancel", "当前任务已取消。", "cancelled")
    if confirming and not preview:
        return result(body, "unknown", "没有待确认操作，请重新发起。", "failed")
    today = datetime.now(timezone(timedelta(hours=8))).date()
    task = previous if confirming else draft(route(message, previous if not preview else None, today, history), history.profile.payload if history.profile else {})
    if task.day is None:
        task.day = today
    intent = task.intent
    if not allowed(intent, role):
        raise Denied
    if intent == "hello":
        return result(body, intent, "你好！我可以查办公联系方式、解答入职问题、查询或提交日报，并按权限办理客户和教务业务。")
    if intent == "unknown":
        return result(body, intent, "未识别该操作。可以试试“财务怎么联系”“查询今天的日报”或“提交日报”。")
    if intent == "guide":
        from agents.knowledge.employee import answer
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
    history.next_task = task, snapshot
    return result(body, intent, reply, status)
