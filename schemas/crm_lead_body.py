# ==================================================================
# schemas/crm_lead_body.py — 客户线索契约
# ==================================================================
# 用途：规定客户资料的新增、局部更新与返回字段。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 字段校验、局部更新
# 工作原理：
#   1. 区分创建、更新和读取模型。
#   2. 检查客户姓名并约束字段类型。
# ==================================================================

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator
# 意向客户响应体模型（GET 接口返回给前端时用）
class CrmLeadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int                              # 主键
    customer_name: str                   # 客户姓名
    contact_info: str | None             # 联系方式
    background_info: str | None          # 客户背景与档案
    follow_up_history: str | None        # 历史跟进记录
    status: str                          # 流转状态
    source_channel: str | None           # 来源渠道
    owner_employee_id: int               # 负责员工ID
    create_time: datetime | None = None  # 创建时间
    update_time: datetime | None = None  # 更新时间
# 新增意向客户请求体模型（POST 接口接收前端数据时用）
class CrmLeadCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=50)   # 客户姓名
    owner_employee_id: int | None = None                        # 负责员工ID（可选，不传则用当前登录员工）
    contact_info: str | None = Field(default=None, max_length=50)     # 联系方式
    background_info: str | None = None                               # 客户背景
    follow_up_history: str | None = None                             # 跟进记录
    status: str | None = Field(default='新增意向', max_length=20)     # 流转状态
    source_channel: str | None = Field(default=None, max_length=30)  # 来源渠道
    @field_validator('customer_name', mode='before')
    @classmethod
    def check_customer_name(cls, value):
        if value is None or (isinstance(value, str) and value.strip() == ""):
            raise ValueError('客户姓名不能为空')
        return value
# 修改意向客户的请求体模型（PATCH 接口用，部分修改）
class CrmLeadUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")  # 拒绝未定义的字段
    customer_name: str | None = Field(default=None, min_length=1, max_length=50)
    contact_info: str | None = Field(default=None, max_length=50)
    background_info: str | None = None
    follow_up_history: str | None = None
    status: str | None = Field(default=None, max_length=20)
    source_channel: str | None = Field(default=None, max_length=30)
    owner_employee_id: int | None = None
    @field_validator('customer_name', mode='before')
    @classmethod
    def check_customer_name(cls, value):
        if value is None:
            return value  # 没传姓名的情况放行
        if isinstance(value, str) and value.strip() == "":
            raise ValueError('客户姓名不能为空')
        return value
