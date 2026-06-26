from datetime import timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from app.core import security
from app.core.exceptions import CitizenAlertException, UnauthorizedException
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate, UserLogin
from app.schemas.token import Token

class AuthService:
    def __init__(self, db: AsyncSession):
        self.user_repo = UserRepository(db)

    async def register(self, user_in: UserCreate) -> any:
        # Check if email exists
        existing_user = await self.user_repo.get_by_email(user_in.email)
        if existing_user:
            raise CitizenAlertException("A user with this email already exists.")
        
        # Hash password
        password_hash = security.get_password_hash(user_in.password)
        
        # Decide role (first user can be admin, or we check database size.
        # Alternatively, default is "citizen" and custom admin account can be seeded).
        # We will make sure if it matches FIRST_SUPERUSER_EMAIL it is created as admin.
        from app.core.config import settings
        role = "citizen"
        if user_in.email.lower() == settings.FIRST_SUPERUSER_EMAIL.lower():
            role = "admin"
            
        user = await self.user_repo.create(user_in, password_hash, role)
        return user

    async def authenticate(self, credentials: UserLogin) -> Token:
        user = await self.user_repo.get_by_email(credentials.email)
        if not user or not security.verify_password(credentials.password, user.password_hash):
            raise UnauthorizedException("Incorrect email or password")
        
        access_token = security.create_access_token(subject=user.id)
        return Token(access_token=access_token, token_type="bearer")
