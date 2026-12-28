from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.db.base import get_db
from app.schemas.user import UserOut, UserUpdate, UserRoleUpdate, UserStatusUpdate
from app.services.user_service import update_profile, get_all_users, set_user_role, set_user_status, get_admin_stats
from app.core.deps import get_current_user, require_admin
from app.models.user import User

router = APIRouter(prefix="/users", tags=["Users"])


@router.put("/me", response_model=UserOut)
def update_my_profile(data: UserUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return update_profile(db, current_user, data)


@router.get("/doctors", response_model=List[UserOut])
def list_doctors(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Any authenticated user can list doctors — needed for access-grant UI."""
    from app.models.user import UserRole
    return db.query(User).filter(User.role == UserRole.doctor, User.is_active == True).all()


@router.get("/", response_model=List[UserOut])
def list_users(skip: int = 0, limit: int = 100, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    return get_all_users(db, skip, limit)


@router.put("/{user_id}/role", response_model=UserOut)
def change_role(user_id: int, data: UserRoleUpdate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    return set_user_role(db, user_id, data.role)


@router.put("/{user_id}/status", response_model=UserOut)
def change_status(user_id: int, data: UserStatusUpdate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    return set_user_status(db, user_id, data.is_active)


@router.get("/admin/stats")
def admin_stats(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return get_admin_stats(db)
