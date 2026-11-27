from datetime import datetime

from pydantic import BaseModel

# ==========================成绩模块=======================
# ---------- 查询条件（GET 参数） ----------
class ScoreQuery(BaseModel):
    student_id: int | None = None
    student_name: str | None = None
    course_name: str | None = None
    semester: str | None = None
    min_score: float | None = None
    max_score: float | None = None
    offset: int = 0
    limit: int = 20


# ---------- 录入 / 修改 ----------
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


# ---------- 响应体：一个就够 ----------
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

# =======================请假模块========================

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


# =====================投诉模块=================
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

# =======================日报======================
from datetime import date, datetime
from pydantic import BaseModel


# ---------- 写日报 ----------
class DailyCreate(BaseModel):
    real_name: str
    dept_name: str | None = None
    report_date: date
    content: str


# ---------- 响应 ----------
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

