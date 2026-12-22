from pydantic import BaseModel, Field
from datetime import datetime
from pydantic import ConfigDict

class CheckinCreate(BaseModel):
    qr_token: str = Field(min_length=1, max_length=255)

class CheckinResponse(BaseModel):
    id: int
    user_id: int
    seat_id: int
    checkin_time: datetime
    expires_at: datetime
    status: str

    model_config = ConfigDict(from_attributes=True)

class CheckinCheckoutResponse(BaseModel):
    id: int
    user_id: int
    seat_id: int
    checkin_time: datetime
    expires_at: datetime
    checkout_time: datetime
    status: str

    model_config = ConfigDict(from_attributes=True)

class CheckinExtensionResponse(BaseModel):
    id: int
    user_id: int
    seat_id: int
    checkin_time: datetime
    expires_at: datetime
    status: str

    model_config = ConfigDict(from_attributes=True)