"""任务数据模型"""

import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    SUCCESS = "success"
    FAILED = "failed"


class TicketTask(BaseModel):
    """抢票任务"""

    task_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str
    from_station: str
    to_station: str
    train_date: str
    train_numbers: list[str] = Field(default_factory=list)
    seat_types: list[str] = Field(default_factory=list)
    passengers: list[str] = Field(default_factory=list)
    candidate_enabled: bool = False
    status: TaskStatus = TaskStatus.PENDING
    query_count: int = 0
    last_query_time: str = ""
    message: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def to_response(self) -> dict:
        return {
            "task_id": self.task_id,
            "name": self.name,
            "status": self.status.value,
            "from_station": self.from_station,
            "to_station": self.to_station,
            "train_date": self.train_date,
            "train_numbers": self.train_numbers,
            "seat_types": self.seat_types,
            "passengers": self.passengers,
            "candidate_enabled": self.candidate_enabled,
            "query_count": self.query_count,
            "last_query_time": self.last_query_time,
            "message": self.message,
            "created_at": self.created_at,
        }
