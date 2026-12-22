from pydantic import BaseModel
from datetime import datetime


class AuditLogResponse(BaseModel):
    id: int
    user_id: int | None
    activity: str
    description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}