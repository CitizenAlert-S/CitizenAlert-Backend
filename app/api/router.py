from fastapi import APIRouter
from app.api.endpoints import auth, reports, notifications, statistics

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["authentification"])
api_router.include_router(reports.router, prefix="/reports", tags=["signalements"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(statistics.router, prefix="/statistics", tags=["statistiques"])
