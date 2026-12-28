from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, func, Boolean
from sqlalchemy.orm import relationship
from app.db.base import Base


class Symptom(Base):
    __tablename__ = "symptoms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    severity_weight = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SymptomAssessment(Base):
    __tablename__ = "symptom_assessments"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    symptoms_reported = Column(Text, nullable=False)   # JSON string of symptom IDs/names
    assessment_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    patient = relationship("User", back_populates="assessments")
    prediction = relationship("DiseasePrediction", back_populates="assessment", uselist=False)
    risk_assessment = relationship("RiskAssessment", back_populates="assessment", uselist=False)
