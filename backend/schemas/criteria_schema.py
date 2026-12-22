from pydantic import BaseModel, Field


class CriteriaCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    weight: float = Field(gt=0, le=1)
    type: str = Field(pattern="^(benefit|cost)$")


class CriteriaUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    weight: float | None = Field(default=None, gt=0, le=1)
    type: str | None = Field(default=None, pattern="^(benefit|cost)$")


class CriteriaResponse(BaseModel):
    id: int
    name: str
    weight: float
    type: str

    model_config = {"from_attributes": True}
