from datetime import datetime, timezone
from sqlalchemy import String, Float, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base

class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(String(2000), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False) # e.g. "Route dégradée", "Éclairage public", etc.
    status: Mapped[str] = mapped_column(String(50), default="Signalé", nullable=False) # "Signalé", "En cours", "Assigné", "Résolu", "Fermé"
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    creator: Mapped["User"] = relationship("User", back_populates="reports")
    images: Mapped[list["Image"]] = relationship("Image", back_populates="report", cascade="all, delete-orphan", lazy="selectin")
    comments: Mapped[list["Comment"]] = relationship("Comment", back_populates="report", cascade="all, delete-orphan", lazy="selectin")
    votes: Mapped[list["Vote"]] = relationship("Vote", back_populates="report", cascade="all, delete-orphan", lazy="selectin")
