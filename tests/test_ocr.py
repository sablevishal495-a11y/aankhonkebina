"""End-to-end tests on realistic photos and PDFs in sample_docs/ (needs Tesseract; skipped otherwise)."""

import shutil
from pathlib import Path

import pytest

from app.engine import answer
from app.reader import read_document

DOCS = Path(__file__).resolve().parents[1] / "sample_docs"
pytestmark = pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract not installed")


def read(name):
    kind = "application/pdf" if name.endswith(".pdf") else "image/jpeg"
    return read_document((DOCS / name).read_bytes(), name, kind, "hinglish")


@pytest.mark.parametrize("name,question,expected", [
    ("bank_photo.jpg", "Account number kya hai?", "32450067891234"),
    ("bank_photo.jpg", "electricity bill kitna tha?", "1,450.00"),
    ("bank.pdf", "balance kitna hai", "22,750"),
    ("electricity_photo.jpg", "bill kitna hai", "1,368"),
    ("insurance_photo.jpg", "premium kab tak bharna hai", "15-12-2026"),
    ("prescription_photo.jpg", "metformin kaise leni hai", "subah 1 aur raat 1"),
    ("medicine_photo.jpg", "expiry date kya hai", "05/2028"),
    ("lab.pdf", "sugar kitni hai", "132"),
    ("form_photo.jpg", "kya kya bharna hai", "7 details"),
])
def test_photo_answers(name, question, expected):
    r = read(name)
    assert r["problem"] is None
    assert expected in answer(r["text"], question)["answer"]


def test_dark_photo_gets_guidance():
    assert read("dark_photo.jpg")["problem"] == "dark"
