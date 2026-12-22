# ==================================================================
# schemas/student_agent_body.py — 学生助手契约
# ==================================================================
# 用途：约束学生事务、审批、投诉及关怀对话参数。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 类型转换、动作枚举
# 工作原理：
#   1. 统一学生标识，处理空日期等可选输入。
#   2. 限定对话动作、请求编号和自评分范围。
# ==================================================================

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator

class StudentBaseReq(BaseModel):
    """学生服务请求基础字段（学号或用户 ID + 学生原始输入）"""
    student_id: str = Field(..., max_length=50, description='学号（sys_user.username）或用户 ID')
    content: str = Field('', description='学生原始输入内容')
    @field_validator('student_id', mode='before')
    @classmethod
    def _coerce_student_id(cls, value):
        # 兼容数字 ID 与字符串学号，统一转成字符串
        return str(value).strip()

class LeaveReq(StudentBaseReq):
    service_type: str = Field('请假', max_length=20, description='服务类型：请假/证明开具等')
    start_time: Optional[datetime] = Field(None, description='开始时间（请假用）')
    end_time: Optional[datetime] = Field(None, description='结束时间（请假用）')
    reason: Optional[str] = Field(None, max_length=255, description='申请事由，缺省取 content')
    related_academic_id: Optional[int] = Field(None, description='关联学业节点 ID（缓考/考务变更用）')
    @field_validator('start_time', 'end_time', 'related_academic_id', mode='before')
    @classmethod
    def _empty_to_none(cls, value):
        # 工作流对非时间类事项会传空字符串，这里统一按未填写处理
        if isinstance(value, str) and not value.strip():
            return None
        return value

class ApproveReq(BaseModel):
    """班主任审批行政申请"""
    service_id: int = Field(..., description='申请单 ID')
    action: str = Field(..., description='审批动作：已通过/已驳回')
    approver_id: int = Field(..., description='审批人（sys_user.id）')
    comment: str = Field('', max_length=255, description='审批意见')

class PendingReq(BaseModel):
    approver_id: int = Field(..., description='审批人（sys_user.id）')

class TicketHandleReq(BaseModel):
    """老师处理工单"""
    ticket_id: int = Field(..., description='工单 ID')
    status: str = Field(..., description='处理进度：待处理/处理中/已解决')
    operator: str = Field('', max_length=50, description='处理人')
    solution: str = Field('', description='解决方案（已解决时填写）')
    note: str = Field('', max_length=255, description='处理备注')

class StudentAgentResp(BaseModel):
    message: str
    data: dict

from typing import Literal
from pydantic import ConfigDict

class StudentTurn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    session_id: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    request_id: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    content: str = Field(default="", max_length=2000)

class ComplaintTurn(StudentTurn):
    action: Literal["message","confirm","cancel","status","history"] = "message"

class CareTurn(StudentTurn):
    action: Literal["notice","consent","message","withdraw","history"] = "message"
    self_score: int | None = Field(None, ge=0, le=100, strict=True)
