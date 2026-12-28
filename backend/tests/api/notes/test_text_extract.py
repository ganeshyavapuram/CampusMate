"""NOTE-02: reading text out of files (ADR-015)."""
import io
from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter

from core.exceptions import RuleViolationError
from utils.text_extract import extract_text

FIXTURES = Path(__file__).parents[2] / "fixtures"
TYPED = (FIXTURES / "typed_notes.pdf").read_bytes()


def rewritten(pages=1, password=None):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_page(PdfReader(io.BytesIO(TYPED)).pages[0])
    if password is not None:
        writer.encrypt(password, algorithm="RC4-128")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def test_a_typed_pdf_returns_the_text_of_every_page():
    text = extract_text(rewritten(pages=2), ".pdf")
    assert text.count("Normalisation removes repeated data") == 2
    assert "inner join" in text


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "cp1252"])
def test_text_files_in_common_encodings(encoding):
    assert extract_text("Café – naïve join".encode(encoding), ".txt") == "Café – naïve join"


def test_a_scan_or_a_blank_file_gives_the_friendly_error():
    for content, extension in [((FIXTURES / "scanned_notes.pdf").read_bytes(), ".pdf"), (b" \n--\n ", ".txt")]:
        with pytest.raises(RuleViolationError, match="scanned document"):
            extract_text(content, extension)


def test_damaged_and_locked_pdfs_give_their_own_message():
    with pytest.raises(RuleViolationError, match="couldn't be read|scanned"):
        extract_text(b"%PDF-1.4\n" + b"garbage" * 50, ".pdf")
    with pytest.raises(RuleViolationError, match="password"):
        extract_text(rewritten(password="secret"), ".pdf")
