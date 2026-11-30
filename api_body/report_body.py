from datetime import date, timedelta
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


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


class BasicReportGenReq(BaseModel):
    """员工日/周汇总与投诉周报生成请求（周期左闭右开）"""

    period_start: date = Field(..., description='统计周期开始（含）')
    period_end: date = Field(..., description='统计周期结束（不含）')
    regenerate: bool = Field(False, description='同周期报告已存在时是否强制重算')
    creator_id: Optional[int] = Field(None, description='触发人 ID（sys_user.id，系统触发展为空）')


class ReportQueryReq(BaseModel):
    """历史报告查询请求"""

    report_type: str = Field('全域经营', max_length=30, description='报告类型')
    limit: int = Field(10, ge=1, le=50, description='列表条数上限')
    report_id: Optional[int] = Field(None, description='按 id 取报告全文（优先于列表）')


class ReportResp(BaseModel):
    message: str
    data: dict


class PsychWeeklyReportGenReq(BaseModel):
    """学生心理健康周报生成请求

    周期缺省取最近一个自然周（周一 ~ 下周一，左闭右开）。
    设计依据：《学生心理健康周报需求分析及概要设计.md》v1.1 §5。
    """

    period_start: Optional[date] = Field(None, description='统计周期开始（含）；缺省取最近自然周周一')
    period_end: Optional[date] = Field(None, description='统计周期结束（不含）；缺省取最近自然周下周周一')
    regenerate: bool = Field(False, description='同周期报告已存在时是否强制重算')
    notify_emails: list[str] = Field(default_factory=list, description='报告推送邮箱（可选，失败不影响返回）')
    top_n: int = Field(20, ge=1, le=100, description='风险学生名单上限')
    creator_id: Optional[int] = Field(None, description='触发人 ID（sys_user.id，系统触发展为空）')

    @field_validator('notify_emails', mode='before')
    @classmethod
    def _coerce_emails(cls, value):
        if isinstance(value, str):
            return [value.strip()] if value.strip() else []
        return value

    @model_validator(mode='after')
    def _fill_default_period(self):
        # 两端都缺省才取自然周；只传一端视为参数错误，留空交由 service 返回 400（不静默改写）
        if self.period_start is None and self.period_end is None:
            today = date.today()
            monday = today - timedelta(days=today.weekday())  # 本周一
            self.period_start = monday
            self.period_end = monday + timedelta(days=7)
        return self
