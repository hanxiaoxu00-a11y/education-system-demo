"""以单次请求为事务边界，管理五轮上下文、任务和摘要。"""
import os
from collections import OrderedDict
from threading import Lock
from models.employee_memory import Digest
from services.employee_operations import employee, Denied
from sqlalchemy.orm import Session
from core.model_usage import usage, secret, trace
from dao import employee_memory as records
from agents.employee.middleware import graph, allowed
from . import task_state, summary
from .short_term import History

_sessions = OrderedDict()
_guard = Lock()


def local_history(key, now):
    with _guard:
        while _sessions and next(iter(_sessions.values()))[0] <= now:
            _sessions.popitem(last=False)
        return _sessions.get(key, (0, 0, History([], {})))[1:]


def discard_local(key):
    with _guard:
        if key in _sessions:
            _sessions[key][2].pending = (None, None)


def observe(key, message, execute, now, db, request_id=None):
    persistent = os.getenv("EMPLOYEE_AGENT_MYSQL_MEMORY", "1") == "1"
    if persistent:
        discard_local(key)
        # 避免历史查询先建立 MySQL 快照，使后续确认读到旧的业务记录。
        if db.get_bind().dialect.name == "mysql" and not db.in_transaction():
            db.connection(execution_options={"isolation_level": "READ COMMITTED"})
        profile = records.lock_employee(db, key[0])
        pk = key[0], records.identity(key)["sid"]
        if request_id and (receipt := records.replay(db, key, request_id)):
            _, role = employee(db, key[0])
            if receipt["intent"] not in ("preference", "cancel") and not allowed(receipt["intent"], role):
                raise Denied
            if receipt["question"] != message:
                raise ValueError("请求编号已被其他消息使用")
            return {"code": 0, "data": dict(receipt["response"], reply=receipt["reply"])}
        previous, items, counts = records.load(db, key)
        history = History(items, counts)
        history.pending = task_state.restore(db, pk)
        history.profile = profile
        digest = db.get(Digest, pk)
        history.digest = digest.payload if digest else {}
    else:
        previous, history = local_history(key, now)
        history.profile = None
    history.next_task = (None, None)
    counts = dict(calls=0, reported=0, prompt_tokens=0, completion_tokens=0, total_tokens=0)
    calls = trace.get()
    if calls is not None:
        calls.turn = previous + 1
    output = {}

    def run_turn():
        token = usage.set(counts)
        try:
            if persistent:
                # 内层服务提交只刷新到外层连接，最后统一提交业务、任务和历史。
                with Session(bind=db.connection(), join_transaction_mode="rollback_only") as business:
                    output.update(execute(business, history))
            else:
                output.update(execute(db, history))
        finally:
            usage.reset(token)
        data = output["data"]
        if any(secret.search(value) for value in [data["reply"], *data["sources"]]):
            data.update(reply="回复可能包含凭据，已拦截。", status="failed", sources=[], need_confirmation=False)
            output["code"] = 1
        return {"intent": data["intent"], "status": data["status"]}

    stats = graph.invoke({"previous": previous}, {"configurable": {"run_turn": run_turn}})
    data = output["data"]
    success = data["status"] != "failed"
    history.pending = history.next_task if success else (None, None)
    if success:
        if len(history) == 5:
            history.archive()
        history.append((message, data["intent"], data["reply"][:1000]))
    data.update(turn=stats["number"], memory_turns=len(history), elapsed_ms=stats["elapsed_ms"],
                usage=counts, summarized_turns=sum(history.summary.values()), memory_saved=persistent and success)
    if not persistent:
        if not success:
            db.rollback()
        if success:
            with _guard:
                _sessions[key] = now + task_state.TTL, stats["number"], history
                _sessions.move_to_end(key)
                if len(_sessions) > 2048:
                    _sessions.popitem(last=False)
        return output
    if not success:
        db.rollback()
        records.lock_employee(db, key[0])
        if records.load(db, key)[0] != previous:
            return output
    task_state.store(db, pk, history.pending)
    if success:
        token = usage.set(counts)
        try:
            summary.update(db, key, pk, stats["number"], counts, digest)
        finally:
            usage.reset(token)
        payload = dict(question=message, intent=data["intent"], reply=data["reply"], status=data["status"],
                       summary=history.summary, topics=history.summary.topics, usage=counts)
        if request_id:
            if calls:
                data.update(call_details=list(calls), trace_id=calls.id)
            payload.update(request_id=request_id, response={k: v for k, v in data.items() if k != "reply"})
        records.save(db, key, stats["number"], payload)
    db.commit()
    return output
