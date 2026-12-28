"""Quiz business rules. Every query is limited to the signed-in student (ADR-011)."""
from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.gamification import gamification_service
from api.notes.notes_prompts import quiz_prompt
from api.notes.notes_schemas import AttemptHistory, AttemptOut, AttemptResult, QuestionOut, Quiz, QuizQuestion
from api.notes.notes_service import find_note
from core.exceptions import NotFoundError, RuleViolationError
from db.models import Note, QuizAttempt, User
from utils.ai_json import parse_reply
from utils.ai_quota import ask_ai_for
from utils.dates import utc_now

BAD_QUIZ = "The AI service is unavailable: it couldn't make a valid quiz. Nothing was changed. Please try again later."

_quiz = TypeAdapter(Quiz)


def create_quiz(db: Session, user: User, note_id: str) -> list[QuestionOut]:
    """The saved quiz, or a new one if there is none yet (US-018)."""
    note = find_note(db, user, note_id)
    if note.quiz_json is None:
        note = _generate_quiz(db, user, note)
    return _without_answers(_load(note))


def regenerate_quiz(db: Session, user: User, note_id: str) -> list[QuestionOut]:
    """A new quiz. The old one stays if the AI fails, and past attempts are always kept (US-022)."""
    return _without_answers(_load(_generate_quiz(db, user, find_note(db, user, note_id))))


def submit_attempt(db: Session, user: User, note_id: str, answers: list[int | None]) -> AttemptResult:
    """Marks the quiz here, never in the browser, and saves the score. Quizzes earn no XP (US-019)."""
    note = find_note(db, user, note_id)
    if note.quiz_json is None:
        raise NotFoundError("This note has no quiz yet.")
    correct = [question.correct_index for question in _load(note)]
    if len(answers) != len(correct):
        raise RuleViolationError(f"Send one answer for each of the {len(correct)} questions.")

    score = sum(answer == right for answer, right in zip(answers, correct, strict=True))
    attempt = QuizAttempt(note_id=note.id, score=score, total=len(correct), taken_at=utc_now())
    db.add(attempt)
    new_badges = gamification_service.check_badges(db, user.id)
    db.commit()
    return AttemptResult(**_attempt_out(attempt).model_dump(), correct_answers=correct, new_badges=new_badges)


def list_attempts(db: Session, user: User, note_id: str) -> AttemptHistory:
    note = find_note(db, user, note_id)
    query = select(QuizAttempt).where(QuizAttempt.note_id == note.id).order_by(QuizAttempt.taken_at.desc())
    attempts = [_attempt_out(a) for a in db.scalars(query)]
    return AttemptHistory(attempts=attempts, best=max(attempts, key=lambda a: a.score / a.total, default=None))


def _generate_quiz(db: Session, user: User, note: Note) -> Note:
    """Asks the AI and saves the quiz only if all of it is valid."""
    note_id = note.id
    quiz = parse_reply(ask_ai_for(db, user, quiz_prompt(note.extracted_text or "")), Quiz, BAD_QUIZ)
    note = find_note(db, user, note_id)  # it may have been deleted while the AI was answering
    note.quiz_json = _quiz.dump_json(quiz).decode()
    db.commit()
    return note


def _load(note: Note) -> list[QuizQuestion]:
    return _quiz.validate_json(note.quiz_json)


def _without_answers(quiz: list[QuizQuestion]) -> list[QuestionOut]:
    return [QuestionOut(question=q.question, options=q.options) for q in quiz]


def _attempt_out(attempt: QuizAttempt) -> AttemptOut:
    return AttemptOut(id=attempt.id, score=attempt.score, total=attempt.total, taken_at=attempt.taken_at)
