from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List
from app.db.base import get_db
from app.schemas.medical import MedicalRecordCreate, MedicalRecordUpdate, MedicalRecordOut, AccessGrantRequest, AccessPermissionOut
from app.services import medical_service
from app.core.deps import get_current_user, require_doctor_or_admin
from app.models.user import User, UserRole
from app.schemas.user import UserOut

router = APIRouter(prefix="/medical", tags=["Medical History"])


@router.post("/records", response_model=MedicalRecordOut, status_code=201)
def add_record(data: MedicalRecordCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return medical_service.create_record(db, current_user.id, data)


@router.get("/records", response_model=List[MedicalRecordOut])
def list_records(skip: int = 0, limit: int = 20, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return medical_service.get_records(db, current_user.id, skip, limit)


@router.get("/records/{record_id}", response_model=MedicalRecordOut)
def get_record(record_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return medical_service.get_record(db, record_id, current_user.id)


@router.put("/records/{record_id}", response_model=MedicalRecordOut)
def update_record(record_id: int, data: MedicalRecordUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return medical_service.update_record(db, record_id, current_user.id, data)


@router.delete("/records/{record_id}", status_code=204)
def delete_record(record_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    medical_service.delete_record(db, record_id, current_user.id)


# Doctor access to patient records
@router.get("/patients/{patient_id}/records", response_model=List[MedicalRecordOut])
def get_patient_records(patient_id: int, skip: int = 0, limit: int = 20, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role == UserRole.patient and current_user.id != patient_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access denied")
    if current_user.role == UserRole.doctor:
        if not medical_service.has_access(db, patient_id, current_user.id):
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="You do not have access to this patient's records")
    return medical_service.get_records(db, patient_id, skip, limit)


# Access control endpoints
@router.post("/access/grant", response_model=AccessPermissionOut, status_code=201)
def grant_access(data: AccessGrantRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return medical_service.grant_access(db, current_user.id, data.doctor_id)


@router.delete("/access/revoke/{doctor_id}", status_code=204)
def revoke_access(doctor_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    medical_service.revoke_access(db, current_user.id, doctor_id)


@router.get("/access/list", response_model=List[AccessPermissionOut])
def list_my_access(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return medical_service.list_access(db, current_user.id)


@router.get("/access/my-patients", response_model=List[UserOut])
def accessible_patients(current_user: User = Depends(require_doctor_or_admin), db: Session = Depends(get_db)):
    return medical_service.list_accessible_patients(db, current_user.id)
