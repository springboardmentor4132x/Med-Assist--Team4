import uuid
from datetime import datetime, timezone
from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

J = JSON().with_variant(JSONB(), "postgresql")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class HealthReport(Base):
    """Persisted structured Health Report snapshot combining Modules 1-5."""

    __tablename__ = "health_reports"
    __table_args__ = (
        UniqueConstraint("user_id", "risk_assessment_id", name="uq_hr_user_risk_assessment"),
        Index("ix_hr_user_created", "user_id", "created_at"),
    )

    report_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    symptom_assessment_id: Mapped[str] = mapped_column(String(64), index=True)
    risk_assessment_id: Mapped[str] = mapped_column(
        ForeignKey("risk_assessments.assessment_id", ondelete="CASCADE"), index=True
    )
    recommendation_bundle_id: Mapped[str | None] = mapped_column(
        ForeignKey("recommendation_bundles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    report_snapshot: Mapped[dict] = mapped_column(J)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)