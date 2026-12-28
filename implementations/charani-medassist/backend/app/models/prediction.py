from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.db.base import Base


class DiseasePrediction(Base):
    __tablename__ = "disease_predictions"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("symptom_assessments.id"), nullable=False, index=True)
    predicted_disease = Column(String(255), nullable=False)
    confidence_score = Column(Float, nullable=True)
    all_probabilities = Column(Text, nullable=True)  # JSON string
    model_version = Column(String(50), default="1.0")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    assessment = relationship("SymptomAssessment", back_populates="prediction")
