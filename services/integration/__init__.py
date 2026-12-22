# ==================================================================
# services/integration/__init__.py — 外部客户端工厂
# ==================================================================
# 用途：根据配置决定是否启用教务与 CRM 客户端。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 工厂函数、可选数据源
# 工作原理：
#   1. 分别检查教务与 CRM 的连接配置。
#   2. 构建对应 HTTP 客户端，未启用时返回 None。
# ==================================================================

"""对接外部教务与客户系统，构造接口客户端。"""
from __future__ import annotations
from config import settings
from services.integration.academic_client import AcademicClient, HttpAcademicClient
from services.integration.crm_client import CrmClient, HttpCrmClient

def build_academic_client() -> AcademicClient | None:
    if not settings.ACADEMIC_BASE_URL:
        return None
    return HttpAcademicClient(base_url=settings.ACADEMIC_BASE_URL, token=settings.ACADEMIC_TOKEN,
        timeout=(settings.EXTERNAL_CONNECT_TIMEOUT, settings.EXTERNAL_READ_TIMEOUT),
        retries=settings.EXTERNAL_RETRIES,)

def build_crm_client() -> CrmClient | None:
    if not settings.CRM_BASE_URL:
        return None
    return HttpCrmClient(base_url=settings.CRM_BASE_URL, token=settings.CRM_TOKEN,
        timeout=(settings.EXTERNAL_CONNECT_TIMEOUT, settings.EXTERNAL_READ_TIMEOUT),
        retries=settings.EXTERNAL_RETRIES,)
