from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models.medical import MedicalRecord, AccessPermission
from app.models.user import User, UserRole
from app.schemas.medical import MedicalRecordCreate, MedicalRecordUpdate


def create_record(db: Session, patient_id: int, data: MedicalRecordCreate) -> MedicalRecord:
    record = MedicalRecord(patient_id=patient_id, **data.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_records(db: Session, patient_id: int, skip: int = 0, limit: int = 20):
    return (
        db.query(MedicalRecord)
        .filter(MedicalRecord.patient_id == patient_id)
        .order_by(MedicalRecord.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_record(db: Session, record_id: int, patient_id: int) -> MedicalRecord:
    record = db.query(MedicalRecord).filter(
        MedicalRecord.id == record_id,
        MedicalRecord.patient_id == patient_id,
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


def update_record(db: Session, record_id: int, patient_id: int, data: MedicalRecordUpdate) -> MedicalRecord:
    record = get_record(db, record_id, patient_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(record, field, value)
    db.commit()
    db.refresh(record)
    return record


def delete_record(db: Session, record_id: int, patient_id: int) -> None:
    record = get_record(db, record_id, patient_id)
    db.delete(record)
    db.commit()


# Access control
def grant_access(db: Session, patient_id: int, doctor_id: int) -> AccessPermission:
    doctor = db.query(User).filter(User.id == doctor_id).first()
    if not doctor or doctor.role not in (UserRole.doctor, UserRole.admin):
        raise HTTPException(status_code=400, detail="Target user is not a doctor or admin")
    existing = db.query(AccessPermission).filter(
        AccessPermission.patient_id == patient_id,
        AccessPermission.doctor_id == doctor_id,
        AccessPermission.is_active == 1,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Access already granted")
    perm = AccessPermission(patient_id=patient_id, doctor_id=doctor_id, is_active=1)
    db.add(perm)
    db.commit()
    db.refresh(perm)
    return perm


def revoke_access(db: Session, patient_id: int, doctor_id: int) -> None:
    perm = db.query(AccessPermission).filter(
        AccessPermission.patient_id == patient_id,
        AccessPermission.doctor_id == doctor_id,
        AccessPermission.is_active == 1,
    ).first()
    if not perm:
        raise HTTPException(status_code=404, detail="Permission not found")
    perm.is_active = 0
    db.commit()


def list_access(db: Session, patient_id: int):
    return db.query(AccessPermission).filter(
        AccessPermission.patient_id == patient_id,
        AccessPermission.is_active == 1,
    ).all()


def has_access(db: Session, patient_id: int, doctor_id: int) -> bool:
    perm = db.query(AccessPermission).filter(
        AccessPermission.patient_id == patient_id,
        AccessPermission.doctor_id == doctor_id,
        AccessPermission.is_active == 1,
    ).first()
    return perm is not None


def list_accessible_patients(db: Session, doctor_id: int):
    perms = db.query(AccessPermission).filter(
        AccessPermission.doctor_id == doctor_id,
        AccessPermission.is_active == 1,
    ).all()
    return [db.query(User).filter(User.id == p.patient_id).first() for p in perms]
