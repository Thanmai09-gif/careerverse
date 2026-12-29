"""API v1 router aggregator covering all 4 intelligent CareerVerse engines."""

from fastapi import APIRouter

from app.api.v1 import admin, auth, career, competencies, health, industry, learning, students

api_v1_router = APIRouter()
api_v1_router.include_router(health.router, tags=["Health"])
api_v1_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_v1_router.include_router(students.router, prefix="/students", tags=["Students"])
api_v1_router.include_router(
    career.router, prefix="/career", tags=["Engine 1: Career Intelligence"]
)
api_v1_router.include_router(
    competencies.router, prefix="/competencies", tags=["Engine 2: Competency & Skill Gaps"]
)
api_v1_router.include_router(
    learning.router, prefix="/learning", tags=["Engine 3: Adaptive AI Learning"]
)
api_v1_router.include_router(
    industry.router, prefix="/industry", tags=["Engine 4: Industry Matching"]
)
api_v1_router.include_router(admin.router, prefix="/admin", tags=["Admin Analytics"])
