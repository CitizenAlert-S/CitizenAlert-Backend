from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api import deps
from app.db.session import get_db
from app.schemas.notification import NotificationResponse
from app.models.user import User
from app.repositories.notification import NotificationRepository

router = APIRouter()

@router.get("", response_model=list[NotificationResponse])
async def list_notifications(
    unread_only: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Get in-app notifications for the logged in user.
    """
    repo = NotificationRepository(db)
    return await repo.get_by_user_id(current_user.id, unread_only=unread_only)

@router.put("/{id}/read", response_model=NotificationResponse)
async def mark_as_read(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Mark a notification as read.
    """
    repo = NotificationRepository(db)
    notification = await repo.get_by_id(id)
    if not notification or notification.user_id != current_user.id:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Notification not found")
        
    return await repo.mark_as_read(id)

@router.post("/read-all")
async def read_all(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Mark all unread notifications as read.
    """
    repo = NotificationRepository(db)
    count = await repo.mark_all_as_read(current_user.id)
    return {"message": "Success", "marked_count": count}
