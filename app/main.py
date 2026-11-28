"""AankhonKeBina web server.

Run:  uvicorn app.main:app --host 0.0.0.0 --port 8000

Privacy: the server keeps nothing. Document text lives only in the user's browser tab
and is sent with each question; nothing is written to disk or a database.
"""

from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from . import engine, llm, reader, speech
from .samples import SAMPLES, list_samples

ROOT = Path(__file__).resolve().parent.parent
STATIC = Path(__file__).parent / "static"


def load_env(path: Path = ROOT / ".env") -> None:
    """Read KEY=value lines from .env so AI mode also works when started with uvicorn, not only Docker.

    Settings already in the environment win. A missing .env is fine: the app runs in demo mode.
    """
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        value = value.strip('"').strip("'")
        if key and value and not os.environ.get(key):
            os.environ[key] = value


load_env()
MAX_UPLOAD = 10 * 1024 * 1024  # 10 MB
LANGS = {"en", "hinglish", "hi"}
EXTRA_LANGS = {"mr", "bn", "ta", "te", "gu", "kn", "ml", "pa"}   # answered in AI mode
DEVANAGARI_EXTRA = {"mr"}

NEEDS_AI = {
    "hi": "इस भाषा में जवाब के लिए AI मोड चाहिए। अभी जवाब हिंदी में मिलेगा।",
    "en": "Answers in this language need AI mode. For now, answers will be in English.",
}


def ui_lang(value: str | None) -> str:
    return value if value in LANGS else "hi"


def engine_lang(value: str | None) -> str:
    """Language the keyless engine uses for a UI language (it speaks Hindi, Hinglish and English)."""
    if value in LANGS:
        return value
    return "hi" if value in DEVANAGARI_EXTRA else "en"


async def index(request: Request):
    return FileResponse(STATIC / "index.html")


async def service_worker(request: Request):
    # Served from the root so it can make the whole app installable and work offline.
    return FileResponse(STATIC / "sw.js", media_type="application/javascript",
                        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})


async def health(request: Request):
    return JSONResponse({"status": "ok", "mode": "ai" if llm.enabled() else "demo",
                         "provider": llm.provider(), "model": llm.model_name(),
                         "stt": speech.enabled(), "tts": speech.enabled()})


NUMBER = re.compile(r"\d+(?:,\d+)*(?:\.\d+)?")                       # 1450, 1,25,000, 98.6
NUMBER_RUN = re.compile(r"\d+(?:\.\d+)?(?:[ \t,\-]+\d+(?:\.\d+)?)*")  # "3 2 4 5, 0 0 6 7", "1-0-1"
# Amounts said in words ("paanch hazaar", "पाँच हज़ार") can't be checked digit by digit, so they are refused
# unless the document itself uses that word ("Sum assured: 5 Lakh").
SCALE_WORDS = re.compile(
    r"\b(?:hundred|thousand|lakhs?|lacs?|crores?|million|billion|hazaa?r|hajaa?r|sau)\b"
    r"|(?<![ऀ-ॿ])(?:सौ|ह(?:ज़|ज़|ज)ार|लाख|करो(?:ड़|ड़|ड))(?![ऀ-ॿ])", re.I)


def _ascii_digits(text: str) -> str:
    """Devanagari, Bengali, Tamil and other Indian digits -> 0-9, so every script is checked the same way."""
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)


def _norm(num: str) -> str:
    """'1,450.00' -> '1450', '05' -> '5', '98.60' -> '98.6'."""
    whole, _, frac = num.replace(",", "").partition(".")
    whole, frac = whole.lstrip("0") or "0", frac.rstrip("0")
    return f"{whole}.{frac}" if frac else whole


def numbers_check_out(reply: str, document: str, facts: str = "") -> bool:
    """Every number in an AI answer must be a number in the document (or in the parser's facts, which add
    computed totals). Numbers are compared whole, so "500" doesn't pass because the document says "15000",
    and small numbers count too, so a dose of "2 goli" doesn't pass when the prescription says 1-0-1.

    IDs read out in pieces ("3 2 4 5, 0 0 6 7") pass when the joined digits appear in one of the document's
    numbers (spaces, commas and hyphens inside it ignored).
    """
    source = _ascii_digits(f"{document}\n{facts}")
    reply = _ascii_digits(reply)
    for word in SCALE_WORDS.findall(reply):
        if word.lower() not in source.lower():
            return False
    known = {_norm(n) for n in NUMBER.findall(source)}
    id_digits = re.findall(r"\d+", re.sub(r"(?<=\d)[ \t,\-]+(?=\d)", "", source))
    for run in NUMBER_RUN.findall(reply):
        pieces = NUMBER.findall(run)
        if all(_norm(p) in known for p in pieces):
            continue
        joined = re.sub(r"\D", "", run)
        if len(pieces) > 1 and len(joined) >= 4 and any(joined in d for d in id_digits):
            continue
        return False
    return True


async def samples(request: Request):
    return JSONResponse({"samples": list_samples()})


def describe(text: str, lang: str, title: str) -> dict:
    s = engine.summarize(text, engine_lang(lang))
    summary, spoken, source = s["display"], s["speech"], "demo"
    if llm.enabled():
        try:  # AI summary, built on the parser's facts; any number not in the document rejects it
            facts = engine.facts(text)
            ai = llm.summarize(text, lang if lang in EXTRA_LANGS or lang in LANGS else "hinglish", facts)
            if ai and numbers_check_out(ai, text, facts):
                summary = spoken = ai
                source = "ai"
        except Exception:
            pass
    return {"title": title, "type": s["type"], "text": text, "summary": summary, "summary_speech": spoken,
            "source": source}


async def sample(request: Request):
    sid = request.path_params["sid"]
    if sid not in SAMPLES:
        return JSONResponse({"error": "not found"}, status_code=404)
    lang = request.query_params.get("lang") or "hi"
    s = SAMPLES[sid]
    title = s["title_hi"] if engine_lang(lang) == "hi" else s["title"]
    return JSONResponse(await run_in_threadpool(describe, s["text"], lang, title))


async def upload(request: Request):
    req_lang = request.query_params.get("lang") or "hi"
    lang = engine_lang(req_lang)
    form = await request.form(max_files=1)
    file = form.get("file")
    if file is None or not hasattr(file, "read"):
        return JSONResponse({"problem": "unsupported", "message": reader.GUIDANCE["unsupported"][lang]},
                            status_code=400)
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        msg = {"en": "This file is too large. Please use a file under 10 MB.",
               "hinglish": "File bahut badi hai. 10 MB se chhoti file chuniye.",
               "hi": "फ़ाइल बहुत बड़ी है। 10 MB से छोटी फ़ाइल चुनिए।"}[lang]
        return JSONResponse({"problem": "too_large", "message": msg}, status_code=413)
    result = await run_in_threadpool(reader.read_document, data, file.filename, file.content_type, lang)
    if result["problem"]:
        return JSONResponse({"problem": result["problem"], "message": result["message"]}, status_code=422)
    title = {"en": "Your document", "hinglish": "Aapka document", "hi": "आपका दस्तावेज़"}[lang]
    return JSONResponse(await run_in_threadpool(describe, result["text"], req_lang, title))


async def ask(request: Request):
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "invalid JSON"}, status_code=400)
    text = str(body.get("text", ""))[:60000]
    question = str(body.get("question", "")).strip()[:500]
    history = body.get("history") or []
    if not question:
        return JSONResponse({"error": "question is required"}, status_code=400)

    result = await run_in_threadpool(answer_question, text, question, history, str(body.get("lang") or ""))
    return JSONResponse(result)


def strip_not_found(reply: str) -> tuple[str, bool]:
    """(reply, not_found). Models sometimes tack "not found" onto a real answer; then the sentence is dropped
    and the answer kept. Only a reply that is just "not found" counts as not found."""
    for nf in llm.NOT_FOUND.values():
        core = nf.rstrip("।.")
        hit = re.search(re.escape(core) + r"[।.]?", reply, flags=re.I)
        if hit:
            rest = (reply[:hit.start()] + reply[hit.end():]).strip()
            if len(re.sub(r"\W", "", rest)) < 12:
                return reply, True
            return re.sub(r"\s{2,}", " ", rest), False
    return reply, False


GENERAL_MARK = re.compile(r"\bGENERAL\s*[:：]\s*")
# Parser intents that don't mean "a question about this document", so a general-knowledge answer may be used.
NOT_DOCUMENT_INTENTS = (None, "search", "explain")
# "Fixed deposit kya hota hai?" asks what something is, even though the parser sees "deposit" as a bank intent.
DEFINITION_WORDS = ("kya hota", "kya hoti", "kya hote", "matlab", "mtlb", "meaning", "what does", "what is a",
                    "what is an", "kise kehte", "kisko kehte", "definition", "क्या होता", "क्या होती", "क्या होते",
                    "मतलब", "किसे कहते", "अर्थ")
PERSONAL_WORDS = re.compile(r"\b(mera|meri|mere|apna|apni|apne|my)\b|मेरा|मेरी|मेरे|अपना|अपनी|अपने", re.I)


MEDICAL_KINDS = ("prescription", "medicine", "lab")
DOCTOR_SENTENCE = re.compile(r"[^.!?।]*(?:doctor|डॉक्टर|डाक्टर)[^.!?।]*(?:pooch|puch|पूछ|\bask|consult|सलाह|salah)"
                             r"[^.!?।]*[.!?।]?", re.I)


def drop_doctor_reminder(reply: str) -> str:
    """Models sometimes add the doctor reminder to bank or bill answers; it belongs only on health answers."""
    return re.sub(r"\s{2,}", " ", DOCTOR_SENTENCE.sub("", reply)).strip() or reply


def asks_what_something_is(question: str) -> bool:
    q = question.lower()
    return any(w in q for w in DEFINITION_WORDS) and not PERSONAL_WORDS.search(q)


def strip_general(reply: str) -> tuple[str, bool]:
    """(reply, general). The model marks answers from general knowledge (not the document) with "GENERAL:"."""
    m = GENERAL_MARK.search(reply)
    if not m:
        return reply, False
    return (reply[:m.start()] + reply[m.end():]).strip(), True


def answer_without_document(question: str, history: list, lang: str, reply_lang: str = "") -> dict:
    """No document open. AI mode answers general questions (never the user's own details); without a key,
    term explanations still work ("IFSC kya hota hai?") and anything else asks the user to open a document."""
    out_lang = reply_lang if reply_lang in EXTRA_LANGS else lang
    if llm.enabled():
        try:
            reply, _ = strip_general(llm.ask_general(question, history, lang, reply_lang))
            if reply:
                return {"answer": reply, "speech": reply, "lang": out_lang, "source": "general", "found": True}
        except Exception:
            pass  # API down: fall through to the keyless answers
    local = engine.answer("", question)
    if local.get("intent") == "explain" and local.get("found"):
        return {**local, "source": "demo"}
    return {"answer": "", "speech": "", "lang": lang, "source": "demo", "found": False, "need_document": True}


def answer_question(text: str, question: str, history: list, reply_lang: str = "") -> dict:
    """The AI answers when a key is set; the parser's answer is the fallback and the fact-checker."""
    lang = engine.detect_lang(question)
    history = [h for h in history if isinstance(h, dict)]
    if not text.strip():
        return answer_without_document(question, history, lang, reply_lang)
    local = engine.answer(text, question, history[-3:])
    if reply_lang in EXTRA_LANGS and not llm.enabled():
        local["notice"] = NEEDS_AI["hi" if reply_lang in DEVANAGARI_EXTRA else "en"]
    if llm.enabled():
        try:
            facts = engine.facts(text)
            reply, ai_not_found = strip_not_found(llm.ask(text, question, history, lang, reply_lang, facts))
            reply, general = strip_general(reply)
            if general:
                # Judge the question on its own: follow-up handling may have merged it with the previous one.
                alone = engine.answer(text, question, [])
                if reply and (alone.get("intent") in NOT_DOCUMENT_INTENTS or asks_what_something_is(question)):
                    out_lang = reply_lang if reply_lang in EXTRA_LANGS else lang
                    return {"answer": reply, "speech": reply, "lang": out_lang, "source": "general", "found": True}
                # The parser sees a question about the document: never answer that from general knowledge.
                return {**local, "source": "demo"}
            if ai_not_found and local.get("found") and local.get("intent") not in (None, "search"):
                # The AI missed something the parser found for certain: use the parser's answer.
                return {**local, "source": "demo"}
            if reply and numbers_check_out(reply, text, facts):
                if engine.parse(text).kind not in MEDICAL_KINDS:
                    reply = drop_doctor_reminder(reply)
                out_lang = reply_lang if reply_lang in EXTRA_LANGS else lang
                return {"answer": reply, "speech": reply, "lang": out_lang, "source": "ai", "found": not ai_not_found}
            # The AI gave a number that isn't in the document: don't speak it.
            return {**local, "source": "demo-verified"}
        except Exception:
            pass  # API down or slow: the parser still answers
    return {**local, "source": "demo"}


async def stt(request: Request):
    """Recorded question (webm/ogg/wav, up to 30 s) -> text, using Sarvam Saaras."""
    if not speech.enabled():
        return JSONResponse({"error": "speech-to-text needs SARVAM_API_KEY"}, status_code=503)
    form = await request.form(max_files=1)
    audio = form.get("audio")
    if audio is None or not hasattr(audio, "read"):
        return JSONResponse({"error": "audio file required"}, status_code=400)
    data = await audio.read()
    if len(data) < 800:
        return JSONResponse({"transcript": "", "error": "empty"}, status_code=200)
    if len(data) > 5 * 1024 * 1024:
        return JSONResponse({"error": "audio too long"}, status_code=413)
    lang = request.query_params.get("lang") or None
    try:
        out = await run_in_threadpool(speech.transcribe, data, audio.filename, audio.content_type, lang)
    except Exception as e:
        return JSONResponse({"error": f"speech-to-text failed: {type(e).__name__}"}, status_code=502)
    return JSONResponse(out)


async def tts(request: Request):
    """Text -> natural Indian voice (Sarvam Bulbul), as base64 WAV clips."""
    if not speech.enabled():
        return JSONResponse({"error": "text-to-speech needs SARVAM_API_KEY"}, status_code=503)
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "invalid JSON"}, status_code=400)
    text = str(body.get("text", "")).strip()[:3000]
    if not text:
        return JSONResponse({"error": "text required"}, status_code=400)
    lang = str(body.get("lang") or "hi")
    try:
        pace = float(body.get("pace") or 1)
    except ValueError:
        pace = 1.0
    try:
        clips = await run_in_threadpool(speech.synthesize, text, lang, pace)
    except Exception as e:
        return JSONResponse({"error": f"text-to-speech failed: {type(e).__name__}"}, status_code=502)
    return JSONResponse({"audios": clips, "format": "wav"})


routes = [
    Route("/", index),
    Route("/sw.js", service_worker),
    Route("/api/health", health),
    Route("/api/samples", samples),
    Route("/api/samples/{sid}", sample),
    Route("/api/document", upload, methods=["POST"]),
    Route("/api/ask", ask, methods=["POST"]),
    Route("/api/stt", stt, methods=["POST"]),
    Route("/api/tts", tts, methods=["POST"]),
    Mount("/static", StaticFiles(directory=STATIC), name="static"),
]

app = Starlette(routes=routes)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT") or "8000"))
