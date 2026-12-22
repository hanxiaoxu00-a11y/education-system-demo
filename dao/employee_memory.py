# ==================================================================
# dao/employee_memory.py — 企业会话记忆
# ==================================================================
# 用途：隔离不同员工和会话的近期消息及摘要。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 会话隔离、滑动窗口、摘要
# 工作原理：
#   1. 按身份与会话读取最近五条成功记录和摘要。
#   2. 保存本轮结果及更新后的记忆。
# ==================================================================

"""企业对话按员工和会话隔离，仅读取最近五条成功记录及最新摘要。"""
import json
from hashlib import sha256
from sqlalchemy import text

def identity(key):
    return dict(uid=key[0], sid=sha256(key[1].encode()).hexdigest())

class Summary(dict):
    """保持旧版频次字典接口，语义摘要单独存放。"""
    def __init__(self, counts, topics=()):
        super().__init__(counts)
        self.topics = list(topics)[-8:]


def load(db, key):
    sql = """SELECT turn_no, payload FROM employee_agent_turn
             WHERE user_id=:uid AND session_key=:sid ORDER BY turn_no DESC LIMIT 5"""
    rows = db.execute(text(sql), identity(key)).all()
    if not rows:
        return 0, [], {}
    items = [json.loads(row.payload) for row in reversed(rows)]
    return rows[0].turn_no, [(x["question"], x["intent"], x["reply"][:1000]) for x in items], Summary(items[-1]["summary"], items[-1].get("topics", []))

def save(db, key, number, payload):
    db.execute(text("""INSERT INTO employee_agent_turn(user_id, session_key, turn_no, payload)
                       VALUES (:uid, :sid, :number, :payload)"""),
               dict(identity(key), number=number, payload=json.dumps(payload, ensure_ascii=False)))


def lock_employee(db, uid):
    """先取得员工行锁，再读取会话，跨进程串行处理同一员工的请求。"""
    from models.employee_memory import Preference
    sql = "INSERT INTO employee_agent_preference(user_id,payload) VALUES (:uid,'{}')"
    if db.get_bind().dialect.name == "mysql":
        sql += " ON DUPLICATE KEY UPDATE user_id=user_id"
    else:
        sql += " ON CONFLICT(user_id) DO NOTHING"
    db.execute(text(sql), {"uid": uid})
    return db.get(Preference, uid, populate_existing=True)


def page(db, key, after=0, limit=20):
    """按轮次向前翻页，只允许在当前会话内读取。"""
    sql = """SELECT turn_no,payload FROM employee_agent_turn
             WHERE user_id=:uid AND session_key=:sid AND turn_no>:after
             ORDER BY turn_no LIMIT :size"""
    rows = db.execute(text(sql), dict(identity(key), after=after, size=min(max(limit, 1), 50)))
    return [(n, json.loads(raw)) for n, raw in rows]


def replay(db, key, request_id):
    field = "json_extract(payload,'$.request_id')"
    if db.get_bind().dialect.name == "mysql":
        field = f"json_unquote({field})"
    sql = f"""SELECT payload FROM employee_agent_turn
              WHERE user_id=:uid AND session_key=:sid AND {field}=:rid LIMIT 1"""
    raw = db.scalar(text(sql), dict(identity(key), rid=request_id))
    return json.loads(raw) if raw else None
