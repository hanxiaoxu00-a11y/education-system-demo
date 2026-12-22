# ==================================================================
# schemas/employee_agent_body.py — 企业对话契约
# ==================================================================
# 用途：约束聊天输入、回复状态和模型用量字段。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 消息长度、状态枚举
# 工作原理：
#   1. 检查会话标识与消息长度，拒绝多余字段。
#   2. 以 Answer 和 Response 描述回复与确认状态。
# ==================================================================

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class Chat(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    session_id: str = Field(min_length=1, max_length=96)
    message: str = Field(min_length=1, max_length=4000)

class CallDetail(BaseModel):
    seq: int
    purpose: str
    model: str
    status: str
    elapsed_ms: int
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None


class Answer(BaseModel):
    call_details: list[CallDetail] = Field(default_factory=list)
    trace_id: str | None = None
    request_ms: int | None = None
    audit_saved: bool | None = None
    session_id: str
    intent: str
    reply: str
    status: Literal["completed", "waiting_input", "waiting_confirmation", "failed", "cancelled"]
    turn: int
    memory_turns: int
    elapsed_ms: int
    usage: dict[str, int]
    summarized_turns: int
    memory_saved: bool
    need_confirmation: bool
    sources: list[str] = []

class Response(BaseModel):
    code: int
    data: Answer
