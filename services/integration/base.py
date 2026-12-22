# ==================================================================
# services/integration/base.py — 外部请求基础类
# ==================================================================
# 用途：统一处理外部 HTTP 请求、超时、重试和错误。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 超时重试、异常映射
# 工作原理：
#   1. 组装请求头并按策略发送 GET 请求。
#   2. 区分未找到和服务异常，提供日期及列表转换工具。
# ==================================================================

"""外部系统 HTTP 客户端基类：统一超时、重试、错误映射。"""
from __future__ import annotations
import time
from datetime import datetime
from typing import Any
import requests

class ExternalServiceError(Exception):
    """外部系统不可用/业务错误。status_code 为上游 HTTP 状态码（如有）。"""
    def __init__(self, service: str, message: str, status_code: int | None = None):
        self.service = service
        self.status_code = status_code
        self.message = message
        super().__init__(f'{service}调用失败：{message}')

class ExternalNotFoundError(ExternalServiceError):
    """上游 404：学生/单号不存在，调用方应如实提示而不是报系统错误。"""

class BaseHttpClient:
    service_name = 'external'
    def __init__(self, base_url: str, token: str = '', timeout: tuple[float, float] = (2.0, 5.0),
        retries: int = 2, session: requests.Session | None = None, sleep=time.sleep,):
        self.base_url = (base_url or '').rstrip('/')
        self.token = token or ''
        self.timeout = timeout
        self.retries = max(0, int(retries))
        self.session = session or requests.Session()
        self._sleep = sleep
    def _headers(self) -> dict:
        headers = {'Accept': 'application/json'}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        return headers
    def _get(self, path: str, params: dict | None = None):
        url = f'{self.base_url}{path}'
        last_error: ExternalServiceError | None = None
        for attempt in range(self.retries + 1):
            try:
                resp = self.session.get(url, params=params, headers=self._headers(), timeout=self.timeout)
            except requests.RequestException as exc:
                last_error = ExternalServiceError(self.service_name, f'网络异常：{exc}')
            else:
                if resp.status_code == 404:
                    raise ExternalNotFoundError(self.service_name, '记录不存在', 404)
                if resp.status_code in (401, 403):
                    raise ExternalServiceError(self.service_name, '鉴权失败', resp.status_code)
                if resp.status_code == 429 or resp.status_code >= 500:
                    last_error = ExternalServiceError(self.service_name, f'上游返回 {resp.status_code}', resp.status_code)
                elif resp.status_code >= 400:
                    raise ExternalServiceError(self.service_name, f'上游返回 {resp.status_code}', resp.status_code)
                else:
                    try:
                        payload = resp.json()
                    except ValueError as exc:
                        raise ExternalServiceError(self.service_name, '响应不是合法 JSON') from exc
                    if not isinstance(payload, dict):
                        return payload if isinstance(payload, list) else []
                    code = payload.get('code', 0)
                    if code not in (0, '0', None):
                        raise ExternalServiceError(self.service_name,
                            payload.get('message') or f'业务错误 code={code}', code if isinstance(code, int) else None,)
                    data = payload.get('data')
                    return data if isinstance(data, list) else ([] if data is None else data)
            if attempt < self.retries:
                self._sleep(min(0.5 * (2 ** attempt), 2.0))
        raise last_error or ExternalServiceError(self.service_name, '调用失败')

def parse_datetime(value: Any) -> datetime:
    """兼容 ISO8601（含 Z/时区）与常见的无时区写法。"""
    if isinstance(value, datetime):
        return value
    text = str(value or '').strip()
    if not text:
        raise ValueError('时间为空')
    try:
        return datetime.fromisoformat(text.replace('Z', '+00:00'))
    except ValueError:
        pass
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError(f'无法解析时间: {value}')

def normalize_items(data: Any, normalizer) -> list[dict]:
    """逐条归一化；脏数据跳过，避免一条坏数据拖垮整次查询。"""
    if not isinstance(data, list):
        return []
    result = []
    for item in data:
        if not isinstance(item, dict):
            continue
        try:
            result.append(normalizer(item))
        except (ValueError, TypeError):
            continue
    return result
