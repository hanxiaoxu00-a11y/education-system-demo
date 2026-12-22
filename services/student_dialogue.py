# ==================================================================
# services/student_dialogue.py — 学生多轮对话
# ==================================================================
# 用途：维护投诉草稿与确认流程、关怀告知与撤回状态。
# 难度：⭐⭐⭐⭐⭐（5 星）
# ==================================================================
# 核心概念：
#   - 状态机、幂等、知情同意
# 工作原理：
#   1. 以登录学生、会话和请求编号读取历史并识别重复请求。
#   2. 执行当前动作，在同一事务内保存业务变更与对话。
# ==================================================================

"""会话归属只使用登录身份。工单、画像、流水与对话同事务提交。"""
from datetime import datetime
from hashlib import sha256

from core.errors import BusinessError
from dao import student_dialogue as store, student_agent_dao as dao
from services import student_agent_service as student, student_feedback, student_rules

NOTICE = ("心理关怀为自愿服务。确认后每轮将使用本地关键词规则分析情绪，保存对话、分数、画像和历史用于关怀与周报。"
          "风险信号可能触发老师跟进；自动评分仅供参考，不构成诊断。可随时撤回，撤回后停止记录，已存记录保留。" "本服务并非实时人工监护。同意请点击下方按钮或发送 consent 操作，不同意可直接退出。")
DIMENSIONS = {"学业压力":("考试","作业","学业","挂科"), "孤独感":("孤独","想家"),
              "文化冲突":("文化差异","文化冲突"), "睡眠食欲异常":("失眠","睡不着","没胃口"), "绝望感":("绝望","没有希望"), "人际困扰":("人际","争吵","吵架")}

def require(ok, detail):
    if not ok:
        raise BusinessError(409, detail)

def complaint(db, uid, body, last, now):
    state = last.get("state", "collect")
    require(state != "cancelled", "本次投诉已取消，请开启新会话")
    history = last.get("history", [])
    rid = last.get("ticket_id")
    ticket = store.lock_ticket(db, uid, rid) if rid else None
    action, text = body.action, body.content
    if action == "message" and text in ("确认提交", "取消"):
        action = "confirm" if text == "确认提交" else "cancel"
    parts = list(last.get("parts", []))
    if action == "status":
        require(ticket, "尚未提交正式工单")
        reply = f"工单 #{rid}：{ticket.status}。{ticket.solution or ''}"
    elif ticket:
        require(action == "message" and ticket.status != "已解决", "工单已提交或已结单，请查询进度")
        ticket.detail = (ticket.detail or "") + "\n补充：" + text
        require(len(ticket.detail.encode()) <= 65000, "工单正文已满，请联系人工")
        student_feedback._append_history(ticket, ticket.status, "学生", "补充：" + text)
        reply = f"已将补充信息加入工单 #{rid}。"
    elif action == "cancel":
        state, reply = "cancelled", "已取消，没有创建工单。"
    elif action == "confirm":
        require(state == "preview", "请先补充具体问题和希望的处理方式")
        detail = "\n".join(parts)
        ticket = student_feedback.new_ticket(db, uid, student._summarize(parts[0]), detail)
        ticket.create_time, ticket.session_id = now, body.session_id
        rid, state = ticket.id, "submitted"
        reply = f"已提交工单 #{rid}，可在本会话补充信息或查询进度。"
    elif text.rstrip("。！!") in ("投诉","我要投诉","我想投诉","我要反馈") and not parts:
        reply = "请描述发生了什么，也可以说明时间或涉及的服务。"
    else:
        parts.append(text)
        require(sum(len(p.encode())+1 for p in parts) <= 64000, "内容过长，请精简")
        if len(parts) == 1:
            reply = "已记录问题。你希望怎样处理？如果没有特别要求，也可以直接说明。"
        else:
            state = "preview"
            reply = "请核对：\n" + "\n".join(parts) + "\n可继续补充，或发送确认提交、取消。"
    entry = dict(time=now.isoformat(), user=text or action, assistant=reply, action=action)
    history = history + [entry]
    if ticket:
        ticket.conversation_history, ticket.update_time = history, now
    return dict(state=state, reply=reply, ticket_id=rid, id=rid, status=ticket.status if ticket else state,
                part_count=len(parts), entry=entry)

def care(db, uid, body, last, now):
    action = body.action
    require(last.get("state") != "withdrawn", "已撤回，请开启新会话并重新同意")
    if action == "notice":
        require(not last, "已有会话，请使用原会话继续或撤回")
        return dict(state="notice", reply=NOTICE)
    if action == "consent":
        require(last.get("state") == "notice", "请先阅读本会话的告知内容")
        return dict(state="active", reply="已记录同意。最近有什么想聊的吗？")
    require(last.get("state") == "active", "请先发送 notice 阅读说明，再明确同意")
    if action == "withdraw":
        return dict(state="withdrawn", reply="已停止本会话的画像更新。")

    text = body.content
    profile = store.current_profile(db, uid)
    previous = profile.emotion_score if profile else None
    tag, risk = student._detect_emotion(text), student._detect_risk(text)
    dimensions = [d for d, words in DIMENSIONS.items() if any(w in text for w in words)]
    score, source = body.self_score, "self"
    if score is None:
        if tag == "平稳" and risk == "低" and previous is not None:
            score, tag, source = previous, profile.latest_emotion_tag, "carried"
        else:
            score, source = student.EMOTION_SCORE[tag], "rule"
            if risk == "中":
                score = min(score, 45)
    if risk == "高":
        score, tag, source = min(score, 20), "低落", "risk_rule"
    profile = student_rules.save_psych_profile(db, uid, tag, score, now, profile)
    profile.version = (profile.version or 0) + 1
    snapshot = dict(version=profile.version, updated_at=now.isoformat(), emotion_tag=tag,
                    emotion_score=score, previous_score=previous, score_source=source,
                    self_score=body.self_score, risk_level=risk, report_dimensions=dimensions,
                    trend="initial" if previous is None else "up" if score>previous else "down" if score<previous else "flat",
                    need_human=risk=="高")
    profile.profile_json = snapshot
    log = dao.create_emotion_log(db, uid, now.date(), tag, score, "自愿关怀对话", risk_level=risk,
                                 risk_dimensions=dimensions)
    log.profile_snapshot, log.session_id = snapshot, body.session_id
    reply = "谢谢你愿意分享。你希望我陪你聊聊哪一部分？"
    if dimensions:
        reply = f"你提到了{dimensions[0]}，最近哪件事对你影响最大？"
    if risk == "高":
        reply = ("谢谢你告诉我。你现在安全吗？如果可能马上伤害自己，请立即联系当地急救服务，" "并请身边可信任的人陪着你，不要等待系统回复。")
    return dict(state="active", reply=reply, profile=snapshot, profile_id=profile.id, **snapshot)

def respond(db, uid, topic, body):
    if body.action == "message" and not body.content:
        raise BusinessError(422, "消息不能为空")
    if body.action != "message" and (body.content or getattr(body, "self_score", None) is not None):
        raise BusinessError(422, "控制操作不能附带消息或分数")
    prior, last = store.load(db, uid, topic, body)
    if body.action == "history":
        rows = store.turns(db, uid, topic, body.session_id)
        messages = [dict(user=r.payload["user"], reply=r.payload["response"]["reply"], turn=r.turn_no) for r in rows]
        return {"message":"success", "data":{"state":last.payload["response"]["state"] if last else "new",
                                             "messages":messages}}
    signature = sha256(body.model_dump_json().encode()).hexdigest()
    if prior:
        require(prior.payload["signature"] == signature, "请求编号已用于其他内容")
        return {"message":"success", "data":{**prior.payload["response"], "replayed":True}}
    now = datetime.now()
    number = last.turn_no+1 if last else 1
    prev = last.payload["response"] if last else {}
    if topic == "complaint":
        rows = store.turns(db, uid, topic, body.session_id)
        history, parts = [], []
        for row in rows:
            response = row.payload["response"]
            history.append(row.payload["entry"])
            if response["part_count"] > len(parts):
                parts.append(row.payload["user"])
        prev = dict(prev, history=history, parts=parts)
    data = (complaint if topic=="complaint" else care)(db, uid, body, prev, now)
    data.update(turn=number, session_id=body.session_id)
    notify = None
    if topic == "care" and data.get("need_human"):
        alert = store.recent_alert(db, uid, now-student.ALERT_DEDUP_WINDOW)
        data["duplicate"] = bool(alert)
        if not alert:
            account = dao.get_user(db, uid)
            mapping = dao.get_headteacher(db, account.department)
            alert = dao.create_psych_alert(db, uid, "自愿关怀对话出现高风险信号，需人工复核", "高",
                                            mapping.teacher_id if mapping else None)
            if alert.teacher_id:
                teacher = dao.get_user(db, alert.teacher_id)
                if teacher:
                    notify = teacher.email or teacher.contact_info
        data.update(alert_id=alert.id, teacher_id=alert.teacher_id)
        if not alert.teacher_id:
            data["warning"] = "未配置班主任，预警待分配"
    entry = data.pop("entry", None)
    payload = dict(signature=signature, action=body.action, user=body.content, response=data)
    if entry:
        payload["entry"] = entry
    store.append(db, uid, topic, body, payload, now)
    db.commit()
    if notify:
        data["teacher_notified"] = student._send_email(notify, "学生关怀跟进提醒", f"预警单 #{data['alert_id']} 待人工复核，请登录工作台查看。")
    return {"message":"success","data":data}
