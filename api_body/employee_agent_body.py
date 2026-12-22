from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Chat(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    session_id: str = Field(min_length=1, max_length=96)
    message: str = Field(min_length=1, max_length=4000)


class Answer(BaseModel):
    session_id: str
    intent: str
    reply: str
    status: Literal["completed", "waiting_input", "waiting_confirmation", "failed", "cancelled"]
    need_confirmation: bool
    sources: list[str] = []


class Response(BaseModel):
    code: int
    data: Answer
