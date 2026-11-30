import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OutcodeBase(BaseModel):
    outcode: str
    region: Optional[str] = None
    min_psf: Optional[int] = None
    priority: bool = True
    notes: Optional[str] = None
    active: bool = True


class OutcodeCreate(OutcodeBase):
    pass


class OutcodeUpdate(BaseModel):
    region: Optional[str] = None
    min_psf: Optional[int] = None
    priority: Optional[bool] = None
    notes: Optional[str] = None
    active: Optional[bool] = None


class OutcodeOut(OutcodeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


class SourceBase(BaseModel):
    name: str
    type: str  # portal | auction | receiver
    category: Optional[str] = None
    priority: int = 3
    url_or_search: Optional[str] = None
    active: bool = True
    notes: Optional[str] = None
    region_filter: Optional[str] = None


class SourceCreate(SourceBase):
    pass


class SourceUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[int] = None
    url_or_search: Optional[str] = None
    active: Optional[bool] = None
    notes: Optional[str] = None
    region_filter: Optional[str] = None


class SourceOut(SourceBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


class SeenBase(BaseModel):
    listing_id: Optional[str] = None
    url: str
    address: Optional[str] = None
    postcode: Optional[str] = None
    source_id: Optional[int] = None
    source_name: Optional[str] = None
    status: str = "seen"
    last_price: Optional[str] = None
    notes: Optional[str] = None
    scout_name: Optional[str] = None


class SeenCreate(SeenBase):
    pass


class SeenUpdate(BaseModel):
    status: Optional[str] = None
    last_price: Optional[str] = None
    notes: Optional[str] = None
    address: Optional[str] = None
    postcode: Optional[str] = None
    last_seen: Optional[datetime] = None


class SeenOut(SeenBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_seen: datetime
    last_seen: datetime
    created_at: datetime
    updated_at: datetime


class CandidateBase(BaseModel):
    seen_listing_id: int
    property_type: str | None = Field(None, max_length=50)
    status: str = Field("new", max_length=50)
    scout_name: str | None = Field(None, max_length=100)
    notes: str | None = None


class CandidateCreate(CandidateBase):
    pass


class CandidateUpdate(BaseModel):
    status: str | None = Field(None, max_length=50)
    property_type: str | None = Field(None, max_length=50)
    notes: str | None = None

    @field_validator("status")
    @classmethod
    def status_not_null(cls, v: str | None) -> str:
        # Omitting status is fine; an explicit null would violate the NOT NULL column.
        if v is None:
            raise ValueError("status cannot be null")
        return v


class AnalysisWrite(BaseModel):
    analysis: dict[str, Any]
    analysis_summary: str | None = None
    analyst_name: str | None = Field(None, max_length=100)


class CandidateOut(CandidateBase):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    analysis: dict[str, Any] | None
    analysis_summary: str | None
    analyst_name: str | None
    analysed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    listing: SeenOut
