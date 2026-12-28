from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from app.core.config import settings
from app.api.v1.router import api_router
import logging

logger = logging.getLogger(__name__)

# Warn loudly if default secret key is in use
if settings.SECRET_KEY == "change-this-secret-key-in-production":
    logger.warning(
        "⚠️  SECURITY WARNING: Using default SECRET_KEY. "
        "Set a strong random SECRET_KEY in your .env file before deploying."
    )

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered healthcare management platform — portfolio project",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(OperationalError)
async def db_connection_error_handler(request: Request, exc: OperationalError):
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Database unavailable. Please ensure PostgreSQL is running and DATABASE_URL is configured correctly.",
            "type": "database_error",
        },
    )


app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/", tags=["Health"])
def root():
    return {"message": "MedAssist AI API is running", "version": "1.0.0", "docs": "/docs"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}
