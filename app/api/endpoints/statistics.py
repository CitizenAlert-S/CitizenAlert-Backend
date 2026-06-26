from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.api import deps
from app.db.session import get_db
from app.services.statistics import StatisticsService
from app.models.user import User

router = APIRouter()

@router.get("")
async def get_statistics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.require_moderator)
):
    """
    Get aggregate system statistics. Restricted to staff members (moderator or admin).
    """
    stats_service = StatisticsService(db)
    return await stats_service.get_global_statistics()
