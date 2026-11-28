"""AankhonKeBina web server.

Run:  uvicorn app.main:app --host 0.0.0.0 --port 8000

Privacy: the server keeps nothing. Document text lives only in the user's browser tab
and is sent with each question; nothing is written to disk or a database.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from . import engine, llm, reader
from .samples import SAMPLES, list_samples

STATIC = Path(__file__).parent / "static"
MAX_UPLOAD = 10 * 1024 * 1024  # 10 MB
LANGS = {"en", "hinglish", "hi"}


def ui_lang(value: str | None) -> str:
    return value if value in LANGS else "hi"


async def index(request: Request):
    return FileResponse(STATIC / "index.html")


async def health(request: Request):
    return JSONResponse({"status": "ok", "mode": "ai" if llm.enabled() else "demo",
                         "provider": llm.provider(), "model": llm.model_name()})


def numbers_check_out(reply: str, document: str) -> bool:
    """Every number of 3+ digits in an AI answer must appear in the document (spaces and commas ignored).

    The AI reads IDs digit by digit ("3 2 4 5, 0 0 6 7"), so digit groups are joined before checking.
    """
    doc_digits = re.sub(r"[\s,]", "", document)
    joined = re.sub(r"(?<=\d)[ ,]+(?=\d)", "", reply)
    for num in re.findall(r"\d+(?:\.\d+)?", joined):
        whole = num.split(".")[0]
        if len(whole) >= 3 and whole not in doc_digits:
            return False
    return True


async def samples(request: Request):
    return JSONResponse({"samples": list_samples()})


def describe(text: str, lang: str, title: str, use_ai: bool = False) -> dict:
    s = engine.summarize(text, lang)
    summary, speech = s["display"], s["speech"]
    if use_ai and llm.enabled() and s["type"] == "other":
        try:  # documents the built-in engine doesn't recognise get an AI summary
            ai = llm.summarize(text, lang)
            if ai and numbers_check_out(ai, text):
                summary = speech = ai
        except Exception:
            pass
    return {"title": title, "type": s["type"], "text": text, "summary": summary, "summary_speech": speech}


async def sample(request: Request):
    sid = request.path_params["sid"]
    if sid not in SAMPLES:
        return JSONResponse({"error": "not found"}, status_code=404)
    lang = ui_lang(request.query_params.get("lang"))
    s = SAMPLES[sid]
    return JSONResponse(describe(s["text"], lang, s["title_hi"] if lang == "hi" else s["title"]))


async def upload(request: Request):
    lang = ui_lang(request.query_params.get("lang"))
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
    return JSONResponse(await run_in_threadpool(describe, result["text"], lang, title, True))


async def ask(request: Request):
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "invalid JSON"}, status_code=400)
    text = str(body.get("text", ""))[:60000]
    question = str(body.get("question", "")).strip()[:500]
    history = body.get("history") or []
    if not text or not question:
        return JSONResponse({"error": "text and question are required"}, status_code=400)

    lang = engine.detect_lang(question)
    local = engine.answer(text, question)
    if llm.enabled():
        try:
            reply = await run_in_threadpool(llm.ask, text, question, history, lang)
            if reply and numbers_check_out(reply, text):
                return JSONResponse({"answer": reply, "speech": reply, "lang": lang, "source": "ai"})
            # The AI gave a number that isn't in the document: don't speak it.
            local["source"] = "demo-verified"
            return JSONResponse(local)
        except Exception:
            pass  # fall back to the local engine so the user still gets an answer
    local["source"] = "demo"
    return JSONResponse(local)


routes = [
    Route("/", index),
    Route("/api/health", health),
    Route("/api/samples", samples),
    Route("/api/samples/{sid}", sample),
    Route("/api/document", upload, methods=["POST"]),
    Route("/api/ask", ask, methods=["POST"]),
    Mount("/static", StaticFiles(directory=STATIC), name="static"),
]

app = Starlette(routes=routes)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
