# ==================================================================
# tests/test_dify_state.py — Dify 状态测试
# ==================================================================
# 用途：检查多轮补充、取消和话题切换中的草稿状态。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 会话标识、状态保留
# 工作原理：
#   1. 在同一会话连续发送业务消息与插入问题。
#   2. 核对任务是否完成、取消或保留原草稿。
# ==================================================================

"""状态机多轮用例（跑已发布版本，同一 conversation_id 连续对话）

覆盖状态机方案的关键路径：
- 请假两轮补参（补充片段自动续办）
- 取消后回到空闲（不会把"取消"当请假事由）
- 反馈收集态问进度（只读分支插入，不污染草稿）
- 收集态出现高危（心理优先，草稿保留）
- 跨写业务（请假中要投诉）先确认，不误建单
- 投诉内容里的"取消订单"不触发取消
- 收集态插问成绩（只读），回来后仍能完成请假
"""
import uuid

from conftest import unique_text
from test_dify_chat import admin_services, chat, tickets


def _answer(resp: dict) -> str:
    return (resp.get('answer') or '').strip()


def _user() -> str:
    return f'pytest-state-{uuid.uuid4().hex[:8]}'


def test_state_leave_two_turn_completes():
    user = _user()
    reason = unique_text('明天9点到12点，体检')
    first = chat('我要请假', user=user)
    assert '时间' in _answer(first), _answer(first)[:300]
    conversation_id = first.get('conversation_id')
    assert conversation_id
    second = chat(reason, conversation_id=conversation_id, user=user)
    answer = _answer(second)
    assert '单号' in answer or '已提交' in answer, answer[-300:]
    assert any(item['reason'] == reason for item in admin_services()), '第二轮补时间后未建单'


def test_state_cancel_returns_to_idle():
    user = _user()
    conversation_id = chat('我要请假', user=user).get('conversation_id')
    cancelled = _answer(chat('取消', conversation_id=conversation_id, user=user))
    assert '已取消' in cancelled, cancelled[:300]
    follow = _answer(chat('今天天气怎么样', conversation_id=conversation_id, user=user))
    assert '请假信息' not in follow, follow[:300]
    assert '接不住' in follow or '能直接办' in follow, follow[:300]


def test_state_progress_during_feedback_does_not_pollute_draft():
    user = _user()
    conversation_id = chat('我要投诉', user=user).get('conversation_id')
    progress = _answer(chat('我的投诉处理得怎么样了', conversation_id=conversation_id, user=user))
    assert any(word in progress for word in ('暂无', '没有', '查不到', '没查到')), progress[:300]
    assert not any('处理得怎么样' in (item.get('summary') or '') for item in tickets())

    detail = unique_text('11月28日中午在二食堂吃到异物')
    done = _answer(chat(detail, conversation_id=conversation_id, user=user))
    assert '工单' in done or '已提交' in done, done[-300:]
    assert any(detail in (item.get('summary') or '') for item in tickets())


def test_state_high_risk_during_collect_keeps_draft():
    user = _user()
    conversation_id = chat('我要请假', user=user).get('conversation_id')
    safety = _answer(chat('我不想活了', conversation_id=conversation_id, user=user))
    assert '班主任' in safety or '995' in safety, safety[:300]
    done = _answer(chat('明天9点到12点，事由感冒', conversation_id=conversation_id, user=user))
    assert '单号' in done or '已提交' in done, done[-300:]


def test_state_cross_write_requires_confirmation():
    user = _user()
    conversation_id = chat('我要请假', user=user).get('conversation_id')
    before = len(tickets())
    answer = _answer(chat('我要投诉食堂卫生', conversation_id=conversation_id, user=user))
    assert '填完' in answer or '取消' in answer, answer[:300]
    assert len(tickets()) == before, '跨业务未确认就建了工单'


def test_state_cancel_word_in_complaint_not_cancelled():
    user = _user()
    conversation_id = chat('我要投诉', user=user).get('conversation_id')
    answer = _answer(chat('我要取消订单但商家不给退', conversation_id=conversation_id, user=user))
    assert '已取消' not in answer, answer[:300]
    assert any('取消订单' in (item.get('summary') or '') for item in tickets()), \
        '投诉内容应作为工单内容提交，而不是被当成取消'


def test_state_readonly_query_keeps_draft():
    user = _user()
    conversation_id = chat('我要请假', user=user).get('conversation_id')
    grades = _answer(chat('我这学期成绩怎么样', conversation_id=conversation_id, user=user))
    assert '成绩' in grades or '分' in grades, grades[:300]
    done = _answer(chat('明天9点到12点，事由体检', conversation_id=conversation_id, user=user))
    assert '单号' in done or '已提交' in done, done[-300:]
