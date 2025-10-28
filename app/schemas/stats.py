from datetime import datetime
from pydantic import BaseModel


class DAUStatsSchema(BaseModel):
    date: datetime
    dau: int


class TopEventsStatsSchema(BaseModel):
    event_type: str
    count: int

class RetentionStatsSchema(BaseModel):
    day: int
    date: str
    retained_users: int
    retention_rate: float