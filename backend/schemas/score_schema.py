from pydantic import BaseModel, Field

class PlaceScoreCreate(BaseModel):
    place_id: int = Field(..., gt=0)
    criteria_id: int = Field(..., gt=0)
    score: float = Field(..., ge=1, le=5)


class PlaceScoreResponse(BaseModel):
    id: int
    place_id: int
    criteria_id: int
    score: float

    model_config = {
        "from_attributes": True
    }
