# Subjects and timetable — test cases

- **Feature folder:** `subjects`
- **Automated tests:** back end `backend/tests/api/subjects/`; front end `frontend/campusmate-web/src/app/features/subjects/`
- **Last updated:** 2026-12-28

Each case is one acceptance criterion from a user story. Fill in **Actual result** and **Status** each time the case is run; see [../README.md](../README.md).

## Stories covered

- [US-004 — Complete first-time setup](../../docs/specs/what/user-stories/US-004-complete-first-time-setup.md)
- [US-005 — Manage subjects](../../docs/specs/what/user-stories/US-005-manage-subjects.md)
- [US-006 — Set exam dates and weak subjects](../../docs/specs/what/user-stories/US-006-set-exam-dates-and-weak-subjects.md)
- [US-007 — Enter weekly class timetable](../../docs/specs/what/user-stories/US-007-enter-weekly-class-timetable.md)

## Test cases

| ID | Story | Level | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| TC-SUBJ-01 | US-004 | System | A signed-in student with zero subjects is shown the setup screen instead of the dashboard. | Seen in the browser with two new accounts. | Pass |
| TC-SUBJ-02 | US-004 | System | Setup collects at least one subject name, an optional exam date and weak-subject flag per subject, and daily study hours. | Seen in the browser. | Pass |
| TC-SUBJ-03 | US-004 | System | The student's time zone is detected from the browser and saved without asking. | Seen in the browser and setup.page.spec.ts: the time zone is saved without a question. | Pass |
| TC-SUBJ-04 | US-004 | System | The "Finish" button stays disabled until at least one subject has a name. | Seen in the browser: disabled until a name is typed. | Pass |
| TC-SUBJ-05 | US-004 | System | After finishing, the dashboard lists the subjects entered, and setup is not shown again while the student has at least one subject. | Seen in the browser: the dashboard opened with the new subject. | Pass |
| TC-SUBJ-06 | US-005 | System | The student can add a subject with a name of 1 to 100 characters. | test_subjects.py: 1 and 100 characters are accepted, 0 and 101 are not. | Pass |
| TC-SUBJ-07 | US-005 | System | Adding a second subject with the same name (ignoring case) is rejected with a message. | test_subjects.py: refused with a message, ignoring case. | Pass |
| TC-SUBJ-08 | US-005 | System | The student can rename a subject, and the new name appears everywhere it is used. | Renamed through the API of the running app: the new name came back for the dashboard, assignments, timetable, attendance, planner, notes and all reports. | Pass |
| TC-SUBJ-09 | US-005 | System | Deleting a subject shows a confirmation that states how many assignments, notes, study sessions and attendance records will also be removed. | Seen in the browser: "1 assignment, 1 note, 11 study sessions and 1 attendance record". | Pass |
| TC-SUBJ-10 | US-005 | System | After confirming, the subject and all those records are gone, and none of them appear on any screen or report. | test_subjects.py: none of the records remain; other subjects keep theirs. | Pass |
| TC-SUBJ-11 | US-006 | System | The student can set, change and clear an exam date for each subject. | test_subjects.py: set, changed and cleared. | Pass |
| TC-SUBJ-12 | US-006 | System | An exam date before today is rejected with a message. | test_subjects.py and subjects.page.spec.ts: refused with a message. | Pass |
| TC-SUBJ-13 | US-006 | System | The student can toggle a subject's weak flag, and weak subjects show a visible "Weak" label in the subject list and planner form. | Seen in the browser: the "Weak" label shows in the subject list and planner form; test_subjects.py changes the flag. | Pass |
| TC-SUBJ-14 | US-006 | System | The dashboard's "Upcoming exams" section lists subjects with an exam in the next 30 days, soonest first, with the number of days remaining. | test_dashboard.py: soonest first, past exams left out. Seen in the browser: "in 9 days". | Pass |
| TC-SUBJ-15 | US-007 | System | The student can add a class slot with a subject, weekday, start time and end time. | Seen in the browser. | Pass |
| TC-SUBJ-16 | US-007 | System | A slot whose end time is not after its start time is rejected with a message. | test_timetable.py: refused with a message. | Pass |
| TC-SUBJ-17 | US-007 | System | A slot overlapping another slot on the same weekday is rejected with a message naming the conflicting class. | test_timetable.py: refused, naming the other class. | Pass |
| TC-SUBJ-18 | US-007 | System | The student can edit and delete slots. | test_timetable.py: edited and deleted. | Pass |
| TC-SUBJ-19 | US-007 | System | The dashboard's "Today's classes" section lists today's slots in start-time order, using the student's time zone. | test_timetable.py: in start order, in the student's time zone. | Pass |
| TC-SUBJ-20 | US-007 | System | Attendance percentages and warnings use only logged attendance records, never classes predicted from the timetable. | test_attendance.py: the timetable only adds the date of the next class. | Pass |

## Run log

| Date | Build or commit | Run by | Cases run | Passed | Failed | Notes |
|---|---|---|---|---|---|---|
| 2026-12-28 | feature/all-tickets | Claude Code, for the team | 20 | 20 | 0 | 0 blocked. Sign-in and AI replies were simulated |
