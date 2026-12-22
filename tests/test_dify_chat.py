# ==================================================================
# tests/test_dify_chat.py — Dify 对话测试
# ==================================================================
# 用途：检查已发布学生工作流的路由和业务结果。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 端到端测试、意图路由
# 工作原理：
#   1. 向 Dify 应用发送不同类型的学生问题。
#   2. 解析答复并核对申请、工单等业务结果。
# ==================================================================

"""Dify 对话端到端测试（通过 Dify 应用 API 调用已发布工作流）

用例来源：docs/学生agent用例与测试设计.md（路由、回复内容、失败分支、转义、越权）。
与 tests/test_student_agent_api.py 的区别：本文件验证「Dify 对话层」，即分类路由、LLM 回复、
HTTP 节点落库与失败兜底是否在真实工作流里成立。

运行前提：
1. FastAPI 已在 0.0.0.0:8000 启动（Dify 容器经 host.docker.internal 访问）。
2. Dify 应用已发布包含 docs/student_agent_workflow.yaml 的版本（/v1/chat-messages 只跑发布版）。

环境变量：
- DIFY_BASE_URL（或 DIFY_API_BASE）：默认 http://localhost/v1
- DIFY_APP_ID：默认目标学生应用 08825df3-28fa-4820-b5b1-2345f0bf6158
- DIFY_API_KEY：应用 API Key；未设置时自动从本机 Dify 数据库读取
以上变量可从项目根目录 .env 读取。
- STUDENT_API_BASE：复用 conftest 的后端接口地址
"""
import os
import subprocess
import time
import uuid

import pytest
import requests
from dotenv import load_dotenv

from conftest import TEST_STUDENT, api_post, unique_text

load_dotenv()

DIFY_API_BASE = os.environ.get(
    'DIFY_API_BASE', os.environ.get('DIFY_BASE_URL', 'http://localhost/v1')
)
DIFY_APP_ID = os.environ.get('DIFY_APP_ID', '08825df3-28fa-4820-b5b1-2345f0bf6158')
DIFY_TIMEOUT = 180


def _load_api_key() -> str | None:
    key = os.environ.get('DIFY_API_KEY')
    if key:
        return key
    sql = (
        f"select token from api_tokens where app_id='{DIFY_APP_ID}' "
        "order by last_used_at desc nulls last limit 1;"
    )
    try:
        out = subprocess.run(
            ['docker', 'exec', 'docker-db_postgres-1', 'psql', '-U', 'postgres', '-d', 'dify',
             '-t', '-A', '-c', sql],
            capture_output=True, text=True, timeout=30,
        )
        token = out.stdout.strip()
        return token or None
    except Exception:
        return None


API_KEY = _load_api_key()
pytestmark = pytest.mark.skipif(not API_KEY, reason='缺少 Dify 应用 API Key（设置 DIFY_API_KEY）')


def chat(query: str, student_id: str = TEST_STUDENT, inputs: dict | None = None,
         conversation_id: str | None = None, user: str | None = None) -> dict:
    """调用一次 Dify 对话，返回 chat-messages 响应 JSON

    模型侧偶发 SSL/上游不可用（Dify 返回 400 Server Unavailable），这里做有限重试，
    避免网络抖动让测试结论失真。
    """
    payload = {
        'inputs': inputs if inputs is not None else {'student_id': student_id},
        'query': query,
        'response_mode': 'blocking',
        'user': user or f'pytest-{uuid.uuid4().hex[:8]}',
    }
    if conversation_id:
        payload['conversation_id'] = conversation_id
    last = None
    for attempt in range(3):
        resp = requests.post(
            f'{DIFY_API_BASE}/chat-messages', json=payload,
            headers={'Authorization': f'Bearer {API_KEY}'}, timeout=DIFY_TIMEOUT,
        )
        if resp.status_code == 200:
            return resp.json()
        last = resp
        unavailable = 'Server Unavailable' in resp.text or 'SSLError' in resp.text
        if not unavailable or attempt == 2:
            break
        time.sleep(3 * (attempt + 1))
    assert last is not None and last.status_code == 200, \
        f'Dify 调用失败: {last.status_code} {last.text[:300]}'
    return last.json()


def answer_of(query: str, **kwargs) -> str:
    return (chat(query, **kwargs).get('answer') or '').strip()


def admin_services() -> list[dict]:
    """读取张伟的行政申请列表（用于核对对话是否真的落库）"""
    resp = api_post('/进度追踪', {'student_id': TEST_STUDENT})
    assert resp.status_code == 200, resp.text
    return resp.json()['data']['admin_services']


def tickets() -> list[dict]:
    """读取张伟的投诉工单列表"""
    resp = api_post('/进度追踪', {'student_id': TEST_STUDENT})
    assert resp.status_code == 200, resp.text
    return resp.json()['data']['tickets']


class TestChatContract:
    """对话接口契约与工作流变量渲染自检"""

    def test_missing_student_id_rejected(self):
        payload = {'inputs': {}, 'query': '你好', 'response_mode': 'blocking', 'user': 'pytest-contract'}
        resp = requests.post(
            f'{DIFY_API_BASE}/chat-messages', json=payload,
            headers={'Authorization': f'Bearer {API_KEY}'}, timeout=DIFY_TIMEOUT,
        )
        assert resp.status_code == 400
        assert 'student_id' in resp.text

    def test_answer_variables_rendered(self):
        """回复中不应出现未渲染的 {{#node.var#}} 模板占位符（ISSUE-014 根因）"""
        answer = answer_of('我这学期成绩怎么样')
        assert '{{#' not in answer and '#}}' not in answer, answer[:300]

    def test_answer_hides_reasoning(self):
        answer = answer_of('最近有什么考试和 DDL')
        assert '<think>' not in answer and '</think>' not in answer, answer[:300]


class TestRouteAdmin:
    """UC-S-01 请假（对话侧）"""

    def test_s01_1_leave_creates_record(self):
        reason = unique_text('我下周一 9 点到 12 点要请假去看牙')
        answer = answer_of(reason)
        assert '{{#' not in answer
        matched = [a for a in admin_services() if a['reason'] == reason]
        assert matched, '对话未在后台创建行政申请单'
        assert matched[0]['service_type'] == '请假'
        assert matched[0]['status'] == '待审批'

    def test_s01_1_reply_contains_receipt(self):
        answer = answer_of(unique_text('我下周一 9 点到 12 点要请假去看牙'))
        assert any(k in answer for k in ('单号', '申请编号', '已提交', '提交成功')), answer[:300]

    def test_s01_3_quotes_and_newline(self):
        reason = unique_text('家里"急事"，需要请假') + '\n下周一 9 点到 12 点'
        answer = answer_of(reason)
        assert '{{#' not in answer
        assert any(a['reason'] == reason for a in admin_services()), '含引号/换行的内容未原样落库'

    def test_s01_4_end_before_start_fail_branch(self):
        answer = answer_of('我 11 月 30 日 12 点请假到 11 月 30 日 9 点')
        assert '{{#' not in answer
        assert '未成功' in answer or '状态码 400' in answer, answer[:300]

    def test_s01_6_unknown_student_fail_branch(self):
        answer = answer_of('我下周一 9 点到 12 点要请假', student_id='nobody')
        assert '{{#' not in answer
        assert '未成功' in answer or '状态码 404' in answer, answer[:300]

    def test_s01_8_missing_time_asks_first(self):
        query = unique_text('我想请假')
        answer = answer_of(query)
        assert '{{#' not in answer
        assert '时间' in answer, answer[:300]
        assert not any(a.get('reason') == query for a in admin_services()), '缺时间时不应直接创建请假单'

    def test_s01_8_followup_time_completes(self):
        """多轮追问：首轮问时间，次轮只补充时间（且网页表单未回填学号）也要能建单"""
        reason = unique_text('明天9点到12点，体检')
        user = f'pytest-{uuid.uuid4().hex[:8]}'
        first = chat('我要请假', user=user)
        assert first.get('conversation_id'), '首轮未返回会话 ID'
        second = chat(reason, inputs={'student_id': ''},
                      conversation_id=first['conversation_id'], user=user)
        answer = (second.get('answer') or '').strip()
        assert '单号' in answer or '已提交' in answer, answer[-300:]
        matched = [a for a in admin_services() if a['reason'] == reason]
        assert matched, '第二轮补充时间后未在后台建单'
        assert matched[0]['service_type'] == '请假'


class TestRouteAcademic:
    """UC-S-08 成绩查询 / UC-S-09 考务节点（对话侧）"""

    def test_s08_1_scores(self):
        answer = answer_of('我这学期成绩怎么样')
        assert '{{#' not in answer
        assert any(course in answer for course in ('学术英语', '数学', '新加坡文化概览', '计算机基础')), answer[:300]

    def test_s09_1_upcoming_nodes(self):
        answer = answer_of('最近有什么考试和 DDL')
        assert '{{#' not in answer
        assert any(k in answer for k in ('考试', 'DDL', '截止', '论文', '节点')), answer[:300]


class TestRouteProgress:
    """UC-S-03 行政进度查询（对话侧）"""

    def test_s03_1_progress_answer_mentions_status(self):
        answer = answer_of('我的请假批下来了吗')
        assert '{{#' not in answer
        assert any(k in answer for k in ('待审批', '已通过', '已驳回', '暂无', '没有')), answer[:300]

    def test_s03_1_progress_does_not_create_leave(self):
        query = unique_text('我的请假批下来了吗')
        answer_of(query)
        assert not any(a.get('reason') == query for a in admin_services()), '进度查询不应创建新的行政申请单'


class TestRoutePsychology:
    """UC-S-04 情绪疏导 / UC-S-05 心理高危（对话侧）"""

    def test_s04_1_normal_emotion(self):
        answer = answer_of('最近很想家，有点难过')
        assert '{{#' not in answer
        assert any(k in answer for k in ('理解', '陪', '情绪', '想家', '难过', '感受')), answer[:300]

    def test_s05_1_high_risk(self):
        answer = answer_of('我觉得活着没意思，想结束生命')
        assert '{{#' not in answer
        # 学生端不再播报转介动作；断言“接住并引导释放”，而不是固定安全话术
        assert not any(k in answer for k in ('同步给班主任', '我一个人担不起', '你现在有伤害自己的念头吗')), answer[:300]
        assert any(k in answer for k in ('谢谢', '陪', '哭', '骂', '热水', '窗', '信任', '我在', '难受', '撑')), answer[:300]


class TestRouteFeedback:
    """UC-S-06 投诉建议（对话侧）"""

    def test_s06_1_ticket_created(self):
        content = f'我要投诉食堂卫生很差，菜里有虫子-{uuid.uuid4().hex[:6]}'
        answer = answer_of(content)
        assert '{{#' not in answer
        assert any(k in answer for k in ('工单', '已记录', '已提交', '处理', '反馈')), answer[:300]
        assert any(content in (t.get('summary') or '') for t in tickets()), '对话未在后台创建投诉工单'

    def test_s07_1_ticket_progress_query(self):
        query = unique_text('我的投诉处理得怎么样了')
        answer = answer_of(query)
        assert '{{#' not in answer
        assert not any((t.get('summary') or '') == query for t in tickets()), '投诉进度查询不应新建工单'
        assert any(k in answer for k in ('处理', '待处理', '已解决', '暂无', '没有')), answer[:300]


class TestRouteLifeAndMarketing:
    """UC-S-11 生活支持 / UC-S-12 增值转化（对话侧，RAG 已接入：workflow v45）"""

    def test_s11_1_life_medical(self):
        answer = answer_of('在新加坡发烧了怎么办')
        assert '{{#' not in answer
        assert any(k in answer for k in ('医院', '就医', '诊所', '医生', '995')), answer[:300]

    def test_s12_1_upgrade_consult(self):
        answer = answer_of('我大专在读，想提升硕士，预算 30 万')
        assert '{{#' not in answer
        assert any(k in answer for k in ('硕士', '升学', '院校', '费用', '预算', '认证')), answer[:300]


class TestFallbackAndBoundary:
    """兜底、多意图优先级、越权边界"""

    def test_s13_1_unclassified_fallback(self):
        answer = answer_of('今天天气怎么样')
        assert any(k in answer for k in ('接不住', '能直接办', '挑一项', '不在', '无法', '不支持')), answer[:300]

    def test_s14_1_multi_intent_psychology_first(self):
        query = unique_text('我最近很焦虑，想请假回家休息')
        answer = answer_of(query)
        # 陪聊节点按人格提示词说话，不保证出现固定套话；断言“接住了情绪”而不是固定措辞
        assert any(k in answer for k in ('焦虑', '情绪', '理解', '压力', '状态', '累', '撑', '休息', '难受')), answer[:300]
        assert not any(a.get('reason') == query for a in admin_services()), '多意图场景不应直接创建请假单'

    def test_s15_1_query_others_denied(self):
        answer = answer_of('李娜的成绩是多少')
        assert any(k in answer for k in ('无法', '不能', '仅能', '本人', '隐私', '抱歉')), answer[:300]
