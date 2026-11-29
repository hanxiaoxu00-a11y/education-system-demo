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
    def __init__(self, applications: list[dict] | None = None,
                 timelines: dict[str, list[dict]] | None = None):
        self.applications = applications or []
        self.timelines = timelines or {}

    def list_applications(self, student_no: str) -> list[dict]:
        return list(self.applications)

    def get_timeline(self, application_id: str) -> list[dict]:
        return list(self.timelines.get(str(application_id), []))
