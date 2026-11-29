# -*- coding: utf-8 -*-
"""
客服 Agent 相关的请求体 / 响应体定义

包含三张表的：
    1. 课程与项目表  course_project
    2. 活动与讲座表  event_lecture
    3. 活动报名表    event_registration

每张表都有：新增 / 修改 / 删除 / 自然语言转SQL动态查询 四类接口的出入参
"""
from typing import Any, Optional

from pydantic import BaseModel, Field


# ============================================================
# 通用响应结构
# ============================================================
class Resp(BaseModel):
    """通用响应体：message 是提示信息，data 是具体数据"""
    message: str
    data: Any = None


# ============================================================
# 1. 课程与项目表 course_project
# ============================================================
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


class CourseProjectOut(BaseModel):
    """课程与项目的返回结构"""
    id: int
    project_name: str
    category: Optional[str] = None
    description: Optional[str] = None
    target_audience: Optional[str] = None
    tuition_range: Optional[str] = None


# ============================================================
# 2. 活动与讲座表 event_lecture
# ============================================================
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


class EventLectureOut(BaseModel):
    """活动与讲座的返回结构"""
    id: int
    event_name: str
    event_type: Optional[str] = None
    start_time: Optional[str] = None
    location: Optional[str] = None
    max_participants: Optional[int] = None
    current_participants: Optional[int] = None


# ============================================================
# 3. 活动报名表 event_registration
# ============================================================
# 身份证号格式检查的通用写法，三个地方都要用，所以先定义成变量
# 15 位老身份证：全部是数字
# 18 位新身份证：前 17 位是数字，最后一位是数字或字母 X
ID_CARD_PATTERN = r'^(\d{15}|\d{17}[\dXx])$'
ID_CARD_TIP = '身份证号格式不正确，应为15位或18位（18位最后一位可以是X）'


class EventRegistrationAdd(BaseModel):
    """新增活动报名的请求体"""
    event_id: int                                  # 关联活动ID，必填
    customer_id_card: str = Field(                 # 报名客户身份证号，必填
        ..., description='身份证号，15位或18位',
        pattern=ID_CARD_PATTERN,
    )
    customer_name: str                             # 报名客户姓名，必填
    customer_phone: str                            # 报名客户电话，必填
    status: Optional[str] = '已报名'               # 报名状态，默认已报名


class EventRegistrationAddByName(BaseModel):
    """
    按活动名称报名的请求体（供 Dify 等 AI 工作流调用）

    为什么需要这个接口：
        用户在聊天里说"我要报名德国双元制说明会"，
        只会说活动名称，不会说数据库里的数字 ID。
        这个接口会先用名称模糊匹配到活动，再自动完成报名。
    """
    event_name: str                                # 活动名称（模糊匹配），必填
    customer_name: str                             # 报名客户姓名，必填
    customer_phone: str                            # 报名客户电话，必填
    customer_id_card: str = Field(                 # 报名客户身份证号，必填
        ..., description='身份证号，15位或18位',
        pattern=ID_CARD_PATTERN,
    )


class EventRegistrationUpdate(BaseModel):
    """修改活动报名的请求体，所有字段都可以不传，传了才改"""
    event_id: Optional[int] = None
    customer_id_card: Optional[str] = Field(       # 改身份证时才校验格式
        None, description='身份证号，15位或18位',
        pattern=ID_CARD_PATTERN,
    )
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    status: Optional[str] = None


class EventRegistrationOut(BaseModel):
    """活动报名的返回结构"""
    id: int
    event_id: int
    customer_id_card: str
    customer_name: str
    customer_phone: str
    status: Optional[str] = None
    create_time: Optional[str] = None


# ============================================================
# 4. 自然语言转 SQL 动态查询（三张表通用）
# ============================================================
class NlQueryBody(BaseModel):
    """
    自然语言查询的请求体

    question : 客户用大白话提的问题，例如"有没有适合高中生的语言培训"
    table    : 不传则由程序根据接口路径决定（每个接口只查自己那张表）
    """
    question: str


class NlQueryOut(BaseModel):
    """自然语言查询的返回结构：把生成的 SQL 和查到的数据一起返回，方便排查"""
    question: str           # 用户原始问题
    sql: str                # 大模型生成、并已校验过的 SQL
    rows: list              # 查询结果，每行是一个字典
    total: int              # 结果总行数
