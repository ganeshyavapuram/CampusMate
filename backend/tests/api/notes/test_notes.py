"""Uploading and managing notes (US-017, US-021, US-023, ADR-014)."""
from pathlib import Path

import pytest
from sqlalchemy import select

from db.models import Note
from tests.fakes import bearer

NOTES = "/api/v1/notes"
PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")
FIXTURES = Path(__file__).parents[2] / "fixtures"
PDF = (FIXTURES / "typed_notes.pdf").read_bytes()


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


@pytest.fixture()
def dbms(api):
    return new_subject(api, "DBMS")


def new_subject(api, name, headers=PRIYA):
    return api.post("/api/v1/subjects", json={"name": name}, headers=headers).json()["id"]


def upload(api, subject_id, name="Joins.pdf", content=PDF, headers=PRIYA):
    return api.post(NOTES, data={"subject_id": subject_id}, files={"file": (name, content)}, headers=headers)


def stored_files(upload_dir):
    return [p for p in upload_dir.rglob("*") if p.is_file()]


def test_a_pdf_uploads_and_is_listed(api, dbms, upload_dir):
    response = upload(api, dbms)
    assert response.status_code == 201
    note = response.json()
    assert (note["title"], note["subject_name"], note["summary"]) == ("Joins.pdf", "DBMS", None)
    assert note["uploaded_at"].endswith("Z")
    assert [n["id"] for n in api.get(NOTES, headers=PRIYA).json()] == [note["id"]]
    assert api.get(f"{NOTES}/{note['id']}", headers=PRIYA).json() == note
    (stored,) = stored_files(upload_dir)
    assert "Joins" not in stored.name and stored.read_bytes() == PDF


TEN_MB = 10 * 1024 * 1024


@pytest.mark.parametrize(
    ("name", "content", "message"),
    [
        ("photo.png", b"\x89PNG\r\n", "PDF or a plain-text"),
        ("setup.exe", b"MZ\x00\x01", "PDF or a plain-text"),
        ("essay.docx", b"PK\x03\x04", "PDF or a plain-text"),
        ("renamed.pdf", b"MZ\x00\x01", "PDF or a plain-text"),
        ("renamed.txt", b"MZ\x00\x01", "PDF or a plain-text"),
        ("no-extension", b"text", "PDF or a plain-text"),
        ("empty.txt", b"", "empty"),
        ("big.txt", b"a" * (TEN_MB + 1), "10 MB"),
        ("scan.pdf", (FIXTURES / "scanned_notes.pdf").read_bytes(), "scanned document"),
    ],
)
def test_a_wrong_file_is_rejected_and_nothing_is_saved(api, dbms, upload_dir, fake_ai, name, content, message):
    response = upload(api, dbms, name, content)
    assert response.status_code == 422
    assert message in response.json()["detail"]
    assert api.get(NOTES, headers=PRIYA).json() == []
    assert stored_files(upload_dir) == [] and fake_ai.prompts == []


def test_exactly_10_mb_is_accepted(api, dbms):
    assert upload(api, dbms, "big.txt", b"a" * TEN_MB).status_code == 201


def test_the_text_is_saved_with_the_note(api, dbms, db_session):
    upload(api, dbms)
    assert "Normalisation removes" in db_session.scalar(select(Note)).extracted_text


def test_a_path_in_the_file_name_is_ignored(api, dbms, upload_dir):
    note = upload(api, dbms, "..\\..\\etc\\notes.txt", b"text").json()
    assert note["title"] == "notes.txt"
    assert len(stored_files(upload_dir)) == 1


def test_without_an_upload_folder_the_note_is_saved_without_its_file(api, dbms, db_session, monkeypatch):
    from core.config import get_settings

    monkeypatch.setattr(get_settings(), "upload_dir", "")
    assert upload(api, dbms).status_code == 201
    assert db_session.scalar(select(Note)).file_url is None


def test_another_students_subject_and_note_are_not_found(api, dbms):
    note = upload(api, dbms).json()
    assert upload(api, dbms, headers=ARJUN).status_code == 404
    assert api.get(f"{NOTES}/{note['id']}", headers=ARJUN).status_code == 404
    assert api.get(NOTES, headers=ARJUN).json() == []
