import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging, logger
from app.db.session import SessionLocal, engine

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    setup_logging()
    logger.info("Starting up CitizenAlert API...")
    
    # Ensure upload directory exists
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    
    # Seed initial Admin user if not exists
    await seed_initial_admin()
    
    yield
    
    # Shutdown actions
    logger.info("Shutting down CitizenAlert API...")
    await engine.dispose()

async def seed_initial_admin():
    from app.models.user import User
    from app.core.security import get_password_hash
    from sqlalchemy import select
    
    async with SessionLocal() as session:
        result = await session.execute(
            select(User).where(User.email == settings.FIRST_SUPERUSER_EMAIL)
        )
        admin = result.scalar_one_or_none()
        if not admin:
            logger.info(f"Seeding default superuser: {settings.FIRST_SUPERUSER_EMAIL}")
            admin_user = User(
                name="Admin Citoyen",
                email=settings.FIRST_SUPERUSER_EMAIL,
                password_hash=get_password_hash(settings.FIRST_SUPERUSER_PASSWORD),
                role="admin",
            )
            session.add(admin_user)
            await session.commit()
            logger.info("Superuser seeded successfully")
        else:
            logger.info("Superuser already exists, skipping seed")

# Ensure upload directory exists before mounting static files
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Set CORS middleware
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin).rstrip("/") for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Serve static uploads
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Include the core V1 API Router
app.include_router(api_router, prefix=settings.API_V1_STR)

# Register custom exception handlers
register_exception_handlers(app)

@app.get("/")
async def health_check():
    return {
        "status": "healthy",
        "project": settings.PROJECT_NAME,
        "version": "1.0.0",
        "documentation": "/docs"
    }
