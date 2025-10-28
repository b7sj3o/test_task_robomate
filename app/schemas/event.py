from datetime import datetime
from typing import Any
import uuid
from pydantic import BaseModel


# ! Кожна подія має event_id (UUID), occurred_at (ISO-8601), user_id, event_type (рядок), properties (json-об’єкт).
class EventSchema(BaseModel):
    event_id: uuid.UUID
    occurred_at: datetime
    user_id: int
    event_type: str
    properties: dict[str, Any]
