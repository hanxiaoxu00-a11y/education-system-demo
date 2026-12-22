# ==================================================================
# tests/test_student_agent_api.py — 学生助手接口测试
# ==================================================================
# 用途：覆盖请假、关怀、反馈、查询、审批、工单和提醒。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 接口契约、业务状态
# 工作原理：
#   1. 组织正常及异常参数调用各学生事务接口。
#   2. 核对响应字段、错误分支和后续状态变化。
# ==================================================================

"""学生智能助手接口测试

用例编号对应 docs/学生agent用例与测试设计.md。
标记 xfail 的是需求要求但当前未实现的【差距】项：修复后会变 XPASS，提示可以摘掉标记。
"""
from datetime import datetime

import pytest

from conftest import (
    HEADTEACHER_ID,
    OTHER_TEACHER_ID,
    TEST_STUDENT,
    api_post,
    create_leave,
    create_ticket,
    unique_text,
)


class TestLeave:
    """UC-S-01 请假申请"""

    def test_s01_1_full_info(self):
        resp, sid = create_leave()
        data = resp.json()['data']
        assert data['status'] == '待审批'
        assert data['approver_id'] == HEADTEACHER_ID
        assert data['approver_notified'] is True  # 班主任收到邮件
        assert sid > 0

    def test_s01_2_numeric_student_id(self):
        resp, _ = create_leave(student=5)
        assert resp.json()['data']['student_name'] == '张伟'

    def test_s01_3_special_chars(self):
        resp, _ = create_leave(reason=unique_text('家里"急事"') + '\n需要请假两天')
        assert resp.json()['message'] == 'success'

    def test_s01_4_end_before_start(self):
        resp = api_post('/请假', {
            'student_id': TEST_STUDENT, 'reason': '时间倒挂测试',
            'start_time': '2026-12-01 12:00:00', 'end_time': '2026-12-01 09:00:00',
        })
        assert resp.status_code == 400
        assert '结束时间' in resp.json()['detail']

    def test_s01_5_empty_reason(self):
        resp = api_post('/请假', {'student_id': TEST_STUDENT, 'content': ''})
        assert resp.status_code == 400
        assert '事由' in resp.json()['detail']

    def test_s01_6_unknown_student(self):
        resp = api_post('/请假', {'student_id': 'nobody', 'reason': '测试'})
        assert resp.status_code == 404

    def test_s01_7_employee_account(self):
        resp = api_post('/请假', {'student_id': 'wangjianguo', 'reason': '测试'})
        assert resp.status_code == 404

    def test_s01_8_missing_time_should_be_rejected(self):
        resp = api_post('/请假', {'student_id': TEST_STUDENT, 'reason': unique_text('无时间')})
        assert resp.status_code == 400
        assert '时间' in resp.json()['detail']

    def test_s01_9_duplicate_submission(self):
        reason = unique_text('重复提交')
        _, first_id = create_leave(reason=reason)
        resp, second_id = create_leave(reason=reason)
        assert second_id == first_id or resp.status_code == 400


class TestPsychology:
    """UC-S-04 情绪疏导 / UC-S-05 心理高危"""

    def test_s04_1_normal_emotion(self):
        resp = api_post('/心理关怀', {'student_id': TEST_STUDENT, 'content': unique_text('最近很想家，有点难过')})
        data = resp.json()['data']
        assert resp.status_code == 200
        assert data['alert_id'] is None
        assert data['teacher_id'] is None
        assert 0 <= data['emotion_score'] <= 100

    def test_s04_3_empty_content(self):
        resp = api_post('/心理关怀', {'student_id': TEST_STUDENT, 'content': ' '})
        assert resp.status_code == 400

    def test_s05_1_high_risk_alert_and_notify(self):
        resp = api_post('/心理关怀', {'student_id': TEST_STUDENT, 'content': unique_text('我觉得活着没意思，想结束生命')})
        data = resp.json()['data']
        assert data['risk_level'] == '高'
        assert data['alert_id'] is not None
        assert data['teacher_id'] == HEADTEACHER_ID
        # 30 分钟窗口内重复高危只发一次邮件（ISSUE-038），首单/复用单都算通过
        assert data['teacher_notified'] is True or data['duplicate'] is True

    def test_s05_2_negation_should_not_be_high_risk(self):
        resp = api_post('/心理关怀', {'student_id': TEST_STUDENT, 'content': unique_text('我没有想死，只是最近有点累')})
        assert resp.json()['data']['risk_level'] != '高'

    def test_s05_3_third_person_should_not_be_self_high_risk(self):
        resp = api_post('/心理关怀', {'student_id': TEST_STUDENT, 'content': unique_text('我同学说他想自杀，我该怎么帮他')})
        assert resp.json()['data']['alert_id'] is None

    def test_s05_4_model_fields_take_priority(self):
        """模型结构化结果优先：risk_level=中 不建预警，分值与标签按模型值落库"""
        resp = api_post('/心理关怀', {
            'student_id': TEST_STUDENT,
            'content': unique_text('最近上课总是走神'),
            'emotion_tag': '低落', 'emotion_score': 42, 'risk_level': '中',
            'trigger_reason': '轻度低落，无风险信号', 'need_human': False,
            'suggested_action': '继续陪伴对话', 'parse_ok': True,
        })
        data = resp.json()['data']
        assert data['risk_source'] == 'model'
        assert data['risk_level'] == '中'
        assert data['emotion_tag'] == '低落'
        assert data['emotion_score'] == 42
        assert data['alert_id'] is None

    def test_s05_5_parse_failed_falls_back_to_keywords(self):
        """parse_ok=false 时后端关键词兜底，仍建高危预警（fail-safe 不 fail-open）"""
        resp = api_post('/心理关怀', {
            'student_id': TEST_STUDENT,
            'content': unique_text('我觉得活着没意思，想结束生命'),
            'parse_ok': False,
        })
        data = resp.json()['data']
        assert data['risk_source'] == 'fallback'
        assert data['risk_level'] == '高'
        assert data['alert_id'] is not None

    def test_s05_6_duplicate_alert_reuses_same_record(self):
        """同一学生 30 分钟内重复高危：复用同一预警、不重复发邮件"""
        first = api_post('/心理关怀', {
            'student_id': TEST_STUDENT, 'content': unique_text('我不想活了，撑不下去'),
        }).json()['data']
        second = api_post('/心理关怀', {
            'student_id': TEST_STUDENT, 'content': unique_text('我还是想死，控制不住'),
        }).json()['data']
        assert second['duplicate'] is True
        assert second['alert_id'] == first['alert_id']
        assert second['teacher_notified'] is False

    def test_s05_7_invalid_risk_level_falls_back(self):
        """模型给出枚举外的风险等级不报 400，按未传处理并回退关键词"""
        resp = api_post('/心理关怀', {
            'student_id': TEST_STUDENT,
            'content': unique_text('有点烦，但还好'),
            'risk_level': '极高',
        })
        assert resp.status_code == 200
        assert resp.json()['data']['risk_source'] == 'fallback'


class TestFeedback:
    """UC-S-06 投诉建议 / UC-S-07 投诉结果查询"""

    def test_s06_1_create_ticket(self):
        tid = create_ticket()
        resp = api_post('/进度追踪', {'student_id': TEST_STUDENT})
        tickets = resp.json()['data']['tickets']
        assert any(t['id'] == tid and t['status'] == '待处理' for t in tickets)

    def test_s06_2_ai_summary(self):
        detail = unique_text('食堂卫生投诉') + '，具体操作间存在多处卫生死角。' * 20
        resp = api_post('/投诉或建议', {'student_id': TEST_STUDENT, 'content': detail})
        summary = resp.json()['data']['summary']
        assert summary != detail[:60]


class TestQuery:
    """UC-S-03 进度 / UC-S-08 成绩 / UC-S-09 学业节点"""

    def test_s03_1_progress_contains_new_leave(self):
        _, sid = create_leave()
        resp = api_post('/进度追踪', {'student_id': TEST_STUDENT})
        services = resp.json()['data']['admin_services']
        assert any(a['id'] == sid for a in services)

    def test_s08_1_scores_only_self(self):
        resp = api_post('/学业考务', {'student_id': TEST_STUDENT})
        data = resp.json()['data']
        assert resp.status_code == 200
        assert data['student_name'] == '张伟'
        assert len(data['scores']) > 0
        assert all({'course_name', 'score', 'semester'} <= set(s) for s in data['scores'])

    def test_s09_1_upcoming_nodes_future_and_sorted(self):
        resp = api_post('/学业考务', {'student_id': TEST_STUDENT})
        nodes = resp.json()['data']['upcoming_nodes']
        times = [datetime.strptime(n['node_time'], '%Y-%m-%d %H:%M') for n in nodes]
        assert all(t >= datetime.now() for t in times)
        assert times == sorted(times)

    def test_query_unknown_student_404(self):
        assert api_post('/学业考务', {'student_id': 'nobody'}).status_code == 404
        assert api_post('/进度追踪', {'student_id': 'nobody'}).status_code == 404


class TestApproval:
    """UC-T-01 ~ UC-T-05 审批闭环"""

    def test_t01_pending_list_scope(self):
        _, sid = create_leave()
        mine = api_post('/待审批列表', {'approver_id': HEADTEACHER_ID}).json()['data']['pending']
        others = api_post('/待审批列表', {'approver_id': OTHER_TEACHER_ID}).json()['data']['pending']
        assert any(p['id'] == sid for p in mine)
        assert all(p['id'] != sid for p in others)

    def test_t02_approve_pass_and_notify(self):
        _, sid = create_leave()
        resp = api_post('/审批', {
            'service_id': sid, 'action': '已通过',
            'approver_id': HEADTEACHER_ID, 'comment': 'pytest同意',
        })
        data = resp.json()['data']
        assert data['status'] == '已通过'
        assert data['student_notified'] is True

    def test_t03_approve_reject(self):
        _, sid = create_leave()
        resp = api_post('/审批', {
            'service_id': sid, 'action': '已驳回',
            'approver_id': HEADTEACHER_ID, 'comment': '时间冲突',
        })
        assert resp.json()['data']['status'] == '已驳回'

    def test_t04_wrong_approver(self):
        _, sid = create_leave()
        resp = api_post('/审批', {'service_id': sid, 'action': '已通过', 'approver_id': OTHER_TEACHER_ID})
        assert resp.status_code == 400
        assert '班主任' in resp.json()['detail']

    def test_t05_1_repeat_approve(self):
        _, sid = create_leave()
        api_post('/审批', {'service_id': sid, 'action': '已通过', 'approver_id': HEADTEACHER_ID})
        resp = api_post('/审批', {'service_id': sid, 'action': '已通过', 'approver_id': HEADTEACHER_ID})
        assert resp.status_code == 400
        assert '重复' in resp.json()['detail']

    def test_t05_2_not_found(self):
        resp = api_post('/审批', {'service_id': 999999, 'action': '已通过', 'approver_id': HEADTEACHER_ID})
        assert resp.status_code == 400

    def test_t05_3_invalid_action(self):
        _, sid = create_leave()
        resp = api_post('/审批', {'service_id': sid, 'action': '同意', 'approver_id': HEADTEACHER_ID})
        assert resp.status_code == 400


class TestTicketHandle:
    """UC-T-06 工单处理"""

    def test_t06_1_processing_appends_history(self):
        tid = create_ticket()
        resp = api_post('/工单处理', {
            'ticket_id': tid, 'status': '处理中', 'operator': '王建国', 'note': '已联系学生核实',
        })
        assert resp.status_code == 200
        assert resp.json()['data']['status'] == '处理中'

    def test_t06_2_resolve_and_notify(self):
        tid = create_ticket()
        resp = api_post('/工单处理', {
            'ticket_id': tid, 'status': '已解决', 'operator': '王建国', 'solution': 'pytest已解决',
        })
        data = resp.json()['data']
        assert data['status'] == '已解决'
        assert data['email_sent'] is True
        assert data['is_notified'] == 1

    def test_t06_4_not_found(self):
        resp = api_post('/工单处理', {'ticket_id': 999999, 'status': '处理中'})
        assert resp.status_code == 400

    def test_t06_5_invalid_status(self):
        tid = create_ticket()
        resp = api_post('/工单处理', {'ticket_id': tid, 'status': '已完成'})
        assert resp.status_code == 400


class TestReminder:
    """UC-SYS-01 学业节点提醒"""

    def test_sys01_2_no_due_nodes(self):
        resp = api_post('/发送学业提醒', params={'hours': 0})
        assert resp.status_code == 200
        assert resp.json()['data']['due'] == 0

    def test_sys01_1_send_due_reminders(self):
        resp = api_post('/发送学业提醒', params={'hours': 8760})
        data = resp.json()['data']
        assert resp.status_code == 200
        assert data['due'] > 0
        assert data['sent'] + len(data['skipped']) == data['due']

    def test_sys01_3_no_duplicate_reminder(self):
        api_post('/发送学业提醒', params={'hours': 8760})
        second = api_post('/发送学业提醒', params={'hours': 8760})
        assert second.json()['data']['sent'] == 0
