# Rules for every feature — test cases

- **Feature folder:** `common`
- **Automated tests:** back end `backend/tests/api/common/`; front end `every feature folder`
- **Last updated:** 2026-12-28

Each case is one acceptance criterion from a user story. Fill in **Actual result** and **Status** each time the case is run; see [../README.md](../README.md).

## Stories covered

- [US-043 — See only my own data](../../docs/specs/what/user-stories/US-043-see-only-my-own-data.md)
- [US-044 — Use CampusMate on a phone browser](../../docs/specs/what/user-stories/US-044-use-campusmate-on-a-phone-browser.md)

## Test cases

| ID | Story | Level | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| TC-COM-01 | US-043 | Integration | For every API resource, requesting another student's record by its id returns HTTP 404 (automated test with two users). | test_data_isolation.py: every address with an id. | Pass |
| TC-COM-02 | US-043 | System | Every list endpoint returns only the signed-in student's records. | test_data_isolation.py. | Pass |
| TC-COM-03 | US-043 | System | No endpoint accepts a user id from the client; the user always comes from the verified token. | Checked in the API description: no address or request body has a user id. test_subjects.py: one that is sent is ignored. | Pass |
| TC-COM-04 | US-044 | System | Every screen is usable at 375 px wide with no horizontal page scrolling. | All 16 screens measured at 375 x 812 in an emulated phone browser: none scrolls sideways. | Pass |
| TC-COM-05 | US-044 | System | All buttons and inputs are at least 44 by 44 px. | Every button, link button, tab and field on those screens, and in the edit, delete and regenerate dialogs, measured at 44 px or more. | Pass |
| TC-COM-06 | US-044 | System | Every user story's main flow works in current Chrome on Android and Safari on iOS. | Needs a real Android phone and a real iPhone; only an emulated phone has been used. | Blocked |
| TC-COM-07 | US-044 | System | Forms stay usable while the on-screen keyboard is open. | Needs a real phone with an on-screen keyboard. | Blocked |

## Run log

| Date | Build or commit | Run by | Cases run | Passed | Failed | Notes |
|---|---|---|---|---|---|---|
| 2026-12-28 | feature/all-tickets | Claude Code, for the team | 5 | 5 | 0 | 2 blocked. Sign-in and AI replies were simulated |
