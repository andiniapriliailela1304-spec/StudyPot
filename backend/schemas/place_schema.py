
from pydantic import BaseModel, Field, model_validator
from typing import Optional


class StudyPlaceCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=150)
    address: str = Field(..., min_length=1)
    district: Optional[str] = None
    category: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    facilities: Optional[str] = None
    access_type: str = "public"
    total_seats: int = Field(default=0, ge=0)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    phone: Optional[str] = None
    website: Optional[str] = None


class StudyPlaceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=3, max_length=150)
    address: Optional[str] = Field(default=None, min_length=1)
    district: Optional[str] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=50)
    description: Optional[str] = None
    facilities: Optional[str] = None
    access_type: Optional[str] = None
    total_seats: Optional[int] = Field(default=None, ge=0)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    verification_status: Optional[str] = Field(
        default=None,
        pattern="^(unverified|verified|rejected)$",
    )
    is_active: Optional[bool] = None

    @model_validator(mode="after")
    def reject_nulls_for_required_columns(self):
        required_fields = {
            "name",
            "address",
            "category",
            "access_type",
            "total_seats",
            "verification_status",
            "is_active",
        }
        for field_name in required_fields.intersection(self.model_fields_set):
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} tidak boleh null")
        return self


class StudyPlaceResponse(BaseModel):
    id: int
    name: str
    address: str
    district: Optional[str] = None
    category: str
    description: Optional[str] = None
    facilities: Optional[str] = None
    access_type: str
    total_seats: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    verification_status: str
    is_active: bool

    model_config = {
        "from_attributes": True
    }
