"""Quiz business rules. Every query is limited to the signed-in student (ADR-011)."""
from pydantic import TypeAdapter
from sqlalchemy.orm import Session

from api.notes.notes_prompts import quiz_prompt
from api.notes.notes_schemas import QuestionOut, Quiz, QuizQuestion
from api.notes.notes_service import find_note
from db.models import Note, User
from utils.ai_json import parse_reply
from utils.ai_quota import ask_ai_for

BAD_QUIZ = "The AI service is unavailable: it couldn't make a valid quiz. Nothing was changed. Please try again later."

_quiz = TypeAdapter(Quiz)


def create_quiz(db: Session, user: User, note_id: str) -> list[QuestionOut]:
    """The saved quiz, or a new one if there is none yet (US-018)."""
    note = find_note(db, user, note_id)
    if note.quiz_json is None:
        note = _generate_quiz(db, user, note)
    return _without_answers(_load(note))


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
