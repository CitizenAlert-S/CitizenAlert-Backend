from typing import Sequence
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.comment import Comment
from app.schemas.comment import CommentCreate

class CommentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, comment_id: int) -> Comment | None:
        result = await self.db.execute(select(Comment).where(Comment.id == comment_id))
        return result.scalar_one_or_none()

    async def get_by_report_id(self, report_id: int) -> Sequence[Comment]:
        result = await self.db.execute(
            select(Comment)
            .where(Comment.report_id == report_id)
            .options(selectinload(Comment.user))
            .order_by(Comment.created_at)
        )
        return result.scalars().all()

    async def create(self, report_id: int, user_id: int, comment_in: CommentCreate) -> Comment:
        comment = Comment(
            report_id=report_id,
            user_id=user_id,
            content=comment_in.content,
        )
        self.db.add(comment)
        await self.db.flush()
        # Refresh to load user
        result = await self.db.execute(
            select(Comment)
            .where(Comment.id == comment.id)
            .options(selectinload(Comment.user))
        )
        return result.scalar_one()

    async def delete(self, comment_id: int) -> bool:
        result = await self.db.execute(delete(Comment).where(Comment.id == comment_id))
        return result.rowcount > 0
