"""Calls the reports service and returns JSON data or a CSV download."""
from datetime import date
from typing import Literal

from fastapi import Response
from sqlalchemy.orm import Session

from api.reports import reports_csv, reports_service
from api.reports.reports_schemas import AssignmentsRow, AttendanceRow, NotesRow, WeeklyReport
from core import http_errors
from db.models import User

Format = Literal["json", "csv"]


def weekly(db: Session, user: User, week_start: date | None, fmt: Format) -> WeeklyReport | Response:
    report = reports_service.weekly_report(db, user, week_start)
    if fmt == "csv":
        return _download(reports_csv.weekly_csv(report), f"weekly-report-{report.week_start}")
    return report


def attendance(db: Session, user: User, fmt: Format) -> list[AttendanceRow] | Response:
    rows = reports_service.attendance_report(db, user)
    return _download(reports_csv.attendance_csv(rows), "attendance-report") if fmt == "csv" else rows


def assignments(
    db: Session, user: User, subject_id: str | None, fmt: Format
) -> list[AssignmentsRow] | Response:
    rows = http_errors.run(lambda: reports_service.assignments_report(db, user, subject_id))
    return _download(reports_csv.assignments_csv(rows), "assignments-report") if fmt == "csv" else rows


def notes(db: Session, user: User, subject_id: str | None, fmt: Format) -> list[NotesRow] | Response:
    rows = http_errors.run(lambda: reports_service.notes_report(db, user, subject_id))
    return _download(reports_csv.notes_csv(rows, user.time_zone), "notes-report") if fmt == "csv" else rows


def _download(text: str, name: str) -> Response:
    headers = {"Content-Disposition": f'attachment; filename="{name}.csv"'}
    return Response(text, media_type="text/csv; charset=utf-8", headers=headers)
