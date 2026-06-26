from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.report import Report
from app.models.user import User

class StatisticsService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_global_statistics(self) -> dict:
        # Total reports count
        total_reports_res = await self.db.execute(select(func.count(Report.id)))
        total_reports = total_reports_res.scalar_one()

        # Group by status
        status_res = await self.db.execute(
            select(Report.status, func.count(Report.id)).group_by(Report.status)
        )
        status_counts = {status: count for status, count in status_res.all()}

        # Group by category
        category_res = await self.db.execute(
            select(Report.category, func.count(Report.id)).group_by(Report.category)
        )
        category_counts = {category: count for category, count in category_res.all()}

        # Total users count
        total_users_res = await self.db.execute(select(func.count(User.id)))
        total_users = total_users_res.scalar_one()

        # Solved vs total
        resolved_count = status_counts.get("Résolu", 0)
        resolution_rate = (resolved_count / total_reports * 100) if total_reports > 0 else 0.0

        return {
            "total_reports": total_reports,
            "total_users": total_users,
            "status_distribution": status_counts,
            "category_distribution": category_counts,
            "resolution_rate": round(resolution_rate, 2),
        }
