from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from app.api import deps
from app.db.session import get_db
from app.schemas.user import UserCreate, UserLogin, UserResponse
from app.schemas.token import Token
from app.services.auth import AuthService
from app.models.user import User

router = APIRouter()

@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new citizen or administrator.
    """
    auth_service = AuthService(db)
    return await auth_service.register(user_in)

@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """
    Standard JSON login returning JWT access token.
    """
    auth_service = AuthService(db)
    return await auth_service.authenticate(credentials)

@router.post("/login-form", response_model=Token)
async def login_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    Swagger-compliant OAuth2 form login.
    """
    auth_service = AuthService(db)
    credentials = UserLogin(email=form_data.username, password=form_data.password)
    return await auth_service.authenticate(credentials)

@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(deps.get_current_user)
):
    """
    Get current logged in user profile.
    """
    return current_user
