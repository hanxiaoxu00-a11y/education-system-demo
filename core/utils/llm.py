# ==================================================================
# core/utils/llm.py — 大模型调用
# ==================================================================
# 用途：封装 DeepSeek 文本问答和结构化 JSON 输出。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - 模型客户端、JSON 解析、用量记录
# 工作原理：
#   1. 构建模型客户端，发送提示和问题。
#   2. 登记用量，解析结构化结果并处理重试。
# ==================================================================

from core.model_usage import attempt, invalid_json, record, usage
import enum
import os
import json
import httpx
from openai import OpenAI
from config import settings
DEEPSEEK_KEY = settings.DEEPSEEK_KEY
DEEPSEEK_URL = settings.DEEPSEEK_URL

class DS_MODEL(enum.Enum):
    flash="deepseek-flash"
    pro="deepseek-pro"

def _build_openai_client(key:str, url:str, timeout:float=120.0) -> OpenAI:
    """按配置构建 OpenAI client；LLM_PROXY 非空时出站走代理（本机直连被 TLS 拦截的场景）"""
    kwargs = {'api_key': key, 'base_url': url, 'timeout': timeout}
    if os.getenv("LLM_DIRECT") == "1":
        kwargs['http_client'] = httpx.Client(trust_env=False, timeout=timeout)
    elif settings.LLM_PROXY:
        kwargs['http_client'] = httpx.Client(proxy=settings.LLM_PROXY, timeout=timeout)
    if usage.get() is not None:
        kwargs.update(max_retries=0, timeout=30)
    return OpenAI(**kwargs)

def ask_deepseek(user_question:str,sys_tip:str,model:str=DS_MODEL.flash.value,key:str=DEEPSEEK_KEY,url:str=DEEPSEEK_URL):
    with attempt(model):
        client = _build_openai_client(key, url)
        response = client.chat.completions.create(model=model, messages=[{"role": "system", "content": sys_tip},
                {"role": "user", "content": user_question},], stream=False, reasoning_effort="high",
            extra_body={"thinking": {"type": "enabled"}})
        record(response)
    return response

def _parse_json_text(text: str):
    """解析模型输出的 JSON。"""
    text = (text or '').strip()
    if text.startswith('```'):
        text = text.strip('`').lstrip('json').strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    for start in (text.find('{'), text.find('[')):
        if start == -1:
            continue
        try:
            value, _end = decoder.raw_decode(text[start:])
            return value
        except json.JSONDecodeError:
            continue
    raise json.JSONDecodeError('no valid json found', text, 0)

def ask_deepseek_json(user_question:str, sys_tip:str, model:str=DS_MODEL.flash.value,
                      key:str=DEEPSEEK_KEY, url:str=DEEPSEEK_URL, retries:int=1):
    """要求模型只输出 JSON 的封装：解析失败自动重试，仍失败抛 ValueError。"""
    last_err = None
    for _ in range(retries + 1):
        response = ask_deepseek(user_question=user_question, sys_tip=sys_tip, model=model, key=key, url=url)
        try:
            return _parse_json_text(response.choices[0].message.content)
        except json.JSONDecodeError as exc:
            invalid_json()
            last_err = exc
    raise ValueError(f'LLM JSON 解析失败: {last_err}')
