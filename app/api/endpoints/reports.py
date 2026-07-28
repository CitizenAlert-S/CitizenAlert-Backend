from fastapi import APIRouter, BackgroundTasks, Depends, status, Form, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from app.api import deps
from app.db.session import get_db
from app.schemas.report import ReportResponse, ReportCreate, ReportUpdate
from app.schemas.comment import CommentCreate, CommentResponse
from app.models.user import User
from app.services.report import ReportService
from app.utils.uploads import save_uploaded_file

router = APIRouter()

@router.get("", response_model=list[ReportResponse])
async def list_reports(
    category: str | None = None,
    status: str | None = None,
    created_by: int | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(deps.get_current_user)
):
    """
    List and filter reports with optional JWT credentials to determine if the user has supported them.
    """
    report_service = ReportService(db)
    user_id = current_user.id if current_user else None
    return await report_service.list_reports(
        category=category, status=status, created_by=created_by, requesting_user_id=user_id
    )

@router.post("", response_model=ReportResponse, status_code=201)
async def create_report(
    background_tasks: BackgroundTasks,
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    address: str = Form(...),
    images: list[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Create a new report with multi-image upload support.
    """
    report_service = ReportService(db, background_tasks)
    
    # Save uploaded files
    image_urls = []
    if images:
        for img in images:
            # Check if file has actually been uploaded
            if img.filename:
                url = save_uploaded_file(img)
                image_urls.append(url)
                
    report_in = ReportCreate(
        title=title,
        description=description,
        category=category,
        latitude=latitude,
        longitude=longitude,
        address=address
    )
    
    report = await report_service.create_report(report_in, current_user.id, image_urls)
    
    # Fetch details to calculate vote/comments count properly
    return await report_service.get_report_details(report.id, current_user.id)

@router.get("/{id}", response_model=ReportResponse)
async def get_report(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(deps.get_current_user)
):
    """
    Get detailed report including comments count, upvotes, and images.
    """
    report_service = ReportService(db)
    user_id = current_user.id if current_user else None
    return await report_service.get_report_details(id, requesting_user_id=user_id)

@router.put("/{id}", response_model=ReportResponse)
async def update_report(
    id: int,
    report_in: ReportUpdate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Update a report. Citizens can edit their own drafts; Staff (Moderators/Admins) can update status.
    """
    report_service = ReportService(db, background_tasks)
    updated = await report_service.update_report(id, report_in, current_user)
    return await report_service.get_report_details(updated.id, current_user.id)

@router.delete("/{id}", status_code=204)
async def delete_report(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Delete a report. Owner or Staff only.
    """
    report_service = ReportService(db)
    await report_service.delete_report(id, current_user)
    return

@router.post("/{id}/vote")
async def toggle_vote(
    id: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Toggle upvote/support for a report.
    """
    report_service = ReportService(db, background_tasks)
    return await report_service.toggle_vote(id, current_user.id)

@router.get("/{id}/comments", response_model=list[CommentResponse])
async def get_comments(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get all comments for a report.
    """
    report_service = ReportService(db)
    return await report_service.get_comments(id)

@router.post("/{id}/comments", response_model=CommentResponse, status_code=201)
async def add_comment(
    id: int,
    comment_in: CommentCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Add a comment to a report.
    """
    report_service = ReportService(db, background_tasks)
    return await report_service.add_comment(id, current_user.id, comment_in)
