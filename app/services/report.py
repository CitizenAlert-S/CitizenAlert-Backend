from typing import Sequence
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import NotFoundException, ForbiddenException
from app.repositories.report import ReportRepository
from app.repositories.vote import VoteRepository
from app.repositories.comment import CommentRepository
from app.repositories.notification import NotificationRepository
from app.schemas.report import ReportCreate, ReportUpdate, ReportResponse
from app.schemas.comment import CommentCreate, CommentResponse
from app.models import Report, User, Comment
from app.tasks.tasks import process_report_ai_task, send_notification_task

class ReportService:
    def __init__(self, db: AsyncSession, background_tasks: BackgroundTasks | None = None):
        self.db = db
        self.background_tasks = background_tasks
        self.report_repo = ReportRepository(db)
        self.vote_repo = VoteRepository(db)
        self.comment_repo = CommentRepository(db)
        self.notification_repo = NotificationRepository(db)

    def _schedule(self, func, *args) -> None:
        """Schedule a fire-and-forget background job if a BackgroundTasks instance is available."""
        if self.background_tasks is not None:
            self.background_tasks.add_task(func, *args)

    async def create_report(self, report_in: ReportCreate, user_id: int, image_urls: list[str] = None) -> Report:
        # Create core report
        report = await self.report_repo.create(report_in, user_id)
        
        # Add images if present
        if image_urls:
            for url in image_urls:
                await self.report_repo.add_image(report.id, url)
        
        # Trigger async AI processing task (Category check & Duplicate check)
        self._schedule(process_report_ai_task, report.id)

        # Notify the author that their report was registered
        self._schedule(
            send_notification_task,
            user_id,
            "✅ Signalement Enregistré",
            f"Votre signalement '{report.title}' a été créé avec succès et est en attente de traitement."
        )

        return report

    async def get_report_details(self, report_id: int, requesting_user_id: int | None = None) -> ReportResponse:
        report = await self.report_repo.get_by_id(report_id)
        if not report:
            raise NotFoundException("Report not found")
        
        # Calculate extra properties
        vote_count = len(report.votes)
        comment_count = len(report.comments)
        
        has_voted = False
        if requesting_user_id:
            vote = await self.vote_repo.get_by_user_and_report(requesting_user_id, report_id)
            has_voted = vote is not None

        # Build schema response
        response = ReportResponse.model_validate(report)
        response.vote_count = vote_count
        response.comment_count = comment_count
        response.has_voted = has_voted
        return response

    async def list_reports(
        self,
        category: str | None = None,
        status: str | None = None,
        created_by: int | None = None,
        requesting_user_id: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[ReportResponse]:
        reports = await self.report_repo.get_multi(
            category=category, status=status, created_by=created_by, skip=skip, limit=limit
        )
        
        responses = []
        for r in reports:
            vote_count = len(r.votes)
            comment_count = len(r.comments)
            has_voted = False
            if requesting_user_id:
                vote = next((v for v in r.votes if v.user_id == requesting_user_id), None)
                has_voted = vote is not None
            
            response = ReportResponse.model_validate(r)
            response.vote_count = vote_count
            response.comment_count = comment_count
            response.has_voted = has_voted
            responses.append(response)
            
        return responses

    async def update_report(self, report_id: int, report_in: ReportUpdate, user: User) -> Report:
        report = await self.report_repo.get_by_id(report_id)
        if not report:
            raise NotFoundException("Report not found")
        
        # RBAC Check: Only admins or moderators can change status or category of other users' reports
        # Citizen can edit their own report details if status is still 'Signalé'
        is_staff = user.role in ["admin", "moderator"]
        is_owner = report.created_by == user.id
        
        if not is_staff and not is_owner:
            raise ForbiddenException("You cannot modify this report")
            
        if report_in.status and not is_staff:
            raise ForbiddenException("Only staff can update status")

        old_status = report.status
        updated_report = await self.report_repo.update(report, report_in)
        
        # Notify user on status update
        if report_in.status and old_status != report_in.status:
            self._schedule(
                send_notification_task,
                report.created_by,
                "🔔 Statut mis à jour",
                f"Le statut de votre signalement '{report.title}' est passé de '{old_status}' à '{report_in.status}'."
            )
            
        return updated_report

    async def delete_report(self, report_id: int, user: User) -> bool:
        report = await self.report_repo.get_by_id(report_id)
        if not report:
            raise NotFoundException("Report not found")
            
        is_staff = user.role in ["admin", "moderator"]
        is_owner = report.created_by == user.id
        
        if not is_staff and not is_owner:
            raise ForbiddenException("You cannot delete this report")
            
        return await self.report_repo.delete(report_id)

    async def toggle_vote(self, report_id: int, user_id: int) -> dict:
        report = await self.report_repo.get_by_id(report_id)
        if not report:
            raise NotFoundException("Report not found")
            
        existing_vote = await self.vote_repo.get_by_user_and_report(user_id, report_id)
        if existing_vote:
            await self.vote_repo.delete(user_id, report_id)
            action = "removed"
        else:
            await self.vote_repo.create(user_id, report_id)
            action = "added"
            # Notify report owner
            if report.created_by != user_id:
                self._schedule(
                    send_notification_task,
                    report.created_by,
                    "❤️ Nouveau soutien !",
                    f"Un citoyen a soutenu votre signalement '{report.title}'."
                )
            
        return {"action": action, "report_id": report_id}

    async def add_comment(self, report_id: int, user_id: int, comment_in: CommentCreate) -> Comment:
        report = await self.report_repo.get_by_id(report_id)
        if not report:
            raise NotFoundException("Report not found")
            
        comment = await self.comment_repo.create(report_id, user_id, comment_in)
        
        # Notify report owner of new comment
        if report.created_by != user_id:
            self._schedule(
                send_notification_task,
                report.created_by,
                "💬 Nouveau commentaire",
                f"Un citoyen a commenté votre signalement '{report.title}'."
            )
            
        return comment

    async def get_comments(self, report_id: int) -> Sequence[Comment]:
        report = await self.report_repo.get_by_id(report_id)
        if not report:
            raise NotFoundException("Report not found")
        return await self.comment_repo.get_by_report_id(report_id)
