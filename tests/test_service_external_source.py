# ==================================================================
# tests/test_service_external_source.py — 外部数据源测试
# ==================================================================
# 用途：验证学生服务的数据源选择及异常回退。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 依赖替换、降级
# 工作原理：
#   1. 替换外部客户端及本地查询依赖。
#   2. 模拟成功、未找到和服务异常，核对来源与缺件信息。
# ==================================================================

"""服务层外部系统接入测试：不连数据库、不联网。

用 Fake 客户端 + monkeypatch 验证：
- 配置外部客户端时走 external；
- 上游 404 返回空而不是回退本地；
- 上游故障回退本地缓存并带 warning；
- CRM 缺件字段透传。
"""
from datetime import datetime
from types import SimpleNamespace

import pytest

from services.integration.base import ExternalNotFoundError, ExternalServiceError
from services.integration.fake import FakeAcademicClient, FakeCrmClient
from services import student_agent_service as serv

STUDENT = SimpleNamespace(id=5, real_name='张伟', username='zhangwei')
FUTURE = datetime(2027, 1, 8, 9, 0)


@pytest.fixture
def student(monkeypatch):
    monkeypatch.setattr(serv, '_get_student', lambda db, sid: STUDENT)
    return STUDENT


def test_academic_uses_external_client(student, monkeypatch):
    client = FakeAcademicClient(
        nodes=[{'node_id': 'n1', 'node_type': 'exam', 'title': '期末考试',
                'course_name': '宏观经济学', 'node_time': FUTURE}],
        scores=[{'course_name': '英语', 'score': 88.0, 'semester': '2025-2026-1'}],
    )
    monkeypatch.setattr(serv, 'build_academic_client', lambda: client)

    data = serv.get_academic(None, 'zhangwei')['data']
    assert data['source'] == 'external'
    assert data['scores'][0]['score'] == 88.0
    assert data['upcoming_nodes'][0]['node_time'] == '2027-01-08 09:00'
    assert 'warning' not in data


def test_academic_not_found_returns_empty(student, monkeypatch):
    class NotFoundClient:
        def list_scores(self, student_no, semester=None):
            raise ExternalNotFoundError('教务系统', '学号不存在', 404)

        def list_nodes(self, student_no, date_from=None, date_to=None):
            return []

    monkeypatch.setattr(serv, 'build_academic_client', lambda: NotFoundClient())
    data = serv.get_academic(None, 'nobody')['data']
    assert data['source'] == 'external'
    assert data['scores'] == []
    assert data['upcoming_nodes'] == []


def test_academic_fallback_to_local_on_error(student, monkeypatch):
    class BrokenClient:
        def list_scores(self, student_no, semester=None):
            raise ExternalServiceError('教务系统', '上游返回 500', 500)

        def list_nodes(self, student_no, date_from=None, date_to=None):
            return []

    monkeypatch.setattr(serv, 'build_academic_client', lambda: BrokenClient())
    monkeypatch.setattr(serv.dao, 'list_scores', lambda db, sid: [
        SimpleNamespace(course_name='英语', score=80, semester='2025-2026-1'),
    ])
    monkeypatch.setattr(serv.dao, 'list_academic_nodes', lambda db, sid: [
        SimpleNamespace(node_type='exam', title='期末考试', course_name='英语', node_time=FUTURE),
    ])

    data = serv.get_academic(None, 'zhangwei')['data']
    assert data['source'] == 'local_cache'
    assert 'warning' in data
    assert data['scores'][0]['score'] == 80.0


def test_progress_uses_external_crm_and_missing_materials(student, monkeypatch):
    client = FakeCrmClient(applications=[{
        'application_id': 'APP-1', 'stage': '文书', 'status': '进行中',
        'progress_note': 'PS 二审中', 'updated_at': FUTURE,
        'missing_materials': [{'name': '推荐信', 'owner': 'student'}],
    }])
    monkeypatch.setattr(serv, 'build_crm_client', lambda: client)
    monkeypatch.setattr(serv.dao, 'list_admin_services', lambda db, sid: [])
    monkeypatch.setattr(serv.dao, 'list_feedback_tickets', lambda db, sid: [])

    data = serv.get_progress(None, 'zhangwei')['data']
    assert data['source'] == 'external'
    assert data['applications'][0]['missing_materials'] == [{'name': '推荐信', 'owner': 'student'}]


def test_progress_fallback_to_local_crm(student, monkeypatch):
    class BrokenCrm:
        def list_applications(self, student_no):
            raise ExternalServiceError('CRM', 'timeout')

    monkeypatch.setattr(serv, 'build_crm_client', lambda: BrokenCrm())
    monkeypatch.setattr(serv.dao, 'list_admin_services', lambda db, sid: [])
    monkeypatch.setattr(serv.dao, 'list_feedback_tickets', lambda db, sid: [])
    monkeypatch.setattr(serv.dao, 'list_applications', lambda db, sid: [
        SimpleNamespace(stage='签证', status='进行中', progress_note='材料审核', update_time=FUTURE),
    ])

    data = serv.get_progress(None, 'zhangwei')['data']
    assert data['source'] == 'local_cache'
    assert 'warning' in data
    assert data['applications'][0]['stage'] == '签证'
