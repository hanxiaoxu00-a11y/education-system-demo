# ==================================================================
# dao/student_dialogue.py — 学生对话存储
# ==================================================================
# 用途：读取对话历史和画像并保存新轮次。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 请求去重、历史轮次
# 工作原理：
#   1. 按学生、会话和请求标识查找历史记录。
#   2. 按需锁定工单，追加本轮对话。
# ==================================================================

from models.care import DialogueTurn, StudentFeedbackTicket, StudentPsychProfile, StudentPsychAlert
from models.sys_user import SysUser

def recent_alert(db, uid, since):
    return (db.query(StudentPsychAlert).filter_by(student_id=uid, risk_level="高")
            .filter(StudentPsychAlert.status != "已解除", StudentPsychAlert.create_time >= since)
            .order_by(StudentPsychAlert.id.desc()).with_for_update().first())

def turns(db, uid, topic, sid):
    return (db.query(DialogueTurn).filter_by(student_id=uid, topic=topic, session_id=sid)
            .order_by(DialogueTurn.turn_no).with_for_update().all())

def load(db, uid, topic, body):
    # JWT 验证可能已经建立一致性快照，使用当前读串行化同一学生的并发提交。
    db.query(SysUser).filter_by(id=uid).with_for_update().one()
    turns = db.query(DialogueTurn).filter_by(student_id=uid, topic=topic, session_id=body.session_id)
    prior = turns.filter_by(request_id=body.request_id).with_for_update().first()
    last = turns.order_by(DialogueTurn.turn_no.desc()).with_for_update().first()
    return prior, last

def current_profile(db, uid):
    return db.query(StudentPsychProfile).filter_by(student_id=uid).with_for_update().one_or_none()

def lock_ticket(db, uid, rid):
    return db.query(StudentFeedbackTicket).filter_by(student_id=uid, id=rid).with_for_update().one()

def append(db, uid, topic, body, payload, now):
    db.add(DialogueTurn(student_id=uid, topic=topic, session_id=body.session_id,
                        request_id=body.request_id, turn_no=payload['response']['turn'], payload=payload, created_at=now))
    db.flush()
