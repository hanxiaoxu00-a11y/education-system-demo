from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ReportGenReq(BaseModel):
    """全域经营报告生成请求"""

    period_start: date = Field(..., description='统计周期开始（含）')
    period_end: date = Field(..., description='统计周期结束（不含）')
    regenerate: bool = Field(False, description='同周期报告已存在时是否强制重算')
    notify_emails: list[str] = Field(default_factory=list, description='报告推送邮箱（可选，失败不影响返回）')
    stale_days: int = Field(14, ge=1, le=90, description='流失风险预警的超期天数阈值')
    creator_id: Optional[int] = Field(None, description='触发人 ID（sys_user.id，系统触发展为空）')

    @field_validator('notify_emails', mode='before')
    @classmethod
    def _coerce_emails(cls, value):
        # 兼容单个字符串传入
        if isinstance(value, str):
            return [value.strip()] if value.strip() else []
        return value


class ReportQueryReq(BaseModel):
    """历史报告查询请求"""

    report_type: str = Field('全域经营', max_length=30, description='报告类型')
    limit: int = Field(10, ge=1, le=50, description='列表条数上限')
    report_id: Optional[int] = Field(None, description='按 id 取报告全文（优先于列表）')


class ReportResp(BaseModel):
    message: str
    data: dict
