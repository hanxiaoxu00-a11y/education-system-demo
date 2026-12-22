# ==================================================================
# schemas/employee_daily_report_body.py — 员工日报契约
# ==================================================================
# 用途：规范日报新增、修改和读取的数据格式。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 非空校验、可选字段
# 工作原理：
#   1. 解析日期、员工编号和日报正文。
#   2. 校验内容非空并区分局部更新字段。
# ==================================================================

from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator
# 员工日报响应体模型（GET 接口返回给前端时用）
class EmployeeDailyReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int                              # 主键
    employee_id: int                     # 员工ID
    report_date: date                    # 日报所属日期
    content: str                         # 日报文本
    create_time: datetime | None = None  # 创建时间
# 新增员工日报请求体模型（POST 接口接收前端数据时用）
class EmployeeDailyReportCreate(BaseModel):
    report_date: date                 # 日报所属日期
    content: str = Field(min_length=1)  # 日报文本
    employee_id: int | None = None     # 员工ID（可选，不传则用当前登录员工）
    @field_validator('content', mode='before')
    @classmethod
    def check_content(cls, value):
        if value is None or (isinstance(value, str) and value.strip() == ""):
            raise ValueError('日报内容不能为空')
        return value
# 修改员工日报的请求体模型（PATCH 接口用，部分修改）
class EmployeeDailyReportUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")  # 拒绝未定义的字段
    employee_id: int | None = None
    report_date: date | None = None
    content: str | None = Field(default=None, min_length=1)
    @field_validator('content', mode='before')
    @classmethod
    def check_content(cls, value):
        if value is None:
            return value  # 没传内容的情况放行
        if isinstance(value, str) and value.strip() == "":
            raise ValueError('日报内容不能为空')
        return value
