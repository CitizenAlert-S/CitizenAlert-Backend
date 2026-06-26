from typing import Sequence
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.notification import Notification

class NotificationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, notification_id: int) -> Notification | None:
        result = await self.db.execute(
            select(Notification).where(Notification.id == notification_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: int, unread_only: bool = False) -> Sequence[Notification]:
        query = select(Notification).where(Notification.user_id == user_id).order_by(Notification.created_at.desc())
        if unread_only:
            query = query.where(Notification.read == False)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def create(self, user_id: int, title: str, message: str) -> Notification:
        notification = Notification(user_id=user_id, title=title, message=message)
        self.db.add(notification)
        await self.db.flush()
        return notification

    async def mark_as_read(self, notification_id: int) -> Notification | None:
        notification = await self.get_by_id(notification_id)
        if notification:
            notification.read = True
            self.db.add(notification)
            await self.db.flush()
        return notification

    async def mark_all_as_read(self, user_id: int) -> int:
        result = await self.db.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.read == False)
            .values(read=True)
        )
        return result.rowcount
