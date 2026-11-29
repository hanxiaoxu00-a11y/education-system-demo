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


EMOTION_TAG_CHOICES = ('平稳', '焦虑', '低落', '兴奋')
RISK_LEVEL_CHOICES = ('高', '中', '低')
REPORT_DIM_CHOICES = ('学业压力', '孤独感', '文化冲突', '睡眠食欲异常', '绝望感', '人际困扰')


class PsychologyReq(StudentBaseReq):
    """心理关怀请求

    结构化字段全部 Optional：Dify 新版会带上模型的评估结果（模型优先，ISSUE-034）；
    旧调用只传 student_id + content 时后端回退关键词判定，保持向后兼容。
    """

    emotion_tag: Optional[str] = Field(None, max_length=10, description='情绪标签：平稳/焦虑/低落/兴奋')
    emotion_score: Optional[int] = Field(None, description='情绪分值 0-100（越高越平稳）')
    risk_level: Optional[str] = Field(None, max_length=10, description='风险等级：高/中/低')
    trend: Optional[str] = Field(None, max_length=10, description='相对上一轮的走势：up/flat/down')
    trigger_reason: Optional[str] = Field(None, max_length=1000, description='给老师看的客观摘要（不含姓名学号）')
    risk_evidence: list[str] = Field(default_factory=list, description='学生原话片段，最多 3 条')
    risk_dimensions: list[str] = Field(default_factory=list, description='风险维度枚举')
    report_dimensions: list[str] = Field(default_factory=list, description='周报用中文风险维度：学业压力/孤独感/文化冲突/睡眠食欲异常/绝望感/人际困扰')
    protective_factors: list[str] = Field(default_factory=list, description='保护因素')
    need_human: Optional[bool] = Field(None, description='是否需要真人介入')
    suggested_action: Optional[str] = Field(None, max_length=50, description='建议动作')
    source: Optional[str] = Field(None, max_length=20, description='记录来源：对话')
    parse_ok: Optional[bool] = Field(None, description='Dify 解析节点是否成功解析模型 JSON')

    @field_validator('emotion_tag')
    @classmethod
    def _check_emotion_tag(cls, value):
        # 模型偶发输出枚举外的标签：清空后由后端回退，不因模型输出变成 4xx
        return value if value in EMOTION_TAG_CHOICES else None

    @field_validator('risk_level')
    @classmethod
    def _check_risk_level(cls, value):
        return value if value in RISK_LEVEL_CHOICES else None

    @field_validator('emotion_score', mode='before')
    @classmethod
    def _coerce_score(cls, value):
        if value is None or isinstance(value, bool):
            return None
        try:
            score = int(float(str(value).strip()))
        except (TypeError, ValueError):
            return None
        return max(0, min(100, score))

    @field_validator('risk_evidence', 'risk_dimensions', 'protective_factors', mode='before')
    @classmethod
    def _coerce_str_list(cls, value):
        # 模型可能给字符串或非法类型，统一成字符串列表并限量，避免脏数据入库
        if value is None:
            return []
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, (list, tuple)):
            return []
        return [str(item).strip()[:200] for item in value if str(item).strip()][:5]

    @field_validator('report_dimensions', mode='before')
    @classmethod
    def _coerce_and_filter_report_dims(cls, value):
        # 先统一成字符串列表，再白名单过滤（中文周报维度枚举），非法值丢弃不报错
        if value is None:
            return []
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, (list, tuple)):
            return []
        cleaned = [str(item).strip() for item in value if str(item).strip()]
        return [item for item in cleaned if item in REPORT_DIM_CHOICES][:6]


class FeedbackReq(StudentBaseReq):
    summary: Optional[str] = Field(None, max_length=255, description='工单摘要，缺省由后端提炼首句')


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
