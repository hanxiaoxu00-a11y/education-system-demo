"""业务事务完成后单独提交审计。审计故障不改变业务执行结果。"""
from functools import wraps
from time import monotonic
from uuid import uuid4
import logging
from sqlalchemy.orm import Session
from core.model_usage import trace, FIELDS
from dao.employee_memory import identity
from models.model_audit import ModelAudit


class CallTrace(list):
    """同一轮所有模型调用共享编号，事务失败仍保留原尝试轮次。"""
    def __init__(self):
        super().__init__()
        self.id = uuid4().hex
        self.turn = 0


def audited(fn):
    @wraps(fn)
    def run(db, uid, body, request_id=None):
        calls = CallTrace()
        token = trace.set(calls)
        start = monotonic()
        try:
            output = fn(db, uid, body, request_id)
        finally:
            trace.reset(token)
        data = output["data"]
        if not calls:
            return output
        data.update(call_details=calls, trace_id=calls.id,
                    request_ms=round((monotonic() - start) * 1000))
        # 即使会话提交失败，已发生的调用也需要计入响应和独立审计。
        data["usage"] = dict(calls=len(calls), reported=sum(c["total_tokens"] is not None for c in calls),
                             **{k: sum(c[k] or 0 for c in calls) for k in FIELDS})
        sid = identity((uid, body.session_id))["sid"]
        try:
            with Session(db.get_bind()) as audit, audit.begin():
                audit.add_all(ModelAudit(trace_id=data["trace_id"], user_id=uid, session_key=sid,
                                         turn_no=calls.turn, turn_status=data["status"], **c)
                              for c in calls)
            data["audit_saved"] = True
        except Exception as exc:
            data["audit_saved"] = False
            logging.getLogger(__name__).error("模型审计失败 trace=%s type=%s",
                                              data["trace_id"], type(exc).__name__)
        return output
    return run
