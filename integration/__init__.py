"""外部系统客户端工厂。

默认（未配置 BASE_URL）返回 None，调用方回退本地表；配置后走 HTTP。
这样演示环境不受外部系统可用性影响，生产接入只改环境变量。
"""
from __future__ import annotations

from config import settings
from integration.academic_client import AcademicClient, HttpAcademicClient
from integration.crm_client import CrmClient, HttpCrmClient


def build_academic_client() -> AcademicClient | None:
    if not settings.ACADEMIC_BASE_URL:
        return None
    return HttpAcademicClient(
        base_url=settings.ACADEMIC_BASE_URL,
        token=settings.ACADEMIC_TOKEN,
        timeout=(settings.EXTERNAL_CONNECT_TIMEOUT, settings.EXTERNAL_READ_TIMEOUT),
        retries=settings.EXTERNAL_RETRIES,
    )


def build_crm_client() -> CrmClient | None:
    if not settings.CRM_BASE_URL:
        return None
    return HttpCrmClient(
        base_url=settings.CRM_BASE_URL,
        token=settings.CRM_TOKEN,
        timeout=(settings.EXTERNAL_CONNECT_TIMEOUT, settings.EXTERNAL_READ_TIMEOUT),
        retries=settings.EXTERNAL_RETRIES,
    )
