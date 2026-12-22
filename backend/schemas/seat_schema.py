from pydantic import BaseModel, Field


class SeatCreate(BaseModel):
    place_id: int = Field(..., gt=0)
    seat_number: str = Field(..., min_length=1, max_length=30)


class SeatUpdate(BaseModel):
    seat_number: str = Field(..., min_length=1, max_length=30)


class SeatResponse(BaseModel):
    id: int
    place_id: int
    seat_number: str
    status: str

    model_config = {
        "from_attributes": True
    }
