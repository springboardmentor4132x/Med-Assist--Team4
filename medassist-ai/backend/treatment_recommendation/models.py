import uuid
from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

J = JSON().with_variant(JSONB(), "postgresql")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class RecommendationKnowledgeBase(Base):
    """Curated, non-prescriptive preliminary health guidance backed by public-health references."""

    __tablename__ = "recommendation_knowledge_base"
    __table_args__ = (
        Index("ix_rkb_condition_type", "condition_name", "recommendation_type"),
    )

    recommendation_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    condition_name: Mapped[str] = mapped_column(String(120), index=True)
    recommendation_type: Mapped[str] = mapped_column(String(30), index=True)  # healthcare | preventive_care | lifestyle | follow_up
    lifestyle_category: Mapped[str | None] = mapped_column(String(30), nullable=True)  # diet | physical_activity | sleep | wellness
    recommendation_text: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class RecommendationBundle(Base):
    """Persisted Module 5 output for a specific Risk Assessment (Module 6 ready)."""

    __tablename__ = "recommendation_bundles"
    __table_args__ = (
        UniqueConstraint("user_id", "risk_assessment_id", name="uq_rec_bundle_user_risk"),
        Index("ix_rec_bundle_user_created", "user_id", "generated_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    symptom_assessment_id: Mapped[str] = mapped_column(String(64), index=True)
    risk_assessment_id: Mapped[str] = mapped_column(
        ForeignKey("risk_assessments.assessment_id", ondelete="CASCADE"), index=True
    )
    primary_condition: Mapped[str | None] = mapped_column(String(120), nullable=True)
    condition_group: Mapped[str] = mapped_column(String(60))
    prediction_uncertain: Mapped[bool] = mapped_column(Boolean, default=True)
    uncertainty_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    emergency_priority: Mapped[bool] = mapped_column(Boolean, default=False)
    risk_category: Mapped[str] = mapped_column(String(15))
    structured_recommendations: Mapped[dict] = mapped_column(J)
    engine_version: Mapped[str] = mapped_column(String(20), default="m5-1.0.0")
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class UserRecommendation(Base):
    """Relational audit link between user, assessment, and individual knowledge-base items."""

    __tablename__ = "user_recommendations"
    __table_args__ = (
        Index("ix_user_rec_user_assessment", "user_id", "assessment_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    assessment_id: Mapped[str] = mapped_column(
        ForeignKey("risk_assessments.assessment_id", ondelete="CASCADE"), index=True
    )
    bundle_id: Mapped[str] = mapped_column(
        ForeignKey("recommendation_bundles.id", ondelete="CASCADE"), index=True
    )
    recommendation_id: Mapped[int] = mapped_column(
        ForeignKey("recommendation_knowledge_base.recommendation_id", ondelete="CASCADE"), index=True
    )
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)