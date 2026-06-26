from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.vote import Vote

class VoteRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_user_and_report(self, user_id: int, report_id: int) -> Vote | None:
        result = await self.db.execute(
            select(Vote).where(Vote.user_id == user_id, Vote.report_id == report_id)
        )
        return result.scalar_one_or_none()

    async def create(self, user_id: int, report_id: int) -> Vote:
        vote = Vote(user_id=user_id, report_id=report_id)
        self.db.add(vote)
        await self.db.flush()
        return vote

    async def delete(self, user_id: int, report_id: int) -> bool:
        result = await self.db.execute(
            delete(Vote).where(Vote.user_id == user_id, Vote.report_id == report_id)
        )
        return result.rowcount > 0
