from sqlalchemy import Column, Integer, String, Float, Text, Boolean, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.db.base import Base


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("symptom_assessments.id"), nullable=True)
    risk_score = Column(Float, nullable=False)
    severity = Column(String(50), nullable=False)   # low / moderate / high / critical
    risk_factors = Column(Text, nullable=True)       # JSON string
    explanations = Column(Text, nullable=True)       # JSON string
    is_emergency = Column(Boolean, default=False)
    emergency_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    patient = relationship("User", back_populates="risk_assessments")
    assessment = relationship("SymptomAssessment", back_populates="risk_assessment")
    recommendation = relationship("TreatmentRecommendation", back_populates="risk_assessment", uselist=False)


class TreatmentRecommendation(Base):
    __tablename__ = "treatment_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    risk_assessment_id = Column(Integer, ForeignKey("risk_assessments.id"), nullable=False, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    recommendations = Column(Text, nullable=False)   # JSON list
    lifestyle_tips = Column(Text, nullable=True)     # JSON list
    warnings = Column(Text, nullable=True)           # JSON list
    general_guidance = Column(Text, nullable=True)
    disclaimer = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    risk_assessment = relationship("RiskAssessment", back_populates="recommendation")
