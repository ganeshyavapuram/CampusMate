# Dashboard and reminders — test cases

- **Feature folder:** `dashboard`
- **Automated tests:** back end `backend/tests/api/dashboard/`; front end `frontend/campusmate-web/src/app/features/dashboard/`
- **Last updated:** 2026-12-28

Each case is one acceptance criterion from a user story. Fill in **Actual result** and **Status** each time the case is run; see [../README.md](../README.md).

## Stories covered

- [US-008 — View daily dashboard](../../docs/specs/what/user-stories/US-008-view-daily-dashboard.md)
- [US-009 — Get a daily AI study suggestion](../../docs/specs/what/user-stories/US-009-get-a-daily-ai-study-suggestion.md)
- [US-029 — See in-app deadline reminders](../../docs/specs/what/user-stories/US-029-see-in-app-deadline-reminders.md)

## Test cases

| ID | Story | Level | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| TC-DASH-01 | US-008 | System | The dashboard shows five sections: today's classes, pending assignments sorted by due date, upcoming exams, attendance percentage per subject, and XP with current streak. | Seen in the browser. | Pass |
| TC-DASH-02 | US-008 | System | Pending assignments due today or tomorrow are visually highlighted (US-027). | Seen in the browser: "Due soon" label. | Pass |
| TC-DASH-03 | US-008 | System | Subjects below or at risk of falling below the attendance threshold show a warning label (US-033). | Seen in the browser: "At risk" label. | Pass |
| TC-DASH-04 | US-008 | System | A section with no data shows a short explanation and a link to the screen where that data is added. | Seen in the browser with a new account. | Pass |
| TC-DASH-05 | US-008 | System | The dashboard shows only the signed-in student's data. | test_data_isolation.py: a second student sees nothing of the first. | Pass |
| TC-DASH-06 | US-009 | System | The dashboard shows a one-sentence suggestion that names at least one of the student's subjects or assignments. | Seen in the browser with simulated AI replies; a reply that named no subject of the student was refused. test_suggestion.py checks both. | Pass |
| TC-DASH-07 | US-009 | Integration | Reloading the dashboard on the same day (in the student's time zone) shows the same suggestion and makes no new AI request. | test_suggestion.py: same text and no second AI request. | Pass |
| TC-DASH-08 | US-009 | System | The first dashboard load on the next day shows a newly generated suggestion. | test_suggestion.py: a new one the next day. | Pass |
| TC-DASH-09 | US-009 | System | If the AI service fails, a fixed fallback message is shown instead, no error page appears, and generation is retried on the next load. | Seen in the browser and test_suggestion.py: a fixed message, nothing saved, and a new try at the next load. | Pass |
| TC-DASH-10 | US-029 | System | A notification indicator in the header shows the number of pending assignments that are due soon or overdue. | Seen in the browser: the bell shows 2. | Pass |
| TC-DASH-11 | US-029 | System | Opening it lists those assignments, each linking to its detail. | reminder-bell.component.spec.ts: lists them, each with a link. | Pass |
| TC-DASH-12 | US-029 | System | The count updates as soon as an assignment is completed. | reminder-bell.component.spec.ts: changes as soon as one is completed. | Pass |
| TC-DASH-13 | US-029 | System | No emails or push notifications are sent. | Checked in the code: there is no email or push code or library. | Pass |

## Run log

| Date | Build or commit | Run by | Cases run | Passed | Failed | Notes |
|---|---|---|---|---|---|---|
| 2026-12-28 | feature/all-tickets | Claude Code, for the team | 13 | 13 | 0 | 0 blocked. Sign-in and AI replies were simulated |
