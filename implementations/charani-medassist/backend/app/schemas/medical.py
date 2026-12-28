from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class MedicalRecordCreate(BaseModel):
    diagnosis: str
    medications: Optional[str] = None
    allergies: Optional[str] = None
    notes: Optional[str] = None
    visit_date: Optional[str] = None
    doctor_name: Optional[str] = None
    record_type: Optional[str] = "general"


class MedicalRecordUpdate(BaseModel):
    diagnosis: Optional[str] = None
    medications: Optional[str] = None
    allergies: Optional[str] = None
    notes: Optional[str] = None
    visit_date: Optional[str] = None
    doctor_name: Optional[str] = None
    record_type: Optional[str] = None


class MedicalRecordOut(BaseModel):
    id: int
    patient_id: int
    diagnosis: str
    medications: Optional[str] = None
    allergies: Optional[str] = None
    notes: Optional[str] = None
    visit_date: Optional[str] = None
    doctor_name: Optional[str] = None
    record_type: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AccessGrantRequest(BaseModel):
    doctor_id: int


class AccessPermissionOut(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    granted_at: datetime
    is_active: int

    model_config = {"from_attributes": True}
