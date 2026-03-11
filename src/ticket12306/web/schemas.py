"""请求/响应数据模型"""

from pydantic import BaseModel, Field


# ===== 通用响应 =====
class ApiResponse(BaseModel):
    success: bool = True
    message: str = ""
    data: dict | list | None = None


# ===== 登录 =====
class QrCreateResponse(BaseModel):
    uuid: str
    image: str  # base64 图片


class QrCheckRequest(BaseModel):
    uuid: str


class QrCheckResponse(BaseModel):
    status: str  # waiting/scanned/confirmed/expired
    message: str = ""


# ===== 查票 =====
class QueryTicketRequest(BaseModel):
    train_date: str = Field(..., description="出发日期 YYYY-MM-DD")
    from_station: str = Field(..., description="出发站名称")
    to_station: str = Field(..., description="到达站名称")


class SeatInfo(BaseModel):
    name: str
    count: str


class TrainInfoResponse(BaseModel):
    train_code: str
    from_station: str
    to_station: str
    depart_time: str
    arrive_time: str
    duration: str
    can_buy: bool
    seats: dict[str, str]


# ===== 任务 =====
class TaskCreateRequest(BaseModel):
    name: str = Field(..., description="任务名称")
    from_station: str
    to_station: str
    train_date: str
    train_numbers: list[str] = Field(default_factory=list, description="目标车次，空=不限")
    seat_types: list[str] = Field(default_factory=list, description="座位类型优先级")
    passengers: list[str] = Field(default_factory=list, description="乘客姓名")
    candidate_enabled: bool = Field(default=False, description="是否开启候补")


class TaskStatusResponse(BaseModel):
    task_id: str
    name: str
    status: str  # pending/running/paused/success/failed
    from_station: str
    to_station: str
    train_date: str
    train_numbers: list[str]
    seat_types: list[str]
    query_count: int = 0
    last_query_time: str = ""
    message: str = ""


# ===== 系统状态 =====
class SystemStatusResponse(BaseModel):
    logged_in: bool
    active_tasks: int
    total_queries: int
    uptime: str
