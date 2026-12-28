# AI notes and quizzes — test cases

- **Feature folder:** `notes`
- **Automated tests:** back end `backend/tests/api/notes/`; front end `frontend/campusmate-web/src/app/features/notes/`
- **Last updated:** 2026-12-28

Each case is one acceptance criterion from a user story. Fill in **Actual result** and **Status** each time the case is run; see [../README.md](../README.md).

## Stories covered

- [US-017 — Upload a note and get an AI summary](../../docs/specs/what/user-stories/US-017-upload-a-note-and-get-an-ai-summary.md)
- [US-018 — Generate a quiz from a note](../../docs/specs/what/user-stories/US-018-generate-a-quiz-from-a-note.md)
- [US-019 — Take a quiz and see my score](../../docs/specs/what/user-stories/US-019-take-a-quiz-and-see-my-score.md)
- [US-020 — View past quiz scores](../../docs/specs/what/user-stories/US-020-view-past-quiz-scores.md)
- [US-021 — Browse, search and delete notes](../../docs/specs/what/user-stories/US-021-browse-search-and-delete-notes.md)
- [US-022 — Regenerate a summary or quiz](../../docs/specs/what/user-stories/US-022-regenerate-a-summary-or-quiz.md)
- [US-023 — Reject invalid uploads](../../docs/specs/what/user-stories/US-023-reject-invalid-uploads.md)

## Test cases

| ID | Story | Level | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| TC-NOTE-01 | US-017 | System | The upload screen requires choosing a subject and a file. | notes.page.spec.ts: asks for both. | Pass |
| TC-NOTE-02 | US-017 | System | The upload screen shows a one-line notice that notes are processed by an external AI service. | Seen in the browser. | Pass |
| TC-NOTE-03 | US-017 | System | PDF and plain-text files up to 10 MB are accepted. | test_notes.py: PDF, text, and a file of exactly 10 MB. Seen in the browser with a text file. | Pass |
| TC-NOTE-04 | US-017 | Integration | After a successful upload the AI summary is shown, and reopening the note later shows the same summary without a new AI request. | test_summary.py: made once and reused. | Pass |
| TC-NOTE-05 | US-017 | System | A PDF with no extractable text is rejected with a message explaining it may be a scanned document. | test_text_extract.py and notes.page.spec.ts. | Pass |
| TC-NOTE-06 | US-018 | System | Each successfully processed note has a quiz of exactly 8 multiple-choice questions. | test_quiz.py: only exactly 8 questions are accepted. | Pass |
| TC-NOTE-07 | US-018 | System | Every question has exactly four options and exactly one correct answer. | test_quiz.py. | Pass |
| TC-NOTE-08 | US-018 | Integration | The quiz is saved with the note and shown again without a new AI request. | test_quiz.py. | Pass |
| TC-NOTE-09 | US-018 | System | A quiz response that doesn't meet these rules is rejected and nothing is saved (US-016). | test_quiz.py: refused and nothing saved. | Pass |
| TC-NOTE-10 | US-019 | System | The student can select one option per question and submit the quiz. | Seen in the browser. | Pass |
| TC-NOTE-11 | US-019 | System | Submitting with unanswered questions asks for confirmation; unanswered questions count as wrong. | Seen in the browser: asked first, and the open question counted as wrong. | Pass |
| TC-NOTE-12 | US-019 | System | After submitting, the score is shown as "correct / total" and each question shows the correct answer. | Seen in the browser: "6 / 8 correct" with the right answers. | Pass |
| TC-NOTE-13 | US-019 | System | Each submitted attempt is saved with its score and date. | test_quiz_attempts.py. | Pass |
| TC-NOTE-14 | US-020 | System | The note screen lists quiz attempts newest first, each with its date and score. | test_quiz_attempts.py and note.page.spec.ts. | Pass |
| TC-NOTE-15 | US-020 | System | The best score is shown separately. | note.page.spec.ts. | Pass |
| TC-NOTE-16 | US-020 | System | A note with no attempts shows "No attempts yet". | note.page.spec.ts. | Pass |
| TC-NOTE-17 | US-021 | System | The notes screen lists notes with title, subject and upload date, newest first. | test_notes.py: newest first. | Pass |
| TC-NOTE-18 | US-021 | System | The list can be filtered by subject. | test_notes.py and notes.page.spec.ts. | Pass |
| TC-NOTE-19 | US-021 | System | Searching by title matches any part of the title, ignoring case. | Seen in the browser: "SCHED" found scheduling.txt. | Pass |
| TC-NOTE-20 | US-021 | System | A note's title defaults to the uploaded file name and can be edited. | Seen in the browser for the default title; test_notes.py for the edit. | Pass |
| TC-NOTE-21 | US-021 | System | Deleting a note after confirmation removes it with its summary, quiz, quiz attempts and any stored file. | test_notes.py: attempts and file are removed too. | Pass |
| TC-NOTE-22 | US-022 | System | The note screen has separate "Regenerate summary" and "Regenerate quiz" actions. | Seen in the browser and note.page.spec.ts. | Pass |
| TC-NOTE-23 | US-022 | System | The new output replaces the old one only after it is generated and validated successfully. | test_regenerate.py. | Pass |
| TC-NOTE-24 | US-022 | System | If regeneration fails, the existing summary or quiz is unchanged. | test_regenerate.py. | Pass |
| TC-NOTE-25 | US-022 | Integration | Each regeneration counts towards the daily AI request limit. | test_regenerate.py. | Pass |
| TC-NOTE-26 | US-022 | System | Previous quiz attempts are kept after the quiz is regenerated. | test_regenerate.py. | Pass |
| TC-NOTE-27 | US-023 | System | Uploading an unsupported type (for example .exe or .docx) is rejected with a message listing the allowed types (TC-07). | test_notes.py and notes.page.spec.ts. | Pass |
| TC-NOTE-28 | US-023 | System | Uploading a file over the size limit is rejected with a message stating the limit. | test_notes.py and notes.page.spec.ts. | Pass |
| TC-NOTE-29 | US-023 | Integration | Both checks are also enforced by the API: a direct request with an invalid file returns HTTP 400 or 422. | test_notes.py: HTTP 422. | Pass |
| TC-NOTE-30 | US-023 | Integration | No note is created and no AI request is made for a rejected file. | test_notes.py: no note, no file and no AI request. | Pass |

## Run log

| Date | Build or commit | Run by | Cases run | Passed | Failed | Notes |
|---|---|---|---|---|---|---|
| 2026-12-28 | feature/all-tickets | Claude Code, for the team | 30 | 30 | 0 | 0 blocked. Sign-in and AI replies were simulated |
