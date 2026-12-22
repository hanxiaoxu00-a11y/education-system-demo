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
    return OpenAI(**kwargs)

def ask_deepseek(user_question:str,sys_tip:str,model:str=DS_MODEL.flash.value,key:str=DEEPSEEK_KEY,url:str=DEEPSEEK_URL):
    client = _build_openai_client(key, url)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": sys_tip},
            {"role": "user", "content": user_question},
        ],
        stream=False,
        reasoning_effort="high",
        extra_body={"thinking": {"type": "enabled"}}
    )
    return response


def _extract_json_text(text: str) -> str:
    """剥离 markdown 代码围栏，截取首个 { 或 [ 到最后一个 } 或 ] 之间的内容"""
    text = (text or '').strip()
    if text.startswith('```'):
        text = text.strip('`').lstrip('json').strip()
    for open_ch, close_ch in (('{', '}'), ('[', ']')):
        start, end = text.find(open_ch), text.rfind(close_ch)
        if start != -1 and end > start:
            return text[start:end + 1]
    return text


def _parse_json_text(text: str):
    """解析模型输出的 JSON。

    先整体 loads；失败（如输出后跟解释文字导致 Extra data）则从首个 {/[ 开始
    raw_decode 取第一个完整 JSON 值。解析不出抛 json.JSONDecodeError。
    """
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
    """要求模型只输出 JSON 的封装：解析失败自动重试，仍失败抛 ValueError。

    供结构化信息提取等场景复用（如全域经营报告的画像维度提取）。
    """
    last_err = None
    for _ in range(retries + 1):
        response = ask_deepseek(user_question=user_question, sys_tip=sys_tip,
                                model=model, key=key, url=url)
        try:
            return _parse_json_text(response.choices[0].message.content)
        except json.JSONDecodeError as exc:
            last_err = exc
    raise ValueError(f'LLM JSON 解析失败: {last_err}')


if __name__ == '__main__':

    user_question = '你是谁'
    sys_tip = ''
    response = ask_deepseek(model=DS_MODEL.flash.value,user_question=user_question,sys_tip=sys_tip)

    print(response.choices[0].message.content)

