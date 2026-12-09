import uuid
from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from .host import Base

J = JSON().with_variant(JSONB(), "postgresql")


class RiskAssessment(Base):
    """Append-only history: rows are never updated or overwritten."""
    __tablename__ = "risk_assessments"
    __table_args__ = (
        CheckConstraint("risk_score IS NULL OR (risk_score BETWEEN 0 AND 100)", name="ck_ra_score"),
        CheckConstraint("risk_category IN ('LOW','MODERATE','HIGH','CRITICAL','UNKNOWN')", name="ck_ra_category"),
        CheckConstraint("severity_level IN ('MILD','MODERATE','SEVERE','UNKNOWN')", name="ck_ra_severity"),
        CheckConstraint("prediction_status IN ('available','unavailable','invalid','mismatched')", name="ck_ra_pred"),
        CheckConstraint("assessment_status IN ('complete','incomplete')", name="ck_ra_status"),
        UniqueConstraint("user_id", "input_fingerprint", name="uq_ra_user_fingerprint"),
        Index("ix_ra_user_created", "user_id", "created_at"),
    )
    assessment_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[int] = mapped_column(Integer)  # INTEGRATION: ForeignKey("users.id")
    symptom_assessment_id: Mapped[str] = mapped_column(String(64))  # INTEGRATION: FK to the Symptom Analysis table
    prediction_reference_id: Mapped[str | None] = mapped_column(String(64))
    severity_level: Mapped[str] = mapped_column(String(10))
    risk_score: Mapped[int | None] = mapped_column(Integer)
    risk_category: Mapped[str] = mapped_column(String(10))
    emergency_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    emergency_reasons: Mapped[list] = mapped_column(J, default=list)
    risk_factors: Mapped[dict] = mapped_column(J)           # {"contributing": [...], "unavailable": [...]}
    explanation: Mapped[str] = mapped_column(Text)
    guidance: Mapped[list] = mapped_column(J)
    prediction_status: Mapped[str] = mapped_column(String(12))
    prediction_summary: Mapped[dict | None] = mapped_column(J)
    assessment_status: Mapped[str] = mapped_column(String(12))
    methodology_version: Mapped[str] = mapped_column(String(20))
    input_fingerprint: Mapped[str] = mapped_column(String(64))  # identical inputs -> same row (duplicate protection)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
