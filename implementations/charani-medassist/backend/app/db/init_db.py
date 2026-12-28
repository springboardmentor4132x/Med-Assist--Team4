"""
Run once to create all tables and seed the admin user and symptom catalogue.
"""
from app.db.base import engine, Base, SessionLocal
import app.models  # import all models so Base knows about them
from app.core.config import settings
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.services.symptom_service import seed_symptoms


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Seed admin
        if not db.query(User).filter(User.email == settings.FIRST_ADMIN_EMAIL).first():
            admin = User(
                email=settings.FIRST_ADMIN_EMAIL,
                full_name="System Administrator",
                hashed_password=hash_password(settings.FIRST_ADMIN_PASSWORD),
                role=UserRole.admin,
                is_active=True,
            )
            db.add(admin)
            db.commit()
            print(f"Admin created: {settings.FIRST_ADMIN_EMAIL}")
        else:
            print("Admin already exists")

        # Seed symptoms
        seed_symptoms(db)
        print("Symptoms seeded")
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully")
