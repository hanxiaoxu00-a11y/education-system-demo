# ==================================================================
# tests/test_basic_reports.py — 基础汇总测试
# ==================================================================
# 用途：验证日报统计、投诉口径和历史报告查询。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 统计口径、幂等
# 工作原理：
#   1. 请求不同周期的汇总、重复生成及强制更新。
#   2. 比较指标、缓存行为及列表与详情的一致性。
# ==================================================================

"""员工日/周汇总与投诉周报基础统计接口测试。

运行前提：后端已启动，演示数据已初始化；测试只新增/覆盖 report_analysis 报告。
"""
import os
from datetime import date, timedelta

import pytest
import requests

BASE_URL = os.environ.get('REPORT_API_BASE', 'http://127.0.0.1:8000/report')
TIMEOUT = 30
TODAY = date.today()
CURRENT_MONDAY = TODAY - timedelta(days=TODAY.weekday())
PERIODS = {
    '日报汇总_日': (TODAY - timedelta(days=1), TODAY),
    '日报汇总_周': (CURRENT_MONDAY - timedelta(days=7), CURRENT_MONDAY),
    '投诉周报': (CURRENT_MONDAY - timedelta(days=7), CURRENT_MONDAY),
}


def generate(report_type, regenerate=False):
    start, end = PERIODS[report_type]
    return requests.post(
        f'{BASE_URL}/{report_type}',
        json={'period_start': str(start), 'period_end': str(end), 'regenerate': regenerate},
        timeout=TIMEOUT,
    )


@pytest.mark.parametrize('report_type', ['日报汇总_日', '日报汇总_周'])
def test_employee_summary_metrics_and_period(report_type):
    resp = generate(report_type, regenerate=True)
    assert resp.status_code == 200, resp.text
    data = resp.json()['data']
    assert data['report_type'] == report_type
    assert data['ai_summary'] == '', '基础统计版不应伪装 AI 洞察'
    assert data['cached'] is False

    metrics = data['metrics']
    summary = metrics['汇总']
    departments = metrics['部门统计']
    details = metrics['日报明细']
    missing = metrics['未提交名单']
    assert summary['应提交人数'] == sum(d['应提交人数'] for d in departments)
    assert summary['提交人数'] == sum(d['提交人数'] for d in departments)
    assert summary['日报条数'] == sum(d['日报条数'] for d in departments) == len(details)
    assert summary['提交人数'] + len(missing) == summary['应提交人数']
    assert 0 <= summary['提交人数'] <= summary['应提交人数']
    if summary['覆盖率'] is not None:
        assert 0 <= float(summary['覆盖率'].rstrip('%')) <= 100

    start = date.fromisoformat(data['period_start'])
    end = date.fromisoformat(data['period_end'])
    assert all(start <= date.fromisoformat(item['日期']) < end for item in details)


def test_employee_report_idempotency_and_regenerate():
    first = generate('日报汇总_日', regenerate=True).json()['data']
    cached = generate('日报汇总_日').json()['data']
    assert cached['id'] == first['id']
    assert cached['cached'] is True
    regenerated = generate('日报汇总_日', regenerate=True).json()['data']
    assert regenerated['id'] == first['id']
    assert regenerated['cached'] is False


def test_feedback_metrics_use_consistent_new_ticket_cohort():
    resp = generate('投诉周报', regenerate=True)
    assert resp.status_code == 200, resp.text
    data = resp.json()['data']
    overview = data['metrics']['概览']
    assert overview['新增投诉'] == overview['待处理'] + overview['处理中'] + overview['已解决']
    assert 0 <= overview['已解决'] <= overview['新增投诉']
    expected_rate = (f"{overview['已解决'] / overview['新增投诉'] * 100:.1f}%"
                     if overview['新增投诉'] else None)
    assert overview['新增工单解决率'] == expected_rate
    assert overview['期间解决工单数'] >= 0
    assert overview['全库待处理'] >= overview['待处理']

    tickets = data['metrics']['新增投诉清单']
    assert len(tickets) == min(overview['新增投诉'], 100)
    start = date.fromisoformat(data['period_start'])
    end = date.fromisoformat(data['period_end'])
    for item in tickets:
        created = date.fromisoformat(item['提交时间'][:10])
        assert start <= created < end
        assert '学生ID' in item


@pytest.mark.parametrize('report_type', list(PERIODS))
def test_history_list_and_detail(report_type):
    generated = generate(report_type).json()['data']
    resp = requests.post(f'{BASE_URL}/查询', json={'report_type': report_type, 'limit': 10}, timeout=TIMEOUT)
    assert resp.status_code == 200, resp.text
    items = resp.json()['data']['list']
    assert any(item['id'] == generated['id'] for item in items)

    detail = requests.post(f'{BASE_URL}/查询', json={'report_id': generated['id']}, timeout=TIMEOUT)
    assert detail.status_code == 200, detail.text
    assert detail.json()['data']['detail']['report_type'] == report_type
    assert detail.json()['data']['detail']['metrics'] == generated['metrics']


@pytest.mark.parametrize('report_type', list(PERIODS))
def test_invalid_period_rejected(report_type):
    start, _ = PERIODS[report_type]
    resp = requests.post(
        f'{BASE_URL}/{report_type}',
        json={'period_start': str(start), 'period_end': str(start)},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 400
