"""Main router: every feature's routes are included here under /api/v1 (ADR-025, ADR-030)."""
from fastapi import APIRouter

from api.assignments.assignments_route import assignments_router
from api.attendance.attendance_route import attendance_router
from api.auth.auth_route import auth_router
from api.dashboard.dashboard_route import dashboard_router
from api.gamification.gamification_route import gamification_router
from api.notes.notes_route import notes_router
from api.planner.planner_route import planner_router
from api.reports.reports_route import reports_router
from api.subjects.subjects_route import subjects_router
from api.subjects.timetable_route import timetable_router

api_router = APIRouter(prefix="/api/v1")


@api_router.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


# Feature routers are added below, one line each, for example:
# api_router.include_router(subjects_router)
api_router.include_router(auth_router)
api_router.include_router(subjects_router)
api_router.include_router(assignments_router)
api_router.include_router(timetable_router)
api_router.include_router(attendance_router)
api_router.include_router(gamification_router)
api_router.include_router(dashboard_router)
api_router.include_router(planner_router)
api_router.include_router(notes_router)
api_router.include_router(reports_router)
