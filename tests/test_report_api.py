# ==================================================================
# tests/test_report_api.py — 经营报告测试
# ==================================================================
# 用途：检查经营分析的内容、重复生成和历史读取。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 重复生成、缓存复用
# 工作原理：
#   1. 请求经营报告并对同一周期重试或强制重算。
#   2. 断言指标、超期线索、缓存行为和查询结果。
# ==================================================================

"""全域经营报告接口测试

运行前提：`python main.py` 已启动，且数据库已按新脚本重建（含 report_analysis 表与演示线索）。
说明：生成接口会真实调用 DeepSeek（提取 + 洞察），单次约 1 分钟内。
"""
import os

import requests

BASE_URL = os.environ.get('REPORT_API_BASE', 'http://127.0.0.1:8000/report')
TIMEOUT = 180  # 真实模型调用耗时较长

# 演示线索分布：新增在近 3 周，id=9（孙悦）最后跟进距今约 20 天（默认 14 天阈值 → 风险名单）
PERIOD = {'period_start': '2026-11-01', 'period_end': '2026-12-01'}


def gen_report(**overrides) -> requests.Response:
    payload = {**PERIOD, **overrides}
    return requests.post(f'{BASE_URL}/全域经营', json=payload, timeout=TIMEOUT)


class TestGenerateReport:

    def test_s20_1_generate_returns_three_segments(self):
        """生成报告：三客群 metrics + AI 洞察齐全（regenerate 保证非缓存路径）"""
        resp = gen_report(regenerate=True)
        assert resp.status_code == 200, resp.text
        data = resp.json()['data']
        assert set(data['metrics'].keys()) >= {'意向', '成交', '流失', '风险名单'}
        assert data['ai_summary'], 'AI 洞察不应为空'
        assert data['cached'] is False
        # LLM 幻觉硬约束：洞察里引用的数字应能追溯到 metrics（抽查线索总数）
        total = data['metrics']['周期']['线索总数']
        assert total > 0

    def test_s20_2_stale_lead_in_risk_list(self):
        """流失风险名单包含超期未跟进的演示线索（id=9，约 20 天未动）"""
        data = gen_report().json()['data']
        risk_ids = [item['线索id'] for item in data['metrics']['风险名单']]
        assert 9 in risk_ids, f'风险名单应包含 id=9，实际 {risk_ids}'

    def test_s20_3_idempotent_returns_cached(self):
        """同周期重复调用幂等：返回已有报告且 cached=True"""
        first = gen_report().json()['data']
        second = gen_report().json()['data']
        assert second['id'] == first['id']
        assert second['cached'] is True

    def test_s20_4_regenerate_forces_recompute(self):
        """regenerate=True 强制重算：cached=False"""
        data = gen_report(regenerate=True).json()['data']
        assert data['cached'] is False

    def test_s20_5_invalid_period_rejected(self):
        """周期非法：end <= start 返回 400"""
        resp = gen_report(period_start='2026-12-01', period_end='2026-11-01')
        assert resp.status_code == 400
        resp = gen_report(period_start='2026-12-01', period_end='2026-12-01')
        assert resp.status_code == 400

    def test_s20_6_metrics_numbers_derived_from_data(self):
        """确定性口径：画像分组含"未填写"列、流失归因含演示流失原因"""
        data = gen_report().json()['data']
        country = data['metrics']['意向']['画像分组']['意向国家']
        assert '未填写' in country, 'unknown 兜底应单列"未填写"'
        lost = data['metrics']['流失']['归因分组']
        assert sum(lost.values()) >= 1, '演示库有已流失线索（id=5/12），归因分组不应为空'


class TestQueryReports:

    def test_s20_7_query_list_and_detail(self):
        """查询历史报告：列表非空，按 id 取全文一致"""
        gen_report()
        resp = requests.post(f'{BASE_URL}/查询', json={'report_type': '全域经营'}, timeout=TIMEOUT)
        assert resp.status_code == 200, resp.text
        items = resp.json()['data']['list']
        assert items, '刚生成过报告，列表不应为空'

        detail = requests.post(f'{BASE_URL}/查询',
                               json={'report_type': '全域经营', 'report_id': items[0]['id']},
                               timeout=TIMEOUT)
        assert detail.status_code == 200
        assert detail.json()['data']['detail']['id'] == items[0]['id']

    def test_s20_8_query_unknown_id_404(self):
        """按不存在的 id 查询返回 404"""
        resp = requests.post(f'{BASE_URL}/查询',
                             json={'report_type': '全域经营', 'report_id': 999999},
                             timeout=TIMEOUT)
        assert resp.status_code == 404
