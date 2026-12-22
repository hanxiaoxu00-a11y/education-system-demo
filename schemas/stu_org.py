# ==================================================================
# schemas/stu_org.py — 学生与组织契约
# ==================================================================
# 用途：定义成绩、请假、工单和日报接口的数据结构。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 查询条件、分页响应
# 工作原理：
#   1. 按业务区分查询、新增和处理操作。
#   2. 声明结果、详情和分页列表的响应字段。
# ==================================================================

from datetime import datetime
from pydantic import BaseModel

class ScoreQuery(BaseModel):
    student_id: int | None = None
    student_name: str | None = None
    course_name: str | None = None
    semester: str | None = None
    min_score: float | None = None
    max_score: float | None = None
    offset: int = 0
    limit: int = 20

class ScoreCreate(BaseModel):
    student_id: int
    course_name: str
    score: float
    semester: str | None = None

class ScoreUpdate(BaseModel):
    student_id: int | None = None
    course_name: str | None = None
    score: float | None = None
    semester: str | None = None

class ScoreOut(BaseModel):
    id: int
    student_id: int
    student_name: str | None = None
    course_name: str
    score: float
    semester: str | None = None
    create_time: datetime | None = None

class ScorePageOut(BaseModel):
    total: int
    offset: int
    limit: int
    data: list[ScoreOut]

class ScoreResultOut(BaseModel):
    code: int = 0
    msg: str = "ok"
    id: int

class LeaveCreate(BaseModel):
    student_id: int
    start_time: datetime
    end_time: datetime
    reason: str | None = None
    approver_id: int | None = None

class LeaveApprove(BaseModel):
    approver_id: int
    action: str         # "已通过" / "已驳回"

class LeaveOut(BaseModel):
    id: int
    student_id: int
    service_type: str
    start_time: datetime | None = None
    end_time: datetime | None = None
    reason: str | None = None
    status: str
    approver_id: int | None = None
    model_config = {"from_attributes": True}

class LeavePageOut(BaseModel):
    count: int
    data: list[LeaveOut]

class LeaveResultOut(BaseModel):
    code: int = 0
    msg: str = "ok"
    id: int

class TicketCreate(BaseModel):
    student_id: int
    content: str
    detail: str | None = None

class TicketStatusUpdate(BaseModel):
    status: str                        # 待处理 / 处理中 / 已解决
    operator: str | None = None
    note: str | None = None
    solution: str | None = None

class TicketOut(BaseModel):
    id: int
    student_id: int
    content: str
    detail: str | None = None
    status: str
    solution: str | None = None
    is_notified: int
    create_time: datetime | None = None
    update_time: datetime | None = None
    model_config = {"from_attributes": True}

class TicketPageOut(BaseModel):
    count: int
    data: list[TicketOut]

class TicketHistoryOut(BaseModel):
    ticket_id: int
    history: list[dict]

class TicketResultOut(BaseModel):
    code: int = 0
    msg: str = "ok"
    id: int
from datetime import date, datetime
from pydantic import BaseModel

class DailyCreate(BaseModel):
    real_name: str
    dept_name: str | None = None
    report_date: date
    content: str

class DailyOut(BaseModel):
    id: int
    employee_id: int
    real_name: str | None = None
    report_date: date
    content: str
    create_time: datetime | None = None
    model_config = {"from_attributes": True}

class DailyResultOut(BaseModel):
    code: int = 0
    msg: str = "ok"
    id: int | None = None

class DailyListOut(BaseModel):
    msg: str
    count: int
    data: list[DailyOut]
