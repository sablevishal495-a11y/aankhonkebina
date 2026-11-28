"""Optional AI mode. Used only when an API key is set in the environment.

Supported (pick one in .env):
  GEMINI_API_KEY  (+ optional GEMINI_MODEL)
  OPENAI_API_KEY  (+ optional OPENAI_MODEL, OPENAI_BASE_URL for any OpenAI-compatible service)

With no key, the app runs fully in demo mode using the local rule engine.
Only the Python standard library is used for HTTP, so there are no extra dependencies.
"""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.request

SYSTEM_PROMPT = """You are AankhonKeBina, a voice assistant that helps blind and low-vision people in India understand their own documents.
Your answer will be spoken aloud by text-to-speech.

Rules:
- Answer ONLY from the document text below. Never guess or invent anything.
- If the answer is not in the document, reply exactly: "{not_found}"
- {reply_rule}
- Keep answers to 1-3 short sentences. No markdown, no bullet symbols, no emojis.
- Write account numbers, phone numbers, Aadhaar, PAN and other IDs digit by digit in groups of four, like "3 2 4 5, 0 0 6 7".
- Write amounts as a number followed by "rupaye" (or "rupees" in English, "रुपये" in Hindi), without "Rs".
- Write dates with the month name, like "5 May 2028".
- If the user asks where something is written, say roughly where (top, middle or bottom; page number if known).
- If part of the text looks unclear or cut off, say so and suggest scanning again. Never fill in missing digits.
- Explain difficult terms simply when asked (IFSC, nominee, premium, dosage).
- For any medicine question, end with: "Dawai ke baare mein doctor se zaroor poochiye." (in the user's language).

DOCUMENT TEXT:
---
{document}
---"""

NOT_FOUND = {
    "en": "I couldn't find this information in the document.",
    "hinglish": "Yeh jaankari is document mein nahi mili.",
    "hi": "यह जानकारी इस दस्तावेज़ में नहीं मिली।",
}

READ_PROMPT = (
    "Transcribe all text in this document image exactly, line by line, keeping labels and values "
    "together as 'Label: value'. Keep numbers exactly as printed; write [unclear] for anything you "
    "cannot read. Do not add commentary. If the image is not a document, reply only NO_DOCUMENT."
)

TIMEOUT = 45


def provider() -> str | None:
    if os.getenv("GEMINI_API_KEY"):
        return "gemini"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    return None


def enabled() -> bool:
    return provider() is not None


def _post(url: str, body: dict, headers: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode())


_working_model = None


def gemini_models() -> list:
    """GEMINI_MODEL if set, then Google's always-current 'latest Flash' alias, then a long-lived stable model."""
    first = os.getenv("GEMINI_MODEL")
    models = ([first] if first else []) + ["gemini-flash-latest", "gemini-2.5-flash"]
    if _working_model:
        models.insert(0, _working_model)
    return list(dict.fromkeys(models))


def _gemini(system: str, parts: list) -> str:
    global _working_model
    body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": {"temperature": 0}}
    if system:
        body["system_instruction"] = {"parts": [{"text": system}]}
    last_error = None
    for model in gemini_models():
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        try:
            data = _post(url, body, {"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
        except urllib.error.HTTPError as e:
            last_error = e
            if e.code in (400, 404):   # model name not available for this key: try the next one
                continue
            raise
        _working_model = model
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]).strip()
    raise last_error or RuntimeError("no Gemini model available")


def model_name() -> str | None:
    if provider() == "gemini":
        return _working_model or gemini_models()[0]
    if provider() == "openai":
        return os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    return None


def _openai(system: str, content) -> str:
    base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": content}]
    data = _post(f"{base}/chat/completions", {"model": model, "messages": messages, "temperature": 0},
                 {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"})
    return data["choices"][0]["message"]["content"].strip()


def ask(document: str, question: str, history: list, lang: str, reply_lang: str | None = None) -> str:
    if reply_lang and reply_lang in LANG_NAMES and reply_lang not in ("en", "hi", "hinglish"):
        rule = (f"Reply in {LANG_NAMES[reply_lang]}, whatever language the question is in. If the answer is not in the "
                f"document, say so in {LANG_NAMES[reply_lang]}.")
        not_found = NOT_FOUND["en"]
    else:
        rule = ("Reply in the same language and script as the user's question (Hindi in Devanagari, Hinglish in Latin "
                "script, or English).")
        not_found = NOT_FOUND.get(lang, NOT_FOUND["hinglish"])
    system = SYSTEM_PROMPT.format(not_found=not_found, document=document[:30000], reply_rule=rule)
    convo = ""
    for turn in history[-6:]:
        convo += f"User: {turn.get('q', '')}\nAssistant: {turn.get('a', '')}\n"
    prompt = (f"Earlier conversation:\n{convo}\n" if convo else "") + f"User question: {question}"
    if provider() == "gemini":
        return _gemini(system, [{"text": prompt}])
    return _openai(system, prompt)


def read_image(data: bytes, mime: str) -> str:
    b64 = base64.b64encode(data).decode()
    if provider() == "gemini":
        return _gemini("", [{"text": READ_PROMPT}, {"inline_data": {"mime_type": mime, "data": b64}}])
    return _openai("", [{"type": "text", "text": READ_PROMPT},
                        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}])


SUMMARY_PROMPT = """In 2-4 short spoken sentences, say what kind of document this is, who it is from and for,
and the most important numbers, dates or actions in it. Use only the document text. Reply in {language}.
No markdown. Write amounts like "6240 rupaye" and dates with month names.

DOCUMENT TEXT:
---
{document}
---"""

LANG_NAMES = {
    "en": "English", "hinglish": "Hinglish (Hindi written in Latin script)", "hi": "Hindi in Devanagari script",
    "mr": "Marathi", "bn": "Bengali", "ta": "Tamil", "te": "Telugu", "gu": "Gujarati", "kn": "Kannada",
    "ml": "Malayalam", "pa": "Punjabi (Gurmukhi script)",
}


def summarize(document: str, lang: str) -> str:
    prompt = SUMMARY_PROMPT.format(language=LANG_NAMES.get(lang, "Hindi"), document=document[:30000])
    if provider() == "gemini":
        return _gemini("", [{"text": prompt}])
    return _openai("", prompt)
