from datetime import datetime
from pydantic import BaseModel, Field
from app.schemas.user import UserResponse

class CommentBase(BaseModel):
    content: str = Field(..., min_length=1, max_length=1000)

class CommentCreate(CommentBase):
    pass

class CommentResponse(CommentBase):
    id: int
    report_id: int
    user_id: int
    created_at: datetime
    user: UserResponse | None = None

    class Config:
        from_attributes = True
