from datetime import datetime, timezone
from sqlalchemy import ForeignKey, UniqueConstraint, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base

class Vote(Base):
    __tablename__ = "votes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    report: Mapped["Report"] = relationship("Report", back_populates="votes")
    user: Mapped["User"] = relationship("User", back_populates="votes")

    # Enforce one vote per user per report
    __table_args__ = (
        UniqueConstraint("report_id", "user_id", name="uq_report_user_vote"),
    )
