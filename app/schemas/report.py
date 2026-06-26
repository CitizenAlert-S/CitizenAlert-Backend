from datetime import datetime
from pydantic import BaseModel, Field
from app.schemas.user import UserResponse

class ReportImageResponse(BaseModel):
    id: int
    report_id: int
    image_url: str

    class Config:
        from_attributes = True

class ReportBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=10, max_length=2000)
    category: str = Field(..., min_length=2, max_length=100)
    latitude: float
    longitude: float
    address: str = Field(..., min_length=2, max_length=500)

    # Let's fix description syntax above if there was any mapping issue. It is simple str.

class ReportCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=10, max_length=2000)
    category: str = Field(..., min_length=2, max_length=100)
    latitude: float
    longitude: float
    address: str = Field(..., min_length=2, max_length=500)

class ReportUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    category: str | None = None
    status: str | None = None  # Signalé, En cours, Assigné, Résolu, Fermé
    latitude: float | None = None
    longitude: float | None = None
    address: str | None = None

class ReportResponse(BaseModel):
    id: int
    title: str
    description: str
    category: str
    status: str
    latitude: float
    longitude: float
    address: str
    created_by: int
    created_at: datetime
    updated_at: datetime
    
    creator: UserResponse | None = None
    images: list[ReportImageResponse] = []
    
    # Custom fields for stats/upvotes that we'll calculate
    vote_count: int = 0
    comment_count: int = 0
    has_voted: bool = False  # True if the requesting user has voted

    class Config:
        from_attributes = True
