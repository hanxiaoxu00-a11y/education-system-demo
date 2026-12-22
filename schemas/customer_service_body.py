# ==================================================================
# schemas/customer_service_body.py — 客服业务契约
# ==================================================================
# 用途：定义课程、活动、报名和自然语言查询参数。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 必填字段、格式校验
# 工作原理：
#   1. 按操作区分必填及可选字段。
#   2. 校验报名证件格式，定义统一响应结构。
# ==================================================================


"""客服 Agent 相关的请求体 / 响应体定义"""
from typing import Any, Optional
from pydantic import BaseModel, Field

class Resp(BaseModel):
    """通用响应体：message 是提示信息，data 是具体数据"""
    message: str
    data: Any = None

class CourseProjectAdd(BaseModel):
    """新增课程与项目的请求体"""
    project_name: str                  # 项目/课程名称，必填
    category: Optional[str] = None     # 类别
    description: Optional[str] = None  # 项目详情介绍
    target_audience: Optional[str] = None  # 适合人群/学历要求
    tuition_range: Optional[str] = None    # 学费区间

class CourseProjectUpdate(BaseModel):
    """修改课程与项目的请求体，所有字段都可以不传，传了才改"""
    project_name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    target_audience: Optional[str] = None
    tuition_range: Optional[str] = None

class EventLectureAdd(BaseModel):
    """新增活动与讲座的请求体"""
    event_name: str                            # 活动/讲座名称，必填
    event_type: Optional[str] = None           # 类型：线上/线下
    start_time: str                            # 开始时间，格式 2026-01-01 10:00:00，必填
    location: Optional[str] = None             # 地点或线上链接
    max_participants: Optional[int] = None     # 最大报名人数
    current_participants: Optional[int] = 0    # 当前报名人数，默认 0

class EventLectureUpdate(BaseModel):
    """修改活动与讲座的请求体，所有字段都可以不传，传了才改"""
    event_name: Optional[str] = None
    event_type: Optional[str] = None
    start_time: Optional[str] = None
    location: Optional[str] = None
    max_participants: Optional[int] = None
    current_participants: Optional[int] = None

ID_CARD_PATTERN = r'^(\d{15}|\d{17}[\dXx])$'
ID_CARD_TIP = '身份证号格式不正确，应为15位或18位（18位最后一位可以是X）'

class EventRegistrationAdd(BaseModel):
    """新增活动报名的请求体"""
    event_id: int                                  # 关联活动ID，必填
    customer_id_card: str = Field(                 # 报名客户身份证号，必填
        ..., description='身份证号，15位或18位', pattern=ID_CARD_PATTERN,)
    customer_name: str                             # 报名客户姓名，必填
    customer_phone: str                            # 报名客户电话，必填
    status: Optional[str] = '已报名'               # 报名状态，默认已报名

class EventRegistrationAddByName(BaseModel):
    """按活动名称报名的请求体（供 Dify 等 AI 工作流调用）"""
    event_name: str                                # 活动名称（模糊匹配），必填
    customer_name: str                             # 报名客户姓名，必填
    customer_phone: str                            # 报名客户电话，必填
    customer_id_card: str = Field(                 # 报名客户身份证号，必填
        ..., description='身份证号，15位或18位', pattern=ID_CARD_PATTERN,)

class EventRegistrationUpdate(BaseModel):
    """修改活动报名的请求体，所有字段都可以不传，传了才改"""
    event_id: Optional[int] = None
    customer_id_card: Optional[str] = Field(       # 改身份证时才校验格式
        None, description='身份证号，15位或18位', pattern=ID_CARD_PATTERN,)
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    status: Optional[str] = None

class NlQueryBody(BaseModel):
    """自然语言查询的请求体"""
    question: str

