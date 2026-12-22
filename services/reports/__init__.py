# ==================================================================
# services/reports/__init__.py — 报告公共组件
# ==================================================================
# 用途：读取提示词，统一报告异常、百分比和返回格式。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 提示词、比例计算、响应封装
# 工作原理：
#   1. 加载同目录模板并检查模型配置状态。
#   2. 计算比例，将报告记录转换为带缓存标识的响应。
# ==================================================================

"""汇总业务数据并生成分析报告。"""

import json
from pathlib import Path

def prompt(name):
    return Path(__file__).with_name(name).read_text(encoding="utf8")

class LLMUnavailableError(RuntimeError):
    """DEEPSEEK_KEY 未配置或模型调用失败（上层降级处理）"""

class ReportNotFoundError(ValueError):
    """查询的报告不存在（api 层映射为 404）"""

def _is_llm_ready() -> bool:
    from config import settings
    return bool(settings.DEEPSEEK_KEY and settings.DEEPSEEK_URL)

def _pct(numerator: int, denominator: int) -> str | None:
    if not denominator:
        return None
    return f'{numerator / denominator * 100:.1f}%'

def _report_response(row, cached: bool) -> dict:
    return {'id': row.id, 'report_type': row.report_type, 'period_type': row.period_type,
        'period_start': str(row.period_start), 'period_end': str(row.period_end),
        'metrics': json.loads(row.metrics_json) if row.metrics_json else {},
        'ai_summary': row.ai_summary or '', 'cached': cached,
        'create_time': row.create_time.strftime('%Y-%m-%d %H:%M:%S') if row.create_time else None,}
