"""只记录请求指标，避免输出对话正文。"""
from time import monotonic
from typing import TypedDict
import logging
from langchain.agents.middleware import AgentMiddleware
log = logging.getLogger("uvicorn.error")

class Turn(TypedDict, total=False):
    previous: int
    started: float
    number: int
    intent: str
    status: str
    elapsed_ms: int

class ConversationMetrics(AgentMiddleware):
    def before_agent(self, state, runtime):
        return {"number": state["previous"] + 1, "started": monotonic()}
    def after_agent(self, state, runtime):
        ms = round(1000 * (monotonic() - state["started"]))
        log.info("employee_agent turn=%d intent=%s status=%s elapsed_ms=%d",
                 state["number"], state["intent"], state["status"], ms)
        return {"elapsed_ms": ms}
