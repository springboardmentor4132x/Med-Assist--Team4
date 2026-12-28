from fastapi import APIRouter
from app.api.v1.endpoints import auth, users, medical, symptoms, prediction, risk, reports, analytics

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(medical.router)
api_router.include_router(symptoms.router)
api_router.include_router(prediction.router)
api_router.include_router(risk.router)
api_router.include_router(reports.router)
api_router.include_router(analytics.router)
