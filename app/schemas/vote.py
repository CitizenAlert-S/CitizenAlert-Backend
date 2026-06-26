from datetime import datetime
from pydantic import BaseModel

class VoteResponse(BaseModel):
    id: int
    report_id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True
