# ==================================================================
# tests/test_psych_weekly_report.py — 心理周报测试
# ==================================================================
# 用途：验证周报结构、统计指标、风险名单与历史查询。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 风险统计、历史报告
# 工作原理：
#   1. 按周期生成心理周报并检查辅助计算函数。
#   2. 核对分段、趋势和风险数据，查询已生成报告。
# ==================================================================

"""学生心理健康周报接口测试

运行前提：`python main.py` 已启动，且数据库已按最新脚本重建（含覆盖 6 维度的心理演示数据）。
说明：生成接口会真实调用 DeepSeek（维度提取 + 洞察），单次约 1 分钟内。
设计依据：《学生心理健康周报需求分析及概要设计.md》v1.1。
"""
import os
from datetime import date, timedelta
from types import SimpleNamespace

import requests

from services import psych_report_service as prs

BASE_URL = os.environ.get('REPORT_API_BASE', 'http://127.0.0.1:8000/report')
TIMEOUT = 180  # 真实模型调用耗时较长

# 演示数据用 CURDATE()-N DAY，取最近 15 天窗口确保覆盖全部流水
today = date.today()
PERIOD = {'period_start': str(today - timedelta(days=15)),
          'period_end': str(today + timedelta(days=1))}


def _log(student_id, score, risk_level=None, dims=None, remark=None, log_date=None):
    """构造 emotion_log 行（鸭子类型，供纯函数单测用）"""
    return SimpleNamespace(student_id=student_id, emotion_score=score, risk_level=risk_level,
                           risk_dimensions=dims, remark=remark, log_date=log_date or today,
                           emotion_tag='焦虑', source='对话')


def gen_report(**overrides) -> requests.Response:
    payload = {**PERIOD, **overrides}
    return requests.post(f'{BASE_URL}/心理周报', json=payload, timeout=TIMEOUT)


class TestGeneratePsychWeekly:

    def test_p21_1_generate_returns_segments(self):
        """生成报告：metrics 五段齐全 + AI 洞察非空（regenerate 走非缓存路径）"""
        resp = gen_report(regenerate=True)
        assert resp.status_code == 200, resp.text
        data = resp.json()['data']
        assert set(data['metrics'].keys()) >= {
            '整体态势', '风险分布', '风险维度分布', '风险学生名单', '趋势'}
        assert data['ai_summary'], 'AI 洞察不应为空（含 LLM 失败降级文本）'
        assert data['cached'] is False

    def test_p21_2_deterministic_metrics(self):
        """确定性口径：在册学生数>0、记录人次>0、标签分布含枚举键、维度分布含'未识别'列"""
        data = gen_report().json()['data']
        overall = data['metrics']['整体态势']
        assert overall['在册学生数'] > 0
        assert overall['记录人次'] > 0
        assert set(overall['标签分布'].keys()) >= {'平稳', '焦虑', '低落', '兴奋', '其他'}
        assert '未识别' in data['metrics']['风险维度分布']

    def test_p21_3_risk_list_not_empty(self):
        """潜在风险名单非空：演示数据中学生 5/7/8/9 本周均分 < 60，确定性命中阈值"""
        data = gen_report().json()['data']
        risk_list = data['metrics']['风险学生名单']
        assert isinstance(risk_list, list) and len(risk_list) > 0, \
            f'演示库应有低分学生进名单，实际 {risk_list}'
        first = risk_list[0]
        assert set(first.keys()) >= {'student_id', '姓名', '班级', '命中维度', '本周均分', '跟进老师'}

    def test_p21_4_trend_has_daily_scores(self):
        """趋势：按日均分序列非空（演示数据跨多天）"""
        data = gen_report().json()['data']
        daily = data['metrics']['趋势']['按日均分']
        assert isinstance(daily, list) and len(daily) > 0
        assert all('date' in d and 'score' in d for d in daily)

    def test_p21_5_idempotent_returns_cached(self):
        """同周期重复调用幂等：返回已有且 cached=True"""
        first = gen_report().json()['data']
        second = gen_report().json()['data']
        assert second['id'] == first['id']
        assert second['cached'] is True

    def test_p21_6_regenerate_forces_recompute(self):
        """regenerate=True 强制重算：cached=False"""
        data = gen_report(regenerate=True).json()['data']
        assert data['cached'] is False

    def test_p21_7_invalid_period_rejected(self):
        """周期非法：end <= start 返回 400"""
        resp = gen_report(period_start='2026-12-01', period_end='2026-11-01')
        assert resp.status_code == 400
        resp = gen_report(period_start='2026-12-01', period_end='2026-12-01')
        assert resp.status_code == 400

    def test_p21_8_default_period_works(self):
        """不传周期时缺省取最近自然周，仍能正常返回 200"""
        resp = requests.post(f'{BASE_URL}/心理周报', json={'regenerate': False}, timeout=TIMEOUT)
        assert resp.status_code == 200, resp.text

    def test_p21_10_partial_period_rejected(self):
        """周期只传一端：返回 400，不得静默改写为当前周（P1-3）"""
        for payload in ({'period_start': '2026-01-05'}, {'period_end': '2026-01-12'}):
            resp = requests.post(f'{BASE_URL}/心理周报', json=payload, timeout=TIMEOUT)
            assert resp.status_code == 400, f'{payload} -> {resp.status_code} {resp.text}'

    def test_p21_11_report_type_whitelist(self):
        """查询接口 report_type 不在白名单 → 400（P2-6）"""
        resp = requests.post(f'{BASE_URL}/查询', json={'report_type': '不存在的类型'}, timeout=30)
        assert resp.status_code == 400, resp.text

    def test_p21_12_node_fields_and_exam_comparison(self):
        """周期节点字段与设计一致（type/title/course/node_time）+ 考试前后均值对比（P2-3/5）"""
        payload = {'period_start': str(today - timedelta(days=7)),
                   'period_end': str(today + timedelta(days=7)),
                   'regenerate': True}
        resp = requests.post(f'{BASE_URL}/心理周报', json=payload, timeout=TIMEOUT)
        assert resp.status_code == 200, resp.text
        trend = resp.json()['data']['metrics']['趋势']
        nodes = trend['周期节点']
        assert nodes, '演示数据有本周考试节点，该窗口应覆盖'
        assert set(nodes[0]) == {'type', 'title', 'course', 'node_time'}
        assert isinstance(trend['考试前后均值对比'], list)
        assert len(trend['考试前后均值对比']) == len(nodes)

    def test_p21_13_coverage_within_100(self):
        """覆盖率不超过 100%（过滤非在册学生，P2-13）"""
        overall = gen_report().json()['data']['metrics']['整体态势']
        cov = overall['覆盖率']
        if cov is not None:
            assert float(cov.rstrip('%')) <= 100.0, cov


class TestPsychReportUnits:
    """B 阶段纯函数单测：结构化列优先、降级、口径、脱敏（不依赖 HTTP/LLM/DB）"""

    def test_p22_1_parse_structured_dims_whitelist(self):
        """结构化列 JSON 解析 + 中文枚举白名单过滤 + 异常兜底"""
        assert prs._parse_structured_dims('["学业压力","非法维度"]') == ['学业压力']
        assert prs._parse_structured_dims('["孤独感","文化冲突"]') == ['孤独感', '文化冲突']
        assert prs._parse_structured_dims(None) == []
        assert prs._parse_structured_dims('') == []
        assert prs._parse_structured_dims('not-json') == []
        assert prs._parse_structured_dims('{"a":1}') == []

    def test_p22_2_risk_distribution_from_emotion_log(self):
        """风险分布按 emotion_log.risk_level 计数，空等级不计（P1 口径切换）"""
        logs = [_log(5, 40, '高'), _log(5, 50, None), _log(6, 70, '中'), _log(7, 80, '低')]
        assert prs._risk_level_distribution(logs) == {'高': 1, '中': 1, '低': 1}

    def test_p22_3_extract_prefers_structured(self, monkeypatch):
        """有结构化维度时不得调用 LLM 降级；同学生多记录去重合并"""
        def boom(*args, **kwargs):
            raise AssertionError('结构化列已有值，不应调用 LLM 提取')
        monkeypatch.setattr(prs, '_extract_dims_for_batch', boom)
        logs = [_log(5, 40, '中', dims='["学业压力","孤独感"]'),
                _log(5, 45, '中', dims='["学业压力"]')]
        assert prs._extract_dimensions(None, logs, []) == {5: ['学业压力', '孤独感']}

    def test_p22_4_extract_fallback_for_empty_column(self, monkeypatch):
        """结构化列为空的历史记录才降级 LLM 文本提取"""
        called = {}

        def fake(batch):
            called['batch'] = batch
            return {item['id']: ['学业压力'] for item in batch}

        monkeypatch.setattr(prs, '_extract_dims_for_batch', fake)
        logs = [_log(8, 50, '中', dims=None, remark='最近考试压力很大')]
        assert prs._extract_dimensions(None, logs, []) == {8: ['学业压力']}
        assert called['batch'] and called['batch'][0]['id'] == 8

    def test_p22_5_risk_list_mid_level_from_emotion_log(self, monkeypatch):
        """均分≥60、无维度、无预警，仅中危流水也应进名单（P1-1）"""
        monkeypatch.setattr(prs.report_dao, 'get_user_name', lambda db, tid: '王某')
        rows = prs._build_risk_list(None, [_log(5, 80, '中')], [], {}, {}, {}, 20)
        assert len(rows) == 1
        assert rows[0]['最高预警等级'] == '中'

    def test_p22_6_risk_list_excludes_low_only(self, monkeypatch):
        """仅低危流水不入选（阈值是中危及以上）"""
        monkeypatch.setattr(prs.report_dao, 'get_user_name', lambda db, tid: None)
        assert prs._build_risk_list(None, [_log(5, 80, '低')], [], {}, {}, {}, 20) == []

    def test_p22_7_risk_list_merges_highest_level(self, monkeypatch):
        """最高预警等级取预警单与流水的较高者"""
        monkeypatch.setattr(prs.report_dao, 'get_user_name', lambda db, tid: '王某')
        alerts = [SimpleNamespace(student_id=5, risk_level='低', teacher_id=1, trigger_reason=None)]
        rows = prs._build_risk_list(None, [_log(5, 80, '中')], alerts, {}, {}, {}, 20)
        assert rows[0]['最高预警等级'] == '中'

    def test_p22_8_sanitize_removes_identifiers(self):
        """AI 载荷脱敏：名单去 student_id/姓名/跟进老师，节点只保留白名单字段（P1-2）"""
        metrics = {
            '风险学生名单': [{'student_id': 5, '姓名': '张伟', '班级': 'A班',
                            '命中维度': ['孤独感'], '本周均分': 40.0, '趋势': '下行',
                            '最高预警等级': '高', '跟进老师': '王建国'}],
            '趋势': {'周期节点': [{'type': '考试', 'title': '期末', 'course': '数学',
                                'node_time': '2026-11-30 09:00'}]},
        }
        out = prs._sanitize_for_ai(metrics)
        item = out['风险学生名单'][0]
        assert item['序号'] == 1
        assert not ({'student_id', '姓名', '跟进老师'} & set(item))
        assert item['班级'] == 'A班' and item['命中维度'] == ['孤独感']
        node = out['趋势']['周期节点'][0]
        assert set(node) == {'type', 'title', 'course', 'node_time'}
        assert node['title'] == '期末'
        # 不得修改原始 metrics（deepcopy）
        assert metrics['风险学生名单'][0]['姓名'] == '张伟'

    def test_p22_9_dim_person_times(self):
        """维度人次 = 命中该维度学生的记录条数（P2-1/2）"""
        logs = [_log(5, 40), _log(5, 45), _log(6, 70)]
        times = prs._dim_person_times(logs, {5: ['学业压力'], 6: []})
        assert times['学业压力'] == 2 and times['孤独感'] == 0

    def test_p22_10_trend_label_uses_daily_avg(self):
        """周内趋势按日均分首末比较：同日多轮低分不翻转趋势（P2-8）"""
        d1, d2 = today - timedelta(days=2), today - timedelta(days=1)
        logs = [_log(5, 80, log_date=d1), _log(5, 30, log_date=d1), _log(5, 60, log_date=d2)]
        assert prs._trend_label(logs) == '上行'   # 日均 55 -> 60

    def test_p22_11_exam_comparison_window(self):
        """考试日前后 3 日均分对比，节点当天不计（P2-3）"""
        from datetime import datetime
        node_day = today - timedelta(days=5)
        node = SimpleNamespace(node_type='考试', title='期中',
                               node_time=datetime(node_day.year, node_day.month, node_day.day, 9, 0))
        logs = [_log(5, 40, log_date=node_day - timedelta(days=1)),
                _log(5, 60, log_date=node_day - timedelta(days=3)),
                _log(5, 70, log_date=node_day + timedelta(days=1)),
                _log(5, 80, log_date=node_day + timedelta(days=3)),
                _log(5, 99, log_date=node_day)]  # 节点当天不计
        out = prs._exam_comparisons(logs, [node])
        assert len(out) == 1
        assert out[0]['before_avg'] == 50.0 and out[0]['after_avg'] == 75.0
        assert out[0]['diff'] == 25.0 and out[0]['before_count'] == 2

    def test_p22_12_teacher_prefers_latest_high_alert(self, monkeypatch):
        """跟进老师优先取最近高危预警的 teacher_id（P2-4）"""
        seen = {}
        monkeypatch.setattr(prs.report_dao, 'get_user_name',
                            lambda db, tid: seen.update(tid=tid) or f'老师{tid}')
        alerts = [SimpleNamespace(student_id=5, risk_level='高', teacher_id=7, trigger_reason=None),
                  SimpleNamespace(student_id=5, risk_level='中', teacher_id=9, trigger_reason=None)]
        prs._build_risk_list(None, [_log(5, 80, '高')], alerts, {}, {}, {'A班': 1}, 20)
        assert seen['tid'] == 7

    def test_p22_13_teacher_falls_back_to_headteacher(self, monkeypatch):
        """无高危预警时跟进老师取班级班主任（P2-4）"""
        seen = {}
        monkeypatch.setattr(prs.report_dao, 'get_user_name',
                            lambda db, tid: seen.update(tid=tid) or '老师')
        alerts = [SimpleNamespace(student_id=5, risk_level='中', teacher_id=9, trigger_reason=None)]
        student = SimpleNamespace(department='A班', real_name='张伟')
        prs._build_risk_list(None, [_log(5, 80, '中')], alerts, {}, {5: student}, {'A班': 1}, 20)
        assert seen['tid'] == 1


class TestQueryPsychWeekly:

    def test_p21_9_query_list_and_detail(self):
        """查询历史报告：心理周报列表非空，按 id 取全文一致"""
        gen_report()
        resp = requests.post(f'{BASE_URL}/查询', json={'report_type': '心理周报'}, timeout=TIMEOUT)
        assert resp.status_code == 200, resp.text
        items = resp.json()['data']['list']
        assert items, '刚生成过心理周报，列表不应为空'

        detail = requests.post(f'{BASE_URL}/查询',
                               json={'report_type': '心理周报', 'report_id': items[0]['id']},
                               timeout=TIMEOUT)
        assert detail.status_code == 200
        assert detail.json()['data']['detail']['id'] == items[0]['id']
