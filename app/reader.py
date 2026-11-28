"""Turn an uploaded photo or PDF into plain text, and check photo quality.

Without an API key: Tesseract OCR (English + Hindi) runs locally inside the container.
With an API key: the AI model reads the image (better for messy photos and handwriting).
"""

from __future__ import annotations

import io
import re
import shutil
import subprocess
import tempfile

from PIL import Image, ImageFilter, ImageOps, ImageStat

from . import llm

GUIDANCE = {
    "dark": {
        "en": "The photo is too dark. Please move to a brighter place and take it again.",
        "hinglish": "Photo bahut andheri hai. Roshni wali jagah par jaakar dobara photo lijiye.",
        "hi": "फ़ोटो बहुत अंधेरी है। रोशनी वाली जगह पर जाकर दोबारा फ़ोटो लीजिए।",
    },
    "blurry": {
        "en": "The photo looks blurry. Hold the phone steady, about one arm's length away, and try again.",
        "hinglish": "Photo dhundhli hai. Phone ko sthir rakhiye, lagbhag ek haath ki doori par, aur dobara lijiye.",
        "hi": "फ़ोटो धुंधली है। फ़ोन को स्थिर रखिए, लगभग एक हाथ की दूरी पर, और दोबारा लीजिए।",
    },
    "no_text": {
        "en": "I couldn't read any text. Make sure the whole document is in front of the camera and try again.",
        "hinglish": "Mujhe koi text nahi mila. Poora document camera ke saamne rakhiye aur dobara photo lijiye.",
        "hi": "मुझे कोई लिखावट नहीं मिली। पूरा दस्तावेज़ कैमरे के सामने रखिए और दोबारा फ़ोटो लीजिए।",
    },
    "unsupported": {
        "en": "Please upload a photo (JPG or PNG) or a PDF.",
        "hinglish": "Kripya photo (JPG ya PNG) ya PDF upload kijiye.",
        "hi": "कृपया फ़ोटो (JPG या PNG) या PDF अपलोड कीजिए।",
    },
}


def check_quality(img: Image.Image) -> str | None:
    """Return 'dark', 'blurry' or None. Cheap checks, run before OCR."""
    gray = ImageOps.grayscale(img)
    gray.thumbnail((800, 800))
    if ImageStat.Stat(gray).mean[0] < 45:
        return "dark"
    edges = gray.filter(ImageFilter.FIND_EDGES)
    if ImageStat.Stat(edges).var[0] < 60:
        return "blurry"
    return None


def prepare(img: Image.Image) -> Image.Image:
    """Clean up a phone photo for OCR: upright, greyscale, enough pixels, even contrast."""
    img = ImageOps.exif_transpose(img)
    gray = ImageOps.grayscale(img)
    if max(gray.size) < 1800:  # small photos read better when enlarged
        scale = 1800 / max(gray.size)
        gray = gray.resize((int(gray.width * scale), int(gray.height * scale)), Image.LANCZOS)
    elif max(gray.size) > 3500:
        gray.thumbnail((3500, 3500))
    gray = ImageOps.autocontrast(gray, cutoff=1)
    return gray.filter(ImageFilter.SHARPEN)


DEVA = re.compile(r"[\u0900-\u097F]")
LATIN = re.compile(r"[A-Za-z0-9]")


def clean_ocr(text: str) -> str:
    """Remove the junk Hindi OCR produces on English text, borders and logos; keep real Hindi lines."""
    out = []
    for line in text.splitlines():
        deva = len(DEVA.findall(line))
        latin = len(LATIN.findall(line))
        if deva and latin >= deva:
            line = " ".join(t for t in line.split(" ") if not DEVA.search(t)) if "  " not in line else \
                re.sub(r"\S*[\u0900-\u097F]\S*", "", line)
        elif deva:
            halants = line.count("\u094d")
            if halants / deva > 0.25 or re.search(r"(.)\1{3,}", line):
                continue  # strings like "्ज्ज्ज्ब्ज" are noise, not Hindi
        line = re.sub(r"[|॥]+", " ", line).rstrip()
        if ":" not in line and len(re.findall(r"[—_=~-]", line)) > 0.3 * max(len(line), 1):
            continue  # a printed rule or coloured bar read as text
        if line.strip() and len(re.sub(r"[^\w\u0900-\u097F]", "", line)) >= 2:
            out.append(line)
    return "\n".join(out)


def ocr_image(img: Image.Image) -> str:
    import pytesseract

    gray = prepare(img)
    # psm 6 reads the page as one block, which keeps table rows on one line;
    # preserve_interword_spaces keeps the gaps between columns.
    config = "--psm 6 -c preserve_interword_spaces=1"

    def run(langs, cfg=config):
        try:
            return pytesseract.image_to_string(gray, lang=langs, config=cfg)
        except pytesseract.TesseractError:
            return ""

    english = run("eng")
    if len(english.strip()) < 40:  # unusual layout: let Tesseract find the blocks itself
        english = run("eng", "--psm 3")
    # Read with Hindi too, but only use it when the page really contains Hindi:
    # on English pages, Hindi OCR turns borders and logos into junk characters.
    mixed = clean_ocr(run("eng+hin"))
    deva = len(DEVA.findall(mixed))
    letters = len(re.findall(r"[A-Za-z\u0900-\u097F]", mixed)) or 1
    return mixed if deva / letters > 0.15 else clean_ocr(english)


def pdf_text(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    pages = [(page.extract_text() or "") for page in reader.pages[:20]]
    text = "\f".join(pages)
    if len(text.strip()) >= 20:
        return text
    # Scanned PDF (pages are images): render pages and OCR them.
    if shutil.which("pdftoppm"):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["pdftoppm", "-r", "200", "-png", "-l", "5", "-", f"{tmp}/p"],
                           input=data, check=False, capture_output=True, timeout=120)
            import glob

            files = sorted(glob.glob(f"{tmp}/p*.png"))
            return "\f".join(ocr_image(Image.open(f)) for f in files)
    return text


def read_document(data: bytes, filename: str, content_type: str, lang: str) -> dict:
    """Returns {text, problem, message}. problem is None when reading worked."""
    name = (filename or "").lower()
    is_pdf = content_type == "application/pdf" or name.endswith(".pdf")

    if is_pdf:
        text = pdf_text(data)
    else:
        try:
            img = Image.open(io.BytesIO(data))
            img.load()
        except Exception:
            return {"text": "", "problem": "unsupported", "message": GUIDANCE["unsupported"][lang]}
        problem = check_quality(img)
        if problem:
            return {"text": "", "problem": problem, "message": GUIDANCE[problem][lang]}
        text = ""
        if llm.can_read_images():
            try:
                text = llm.read_image(data, content_type or "image/jpeg")
            except Exception:
                text = ""  # fall back to local OCR
        if not text.strip():
            text = ocr_image(img)

    if len(text.strip()) < 20 or "NO_DOCUMENT" in text:
        return {"text": "", "problem": "no_text", "message": GUIDANCE["no_text"][lang]}
    return {"text": text.strip(), "problem": None, "message": ""}
