import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from . import models  # noqa: F401  (registers Module 1 & 2 tables)
from .config import ADMIN_EMAIL, ADMIN_NAME, ADMIN_PASSWORD, CORS_ORIGINS
from .database import Base, SessionLocal, engine
from .models import User
from .routers import access, admin, auth, history, symptoms, users
from .security import hash_password
from risk_assessment import models as risk_models  # noqa: F401  (registers risk_assessments table)
from risk_assessment.router import prediction_router, router as risk_router  # Module 3 & 4
from treatment_recommendation import models as rec_models  # noqa: F401  (registers Module 5 tables)
from treatment_recommendation.knowledge_base import ensure_seeded
from treatment_recommendation.router import router as recommendation_router  # Module 5 (/api/recommendations)
from health_reports import models as report_models  # noqa: F401  (registers health_reports table)
from health_reports.router import router as health_reports_router  # Module 6 (/api/health-reports)
from analytics import models as analytics_models  # noqa: F401  (registers api_performance_logs table)
from analytics.middleware import PerformanceLoggingMiddleware
from analytics.router import router as analytics_router  # Module 7 (/api/analytics)

log = logging.getLogger("medassist")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # creates all tables on first run
    with SessionLocal() as db:
        if not db.execute(select(User.id).where(User.email == ADMIN_EMAIL.lower())).first():
            db.add(
                User(
                    full_name=ADMIN_NAME,
                    email=ADMIN_EMAIL.lower(),
                    hashed_password=hash_password(ADMIN_PASSWORD),
                    age=30,
                    gender="other",
                    role="admin",
                )
            )
            db.commit()
            log.warning("Default admin created: %s", ADMIN_EMAIL)
        ensure_seeded(db)
    yield


app = FastAPI(title="MedAssist AI", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(PerformanceLoggingMiddleware)

for r in (auth.router, users.router, history.router, access.router, admin.router, symptoms.router):
    app.include_router(r)
app.include_router(risk_router, prefix="/api")
app.include_router(prediction_router, prefix="/api")
app.include_router(recommendation_router)
app.include_router(health_reports_router)
app.include_router(analytics_router)


@app.get("/api/health", tags=["System"])
def health():
    return {"status": "ok"}