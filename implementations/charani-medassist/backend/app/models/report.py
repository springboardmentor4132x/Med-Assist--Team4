from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, func, LargeBinary
from sqlalchemy.orm import relationship
from app.db.base import Base


class HealthReport(Base):
    __tablename__ = "health_reports"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    summary = Column(Text, nullable=True)
    report_data = Column(Text, nullable=True)   # JSON snapshot
    pdf_data = Column(LargeBinary, nullable=True)
    generated_at = Column(DateTime(timezone=True), server_default=func.now())

    patient = relationship("User", back_populates="reports")
