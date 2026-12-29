"""Health check endpoint verifying API and PostgreSQL connectivity."""

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import check_database_connection, get_db

router = APIRouter()


@router.get("/health", summary="Check backend and database health")
def health_check(db: Session = Depends(get_db)):
    db_ok = check_database_connection(db)
    payload = {
        "status": "ok" if db_ok else "degraded",
        "app": settings.app_name,
        "environment": settings.app_env,
        "database": "connected" if db_ok else "unreachable",
        "phase": "v1.0-all-engines",
    }
    code = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload)
