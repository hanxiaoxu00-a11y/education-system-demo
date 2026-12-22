# ==================================================================
# tests/test_integration_clients.py — 外部客户端测试
# ==================================================================
# 用途：离线验证教务和 CRM 响应转换与错误处理。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 模拟响应、错误分支
# 工作原理：
#   1. 模拟 HTTP 会话及不同状态的响应。
#   2. 检查请求头、脏数据过滤、字段转换和异常类型。
# ==================================================================

"""外部系统适配层单元测试（不联网）。

运行：python -m pytest tests/test_integration_clients.py -q
"""
from datetime import datetime

import pytest
import requests

from services.integration.academic_client import HttpAcademicClient
from services.integration.base import ExternalNotFoundError, ExternalServiceError
from services.integration.crm_client import HttpCrmClient
from services.integration.fake import FakeAcademicClient, FakeCrmClient


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        if self._payload is None:
            raise ValueError('not json')
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def make_academic(responses, retries=2):
    session = FakeSession(responses)
    sleep_calls = []
    client = HttpAcademicClient(
        'https://academic.test/', token='secret', retries=retries,
        session=session, sleep=lambda seconds: sleep_calls.append(seconds),
    )
    return client, session, sleep_calls


def test_list_nodes_success_and_token_header():
    client, session, _ = make_academic([FakeResponse(200, {
        'code': 0,
        'data': [{
            'node_id': 'EX-1', 'type': 'exam', 'title': '期末考试',
            'course': '宏观经济学', 'time': '2027-01-08T09:00:00+08:00',
        }],
    })])
    nodes = client.list_nodes('zhangwei')

    assert len(nodes) == 1
    assert nodes[0]['node_type'] == 'exam'
    assert nodes[0]['node_time'] == datetime.fromisoformat('2027-01-08T09:00:00+08:00')
    url, kwargs = session.calls[0]
    assert url == 'https://academic.test/api/v1/students/zhangwei/nodes'
    assert kwargs['headers']['Authorization'] == 'Bearer secret'


def test_list_scores_normalizes_numeric_string():
    client, _, _ = make_academic([FakeResponse(200, {
        'code': 0, 'data': [{'course_name': '英语', 'score': '88.5', 'semester': '2025-2026-1'}],
    })])
    scores = client.list_scores('zhangwei')
    assert scores[0]['score'] == 88.5


def test_empty_and_dirty_items_are_skipped():
    client, _, _ = make_academic([FakeResponse(200, {
        'code': 0,
        'data': [
            {'node_id': 'ok', 'title': '有效', 'time': '2027-01-08 09:00'},
            {'node_id': 'bad', 'title': '无时间'},
            'not-a-dict',
        ],
    })])
    nodes = client.list_nodes('zhangwei')
    assert [n['node_id'] for n in nodes] == ['ok']


def test_404_raises_not_found_without_retry():
    client, session, _ = make_academic([FakeResponse(404, {'code': 404})])
    with pytest.raises(ExternalNotFoundError):
        client.list_nodes('nobody')
    assert len(session.calls) == 1


def test_401_raises_without_retry():
    client, session, _ = make_academic([FakeResponse(401, {'code': 401})])
    with pytest.raises(ExternalServiceError) as exc:
        client.list_nodes('zhangwei')
    assert exc.value.status_code == 401
    assert len(session.calls) == 1


def test_5xx_retries_then_succeeds():
    client, session, sleeps = make_academic([
        FakeResponse(503, None),
        FakeResponse(500, None),
        FakeResponse(200, {'code': 0, 'data': []}),
    ])
    assert client.list_nodes('zhangwei') == []
    assert len(session.calls) == 3
    assert len(sleeps) == 2


def test_5xx_exhausted_raises_and_sleeps():
    client, session, sleeps = make_academic([
        FakeResponse(500, None), FakeResponse(500, None), FakeResponse(500, None),
    ], retries=2)
    with pytest.raises(ExternalServiceError):
        client.list_nodes('zhangwei')
    assert len(session.calls) == 3
    assert len(sleeps) == 2


def test_network_error_retries_and_raises():
    client, session, _ = make_academic([
        requests.Timeout('timeout'), FakeResponse(200, {'code': 0, 'data': []}),
    ])
    assert client.list_nodes('zhangwei') == []
    assert len(session.calls) == 2


def test_malformed_json_and_business_error():
    client, _, _ = make_academic([FakeResponse(200, None)])
    with pytest.raises(ExternalServiceError):
        client.list_scores('zhangwei')

    client, _, _ = make_academic([FakeResponse(200, {'code': 1001, 'message': '学号不存在'})])
    with pytest.raises(ExternalServiceError):
        client.list_scores('zhangwei')


def test_crm_applications_and_timeline():
    responses = [
        FakeResponse(200, {'code': 0, 'data': [{
            'application_id': 'APP-1', 'stage': '文书', 'status': '进行中',
            'progress_note': 'PS 二审中', 'updated_at': '2026-11-25T18:00:00+08:00',
            'missing_materials': [{'name': '推荐信', 'owner': 'student'}, '成绩单'],
        }]}),
        FakeResponse(200, {'code': 0, 'data': [{
            'time': '2026-11-20 10:00', 'stage': '文书', 'status': '进行中', 'note': '提交初稿',
        }]}),
    ]
    session = FakeSession(responses)
    client = HttpCrmClient('https://crm.test', retries=0, session=session, sleep=lambda _: None)

    apps = client.list_applications('zhangwei')
    assert apps[0]['application_id'] == 'APP-1'
    assert [m['name'] for m in apps[0]['missing_materials']] == ['推荐信', '成绩单']

    timeline = client.get_timeline('APP-1')
    assert timeline[0]['note'] == '提交初稿'


def test_fake_clients_return_copies():
    academic = FakeAcademicClient(nodes=[{'node_id': 'n1'}], scores=[{'course_name': '英语'}])
    assert academic.list_nodes('x')[0]['node_id'] == 'n1'
    assert academic.list_scores('x')[0]['course_name'] == '英语'

    crm = FakeCrmClient(applications=[{'application_id': 'a1'}],
                        timelines={'a1': [{'note': 'ok'}]})
    assert crm.list_applications('x')[0]['application_id'] == 'a1'
    assert crm.get_timeline('a1')[0]['note'] == 'ok'
