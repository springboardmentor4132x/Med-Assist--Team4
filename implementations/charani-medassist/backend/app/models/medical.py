from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.db.base import Base


class MedicalRecord(Base):
    __tablename__ = "medical_records"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    diagnosis = Column(String(500), nullable=False)
    medications = Column(Text, nullable=True)
    allergies = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    visit_date = Column(String(20), nullable=True)
    doctor_name = Column(String(255), nullable=True)
    record_type = Column(String(100), nullable=True, default="general")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    patient = relationship("User", back_populates="medical_records")


class AccessPermission(Base):
    __tablename__ = "access_permissions"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    granted_at = Column(DateTime(timezone=True), server_default=func.now())
    is_active = Column(Integer, default=1)

    patient = relationship("User", foreign_keys=[patient_id], back_populates="granted_access")
    doctor = relationship("User", foreign_keys=[doctor_id], back_populates="received_access")
