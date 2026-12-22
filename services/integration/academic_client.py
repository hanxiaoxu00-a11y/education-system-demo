# ==================================================================
# services/integration/academic_client.py — 教务系统适配
# ==================================================================
# 用途：获取外部成绩和考试、作业等学业节点。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 接口协议、字段标准化
# 工作原理：
#   1. 按学生标识调用外部教务接口。
#   2. 规范日期、成绩与节点字段供学生服务使用。
# ==================================================================

"""教务系统适配层：成绩、考试/DDL 节点。"""
from __future__ import annotations
from typing import Protocol
from urllib.parse import quote
from services.integration.base import BaseHttpClient, normalize_items, parse_datetime

class AcademicClient(Protocol):
    def list_nodes(self, student_no: str, date_from: str | None = None, date_to: str | None = None) -> list[dict]: ...
    def list_scores(self, student_no: str, semester: str | None = None) -> list[dict]: ...

def normalize_node(item: dict) -> dict:
    node_id = item.get('node_id') or item.get('id')
    title = item.get('title') or item.get('name')
    node_time = parse_datetime(item.get('time') or item.get('node_time'))
    if not node_id or not title:
        raise ValueError('节点缺少 node_id/title')
    return {'node_id': str(node_id), 'node_type': item.get('type') or item.get('node_type') or 'DDL',
        'title': str(title), 'course_name': item.get('course') or item.get('course_name'),
        'node_time': node_time, 'location': item.get('location'), 'status': item.get('status') or 'scheduled',}

def normalize_score(item: dict) -> dict:
    course_name = item.get('course_name') or item.get('course')
    if not course_name:
        raise ValueError('成绩缺少课程名')
    try:
        score = float(item.get('score'))
    except (TypeError, ValueError) as exc:
        raise ValueError(f'成绩不是数字: {item.get("score")}') from exc
    return {'course_name': str(course_name), 'score': score, 'semester': item.get('semester'),
        'credit': item.get('credit'),}

class HttpAcademicClient(BaseHttpClient):
    service_name = '教务系统'
    def list_nodes(self, student_no: str, date_from: str | None = None, date_to: str | None = None) -> list[dict]:
        params = {}
        if date_from:
            params['from'] = date_from
        if date_to:
            params['to'] = date_to
        path = f'/api/v1/students/{quote(str(student_no), safe="")}/nodes'
        return normalize_items(self._get(path, params or None), normalize_node)
    def list_scores(self, student_no: str, semester: str | None = None) -> list[dict]:
        params = {'semester': semester} if semester else None
        path = f'/api/v1/students/{quote(str(student_no), safe="")}/scores'
        return normalize_items(self._get(path, params), normalize_score)
