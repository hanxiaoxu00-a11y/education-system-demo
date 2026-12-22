# ==================================================================
# services/integration/fake.py — 离线客户端
# ==================================================================
# 用途：为测试和演示提供可控的教务与 CRM 返回值。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 测试替身、依赖替换
# 工作原理：
#   1. 注入预设成绩、节点、申请或时间线。
#   2. 按真实客户端的调用方式返回本地数据。
# ==================================================================

"""Fake 客户端：本地演示与单元测试用，不发起网络请求。"""
from __future__ import annotations

class FakeAcademicClient:
    def __init__(self, nodes: list[dict] | None = None, scores: list[dict] | None = None):
        self.nodes = nodes or []
        self.scores = scores or []
    def list_nodes(self, student_no: str, date_from=None, date_to=None) -> list[dict]:
        return list(self.nodes)
    def list_scores(self, student_no: str, semester=None) -> list[dict]:
        return list(self.scores)

class FakeCrmClient:
    def __init__(self, applications: list[dict] | None = None, timelines: dict[str, list[dict]] | None = None):
        self.applications = applications or []
        self.timelines = timelines or {}
    def list_applications(self, student_no: str) -> list[dict]:
        return list(self.applications)
    def get_timeline(self, application_id: str) -> list[dict]:
        return list(self.timelines.get(str(application_id), []))
