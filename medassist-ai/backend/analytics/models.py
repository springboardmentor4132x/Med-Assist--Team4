from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class ApiPerformanceLog(Base):
    """Stores per-request API timing and error status for Module 7 system monitoring."""

    __tablename__ = "api_performance_logs"
    __table_args__ = (
        Index("ix_apl_created_at", "created_at"),
        Index("ix_apl_path_created", "path", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    method: Mapped[str] = mapped_column(String(10))
    path: Mapped[str] = mapped_column(String(255))
    status_code: Mapped[int] = mapped_column(Integer)
    duration_ms: Mapped[float] = mapped_column(Float)
    is_error: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
