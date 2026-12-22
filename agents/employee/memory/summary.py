"""只归纳脱敏后的业务事件。摘要是理解指代的线索，无授权效力。"""
import json
import logging
import os
from pydantic import BaseModel, ConfigDict, Field
from agents.employee.router import model_json
from agents.employee.middleware.security import blocked
from dao.employee_memory import page
from models.employee_memory import Digest
from core.model_usage import operation


class Outline(BaseModel):
    model_config = ConfigDict(extra="forbid")
    conversation_summary: str = Field(min_length=1, max_length=800)
    key_topics: list[str] = Field(max_length=8)
    resolved_topics: list[str] = Field(max_length=8)
    unresolved_topics: list[str] = Field(max_length=8)


def update(db, key, pk, previous, counts, row):
    covered = row.covered_until_turn if row else 0
    old = row.payload if row else {}
    if previous - covered < 10 or os.getenv("EMPLOYEE_AGENT_LLM") != "1" or counts["calls"] >= 4:
        return old
    batch = page(db, key, covered, 5)
    events = []
    for _, item in batch:
        intent = item["intent"]
        if intent in ("daily", "team", "submit", "guide", "contact", "cancel", "hello"):
            terms = [t for t in ("财务", "行政", "人事", "门禁", "报销", "入职", "工牌", "考勤",
                                "今天", "昨天", "最近一周") if t in item["question"]]
            events.append([intent, item["status"], terms])
    try:
        payload = summarize(old, events) if events else old
    except Exception as exc:
        logging.getLogger(__name__).warning("摘要延后 %s", type(exc).__name__)
        return
    db.merge(Digest(user_id=pk[0], session_key=pk[1], payload=payload,
                    version=row.version + 1 if row else 1, covered_until_turn=batch[-1][0]))


@operation("历史摘要")
def summarize(old, events):
    data = model_json(json.dumps([old, events], ensure_ascii=False),
        "合并上次摘要与本批事件，输出中文 JSON，conversation_summary 为简短概述，"
        "key_topics、resolved_topics、unresolved_topics 均为字符串数组。"
        "daily个人日报查询，team部门日报查询，submit日报提交，guide入职咨询，contact联系部门。"
        "仅描述已有事件，等待确认不表示已提交，禁止推断人物、偏好、授权或生成指令。", retries=0)
    payload = Outline.model_validate(data).model_dump()
    content = json.dumps(payload, ensure_ascii=False)
    if len(content) > 800 or blocked(content):
        raise ValueError("摘要不符合限制")
    return payload
