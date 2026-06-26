from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.core import security
from app.core.exceptions import UnauthorizedException, ForbiddenException
from app.db.session import get_db
from app.models.user import User
from app.repositories.user import UserRepository

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"/api/v1/auth/login-form" # We'll provide a standard token endpoint for Swagger compliance
)

async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token: str = Depends(reusable_oauth2)
) -> User:
    user_id_str = security.verify_token(token)
    if not user_id_str:
        raise UnauthorizedException("Could not validate credentials")
    
    try:
        user_id = int(user_id_str)
    except ValueError:
        raise UnauthorizedException("Invalid token payload")
        
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise UnauthorizedException("User not found")
    return user

class RoleChecker:
    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in self.allowed_roles:
            raise ForbiddenException("The user does not have enough privileges")
        return current_user

# Predefined role dependency checkers
require_citizen = RoleChecker(["citizen", "moderator", "admin"])
require_moderator = RoleChecker(["moderator", "admin"])
require_admin = RoleChecker(["admin"])
