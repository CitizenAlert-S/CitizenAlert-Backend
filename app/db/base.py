# Import all models so Alembic autogenerates migrations correctly
from app.models.base import Base  # noqa
from app.models.user import User  # noqa
from app.models.report import Report  # noqa
from app.models.image import Image  # noqa
from app.models.comment import Comment  # noqa
from app.models.vote import Vote  # noqa
from app.models.notification import Notification  # noqa
