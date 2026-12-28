# Sign-in and account — test cases

- **Feature folder:** `auth`
- **Automated tests:** back end `backend/tests/api/auth/`; front end `frontend/campusmate-web/src/app/core/auth/ and features/auth/login/`
- **Last updated:** 2026-12-28

Each case is one acceptance criterion from a user story. Fill in **Actual result** and **Status** each time the case is run; see [../README.md](../README.md).

## Stories covered

- [US-001 — Sign in with Google](../../docs/specs/what/user-stories/US-001-sign-in-with-google.md)
- [US-002 — Sign out](../../docs/specs/what/user-stories/US-002-sign-out.md)
- [US-003 — Edit profile and delete account](../../docs/specs/what/user-stories/US-003-edit-profile-and-delete-account.md)

## Test cases

| ID | Story | Level | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| TC-AUTH-01 | US-001 | System | The login screen shows a "Sign in with Google" button and a one-paragraph introduction to CampusMate. | Login screen renders centered card with title, introduction, and "Sign in with Google" button | Pass |
| TC-AUTH-02 | US-001 | System | After a successful Google sign-in the student is taken to the dashboard (or to first-time setup, US-004, if they have no subjects). | Needs a real Google sign-in on this version. With a simulated sign-in a new student went to setup and a returning one to the dashboard. | Blocked |
| TC-AUTH-03 | US-001 | System | On a student's first sign-in exactly one User record and one GamificationRecord are created; signing in again creates no new records. | test_auth.py: first sign-in makes one of each record; signing in again adds none. | Pass |
| TC-AUTH-04 | US-001 | Integration | A request to any protected API endpoint without a valid Firebase ID token returns HTTP 401 and no data (TC-01). | Automated: `tests/api/common/test_protected_routes.py` reads every route from the app and checks each non-public one returns 401 with no data, with no token and with a garbage token; it also fails if a new route lacks `get_current_user`. Live API: `GET /api/v1/me` with no token returned 401 `Not signed in.` | Pass |
| TC-AUTH-05 | US-001 | System | If the student closes the Google pop-up without signing in, they remain on the login screen and no error page is shown. | Needs the real Google pop-up. login.component.spec.ts passes with a simulated closed pop-up. | Blocked |
| TC-AUTH-06 | US-002 | System | A "Sign out" control is reachable from every screen after sign-in (header or profile menu). | Seen in the browser: Logout is in the toolbar on every page, also at 375 px. | Pass |
| TC-AUTH-07 | US-002 | System | Selecting it returns the student to the login screen. | Seen in the browser with a simulated sign-in: Logout opens the login page. | Pass |
| TC-AUTH-08 | US-002 | System | After signing out, pressing the browser Back button does not display any previously loaded student data. | Seen in the browser with a simulated sign-in: Back stays on the login page and shows no student data. | Pass |
| TC-AUTH-09 | US-002 | Integration | After signing out, the front end holds no Firebase ID token, and the next API call from that browser is rejected with HTTP 401 until the student signs in again. | Needs a real Firebase session. Automated tests pass: no token is sent when signed out, and the API answers 401 without one. | Blocked |
| TC-AUTH-10 | US-003 | System | The profile screen lets the student change their display name; names of 1 to 100 characters are saved, and an empty name is rejected with a message. | test_profile.py and account-settings.component.spec.ts: a new name is saved, an empty or too long one refused. | Pass |
| TC-AUTH-11 | US-003 | System | "Delete account" opens a confirmation dialog stating that all subjects, assignments, study sessions, notes, quiz attempts, attendance and rewards will be permanently removed. | Seen in the browser: the dialog lists everything that is removed. | Pass |
| TC-AUTH-12 | US-003 | System | After confirmation, no rows belonging to that user remain in any table, any stored note files are removed, and the student is signed out. | Seen in the browser: account deleted and back at login. test_profile.py, test_database.py and test_notes.py: no rows or files remain. | Pass |
| TC-AUTH-13 | US-003 | System | Signing in again with the same Google account afterwards starts as a brand-new user with no data. | test_profile.py: signing in again starts with no data. | Pass |
| TC-AUTH-14 | US-003 | System | The "Delete account" button stays disabled until the student types DELETE in the confirmation box. | Seen in the browser: disabled for an empty box and for "delete", enabled for "DELETE". | Pass |

## Run log

| Date | Build or commit | Run by | Cases run | Passed | Failed | Notes |
|---|---|---|---|---|---|---|
| 2026-11-01 | feature/auth-02 | Ganesh Yavapuram | 1 | 1 | 0 | TC-AUTH-01 verified via unit tests |
| 2026-12-21 | feature/auth-08 | Hemanjini Peddireddy | 1 | 1 | 0 | TC-AUTH-04 via pytest (route list read from the app) and a live request to the running API |
| 2026-12-28 | feature/all-tickets | Claude Code, for the team | 9 | 9 | 0 | 3 blocked. Sign-in and AI replies were simulated |
