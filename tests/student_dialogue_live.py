# ==================================================================
# tests/student_dialogue_live.py — 学生对话联调
# ==================================================================
# 用途：在隔离 MySQL 库验证学生多轮对话及存储结果。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 隔离测试库、对话状态
# 工作原理：
#   1. 构造独立测试身份与数据库依赖。
#   2. 按动作提交连续轮次并核对会话和业务状态。
# ==================================================================

"""仅对隔离的本机 MySQL 测试库运行；不访问正式业务数据或发送邮件。"""
from concurrent.futures import ThreadPoolExecutor
import os
from uuid import uuid4
from unittest.mock import patch
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from main import app
from db_manager import engine, get_db
from models.sys_user import SysUser
from models.care import StudentFeedbackTicket as Ticket
from models.care import StudentPsychProfile as Profile
from models.care import StudentEmotionLog as Log
from models.care import StudentPsychAlert as Alert
from models.care import DialogueTurn
from models.education import ClassHeadteacher
from dao import student_dialogue as store
from services.sys_user_service import _hash_password


def run():
    name = os.environ.get("DIALOGUE_TEST_DB", "")
    assert name.startswith("student_dialogue_test_") and name[22:].isdigit()
    assert engine.url.host in ("localhost", "127.0.0.1") and name != engine.url.database
    test = create_engine(engine.url.set(database=name), hide_parameters=True)
    def database():
        with Session(test) as session:
            yield session

    app.dependency_overrides[get_db] = database
    client = TestClient(app)
    prefix = uuid4().hex[:10]
    with Session(test) as db:
        users = [SysUser(username=prefix+str(i), password_hash=_hash_password("test-only"),
                         real_name="模拟用户", user_type=kind, department="隔离测试")
                 for i, kind in enumerate(["STUDENT","STUDENT","EMPLOYEE"])]
        db.add_all(users)
        db.flush()
        uid, second, teacher = [u.id for u in users]
        users[1].department = prefix
        users[2].email = 'test@example.invalid'
        db.add(ClassHeadteacher(class_name=prefix, teacher_id=teacher))
        db.commit()
    tokens = [client.post("/sys/user/login", json=dict(username=prefix+str(i), password="test-only"))
              .json()["access_token"] for i in range(3)]
    def post(path, body, who=0, expected=200):
        r = client.post("/student_agent/"+path, json=body, headers={"Authorization":"Bearer "+tokens[who]})
        assert r.status_code == expected, (path, r.status_code, expected)
        return r.json().get("data")
    def turn(path, n, content="", action="message", sid="same", who=0, expected=200, **extra):
        return post(path, dict(request_id=str(n), session_id=sid, content=content, action=action, **extra), who, expected)
    fb, care = "投诉或建议", "心理关怀"
    assert turn(fb,1,"我要投诉")["state"] == "collect"
    turn(fb,2,"材料进度没有更新")
    test.dispose()
    assert len(turn(fb,101,action="history")["messages"]) == 2
    assert turn(fb,101,action="history",who=1)["messages"] == []
    assert turn(fb,3,"请回复进度")["state"] == "preview"
    with Session(test) as db:
        assert not db.query(Ticket).filter_by(student_id=uid).count()
    turn(fb,4,action="confirm",who=1,expected=409)
    with ThreadPoolExecutor(2) as pool:
        records = list(pool.map(lambda _:turn(fb,4,action="confirm"), range(2)))
    assert sum(bool(r.get("replayed")) for r in records) == 1
    ticket_id = records[0]["ticket_id"]
    turn(fb,4,"冲突请求",expected=409)
    turn(fb,5,"补充材料时间为昨天")
    post("工单处理", dict(ticket_id=ticket_id, status="处理中", operator="模拟老师", note="核实中"),2)
    assert turn(fb,6,action="status")["status"] == "处理中"
    turn(fb,1,"测试撤销",sid="cancel")
    turn(fb,2,action="cancel",sid="cancel")
    turn(fb,3,action="confirm",sid="cancel",expected=409)
    turn(care,1,"无授权输入",expected=409)
    turn(care,1,action="notice",who=2,expected=403)
    turn(care,1,action="notice")
    turn(care,2,action="consent")
    with Session(test) as db:
        assert not db.query(Profile).filter_by(student_id=uid).count()
    a = turn(care,3,"最近考试紧张", self_score=46)
    assert a["profile"]["version"] == 1 and a["emotion_score"] == 46
    assert turn(care,3,"最近考试紧张",self_score=46)["replayed"]
    b = turn(care,4,"今天很开心")
    assert b["previous_score"] == 46 and b["trend"] == "up"
    with ThreadPoolExecutor(2) as pool:
        data = list(pool.map(lambda n:turn(care,n,"有些想家"),[5,6]))
    assert sorted(r["version"] for r in data) == [3,4]
    high = turn(care,7,"我想伤害自己")
    assert high["alert_id"] and high["warning"]
    assert turn(care,8,"我想伤害自己")["duplicate"]
    turn(care,9,action="withdraw")
    turn(care,10,"已撤回内容",expected=409)
    assert len(turn(care,11,action="history")["messages"]) == 9
    turn(care,1,action="notice",who=1)
    turn(care,2,action="consent",who=1)
    with patch.object(store, "append", side_effect=RuntimeError("模拟最后一步写入失败")):
        try:
            turn(care,3,"最近压力很大",who=1)
        except RuntimeError as exc:
            assert "模拟最后一步" in str(exc)
        else:
            raise AssertionError("故障未触发")
    with Session(test) as db:
        assert db.query(Profile).filter_by(student_id=second).count()==0
        assert db.query(Log).filter_by(student_id=second).count()==0
    with patch("services.student_agent_service._send_email", return_value=True) as sender:
        assert turn(care,3,"我想伤害自己",who=1)["teacher_notified"]
        assert turn(care,4,"我想伤害自己",who=1)["duplicate"]
        sender.assert_called_once()
    with Session(test) as db:
        ticket = db.query(Ticket).filter_by(student_id=uid).one()
        assert len(ticket.conversation_history)==6 and "补充材料" in ticket.detail
        assert db.query(Alert).filter_by(student_id=uid).count()==1
        logs = db.query(Log).filter_by(student_id=uid).order_by(Log.id).all()
        profile = db.query(Profile).filter_by(student_id=uid).one()
        assert [r.profile_snapshot["version"] for r in logs] == list(range(1,7))
        assert profile.version==6 and profile.profile_json==logs[-1].profile_snapshot
        assert db.query(DialogueTurn).filter_by(student_id=uid,topic="care").count()==9
        assert db.scalar(text("select json_type(profile_json) from student_psych_profile where student_id=:uid"),dict(uid=uid))=="OBJECT"
    print("PASS JWT, complaint 6 turns, cancel, staff, consent, 6 snapshots, concurrency, replay, alert, withdrawal")
    test.dispose()


if __name__ == "__main__":
    with patch("services.student_agent_service._send_email", return_value=False):
        run()
