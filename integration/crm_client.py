"""CRM 适配层：留学申请阶段、缺件、时间线。

外部接口契约（待客户确认）：
  GET {CRM_BASE_URL}/api/v1/students/{student_no}/applications
  GET {CRM_BASE_URL}/api/v1/applications/{application_id}/timeline
"""
from __future__ import annotations

from typing import Protocol
from urllib.parse import quote

from integration.base import BaseHttpClient, normalize_items, parse_datetime


class CrmClient(Protocol):
    def list_applications(self, student_no: str) -> list[dict]: ...

    def get_timeline(self, application_id: str) -> list[dict]: ...


def normalize_application(item: dict) -> dict:
    application_id = item.get('application_id') or item.get('id')
    if not application_id:
        raise ValueError('申请缺少 application_id')
    materials = item.get('missing_materials') or []
    missing = []
    if isinstance(materials, list):
        for material in materials:
            if isinstance(material, dict):
                missing.append({
                    'name': material.get('name') or '',
                    'owner': material.get('owner') or 'student',
                })
            elif material:
                missing.append({'name': str(material), 'owner': 'student'})
    updated_at = item.get('updated_at')
    return {
        'application_id': str(application_id),
        'stage': item.get('stage') or '',
        'status': item.get('status') or '',
        'progress_note': item.get('progress_note') or '',
        'updated_at': parse_datetime(updated_at) if updated_at else None,
        'missing_materials': missing,
    }


def normalize_timeline(item: dict) -> dict:
    return {
        'time': parse_datetime(item.get('time')) if item.get('time') else None,
        'stage': item.get('stage') or '',
        'status': item.get('status') or '',
        'note': item.get('note') or '',
    }


class HttpCrmClient(BaseHttpClient):
    service_name = 'CRM'

    def list_applications(self, student_no: str) -> list[dict]:
        path = f'/api/v1/students/{quote(str(student_no), safe="")}/applications'
        return normalize_items(self._get(path), normalize_application)

    def get_timeline(self, application_id: str) -> list[dict]:
        path = f'/api/v1/applications/{quote(str(application_id), safe="")}/timeline'
        return normalize_items(self._get(path), normalize_timeline)
