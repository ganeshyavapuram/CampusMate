# Saved AI replies

The tests use these files instead of calling the AI (ADR-028). They were written by hand in the
format the prompts ask for. When an OpenRouter key is available, replace each `*_ok.json` with a real
reply, keeping the subject ids and dates the tests expect.

- `timetable_ok.json`: made on 2026-10-19 for `dbms` (weak, exam 24 Oct) and `maths` (exam 26 Oct)
- `typed_notes.pdf`: one page with two typed sentences
- `scanned_notes.pdf`: one page with a grey shape and no text, like a scan
- `quiz_ok.json`: eight questions from `typed_notes.pdf`; the right options are 1, 0, 2, 3, 0, 1, 2, 3
- `quiz_7_questions.json`: the same quiz with one question missing, so it must be rejected
