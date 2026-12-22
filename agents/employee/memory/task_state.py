"""仅持久化任务参数和确认快照，不保存可执行对象。"""
from time import time
from models.employee_memory import PendingTask
from agents.employee.router import Task

TTL = 1800


def restore(db, pk):
    row = db.get(PendingTask, pk)
    if row and row.expires_at > time():
        return Task.model_validate(row.payload["task"]), row.payload["preview"]
    return None, None


def store(db, pk, pending):
    task, preview = pending
    if task:
        db.merge(PendingTask(user_id=pk[0], session_key=pk[1], expires_at=int(time()) + TTL,
                             payload=dict(task=task.model_dump(mode="json"), preview=preview)))
    elif row := db.get(PendingTask, pk):
        db.delete(row)
