from typing import Sequence
from sqlalchemy import select, delete, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.report import Report
from app.models.image import Image
from app.schemas.report import ReportCreate, ReportUpdate

class ReportRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, report_id: int) -> Report | None:
        result = await self.db.execute(
            select(Report)
            .where(Report.id == report_id)
            .options(
                selectinload(Report.creator),
                selectinload(Report.images),
                selectinload(Report.comments),
                selectinload(Report.votes)
            )
        )
        return result.scalar_one_or_none()

    async def create(self, report_in: ReportCreate, created_by_id: int) -> Report:
        report = Report(
            title=report_in.title,
            description=report_in.description,
            category=report_in.category,
            latitude=report_in.latitude,
            longitude=report_in.longitude,
            address=report_in.address,
            created_by=created_by_id,
        )
        self.db.add(report)
        await self.db.flush()
        return report

    async def add_image(self, report_id: int, image_url: str) -> Image:
        image = Image(report_id=report_id, image_url=image_url)
        self.db.add(image)
        await self.db.flush()
        return image

    async def get_multi(
        self,
        category: str | None = None,
        status: str | None = None,
        created_by: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Report]:
        query = select(Report).options(
            selectinload(Report.creator),
            selectinload(Report.images),
            selectinload(Report.comments),
            selectinload(Report.votes)
        ).order_by(desc(Report.created_at))

        if category:
            query = query.where(Report.category == category)
        if status:
            query = query.where(Report.status == status)
        if created_by:
            query = query.where(Report.created_by == created_by)

        result = await self.db.execute(query.offset(skip).limit(limit))
        return result.scalars().all()

    async def update(self, report: Report, report_in: ReportUpdate) -> Report:
        update_data = report_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(report, field, value)
        self.db.add(report)
        await self.db.flush()
        return report

    async def delete(self, report_id: int) -> bool:
        result = await self.db.execute(delete(Report).where(Report.id == report_id))
        return result.rowcount > 0
