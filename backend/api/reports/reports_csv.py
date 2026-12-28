"""The reports as CSV tables. Pure functions: no database, no HTTP."""
import csv
import io

from api.reports.reports_schemas import AssignmentsRow, AttendanceRow, NotesRow, WeeklyReport
from utils.dates import today_in


def weekly_csv(report: WeeklyReport) -> str:
    rows = [
        [s.subject_name, s.minutes_completed, s.sessions_completed, s.sessions_planned] for s in report.subjects
    ]
    percent = "" if report.assignments_completed_percent is None else report.assignments_completed_percent
    return _csv(
        [
            ["Week", f"{report.week_start} to {report.week_end}"],
            [],
            ["Subject", "Minutes completed", "Sessions completed", "Sessions planned"],
            *rows,
            [],
            ["Assignments due", "Assignments completed", "Completed %"],
            [report.assignments_due, report.assignments_completed, percent],
        ]
    )


def attendance_csv(rows: list[AttendanceRow]) -> str:
    header = ["Subject", "Classes held", "Classes attended", "Attendance %", "Status"]
    return _csv(
        [header, *([r.subject_name, r.held, r.attended, _blank(r.percentage), r.status] for r in rows)]
    )


def assignments_csv(rows: list[AssignmentsRow]) -> str:
    header = ["Subject", "Pending", "Completed", "Overdue"]
    return _csv([header, *([r.subject_name, r.pending, r.completed, r.overdue] for r in rows)])


def notes_csv(rows: list[NotesRow], time_zone: str) -> str:
    header = ["Subject", "Title", "Uploaded on", "Summary (first 200 characters)", "Best quiz score"]
    return _csv(
        [
            header,
            *(
                [
                    r.subject_name,
                    r.title,
                    today_in(time_zone, r.uploaded_at),
                    _blank(r.summary_start),
                    "" if r.best_score is None else f"{r.best_score} out of {r.best_total}",
                ]
                for r in rows
            ),
        ]
    )


def _blank(value):
    return "" if value is None else value


def _csv(rows: list[list]) -> str:
    out = io.StringIO()
    csv.writer(out).writerows([[_safe(cell) for cell in row] for row in rows])
    return "\ufeff" + out.getvalue()  # the mark tells Excel the file is UTF-8


def _safe(cell):
    """Text starting with = + - or @ would run as a formula in a spreadsheet; an apostrophe stops that."""
    if isinstance(cell, str) and cell.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + cell
    return cell
