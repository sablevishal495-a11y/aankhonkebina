"""AI mode: a large language model answers free-form questions about the document.

Providers (set ONE key in .env; the first one found is used):
  SARVAM_API_KEY  Sarvam AI (India): sarvam-105b-conversations / sarvam-105b chat models (recommended)
  GEMINI_API_KEY  Google Gemini (can also read document photos directly)
  OPENAI_API_KEY  OpenAI or any OpenAI-compatible service (OPENAI_BASE_URL)

How answers stay safe:
  1. The built-in engine first extracts structured facts (fields, transactions, lab tests,
     medicines) and the model gets them alongside the raw document text.
  2. The model is told to answer only from the document.
  3. Every number in its answer is checked against the document (main.numbers_check_out);
     if one isn't there, the app speaks the engine's answer instead.
  4. If the API fails or times out, the engine answers.

With no key, the app runs fully on the built-in engine.
Only the Python standard library is used for HTTP, so there are no extra dependencies.
"""

from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request

SYSTEM_PROMPT = """You are AankhonKeBina, a voice assistant that helps blind and low-vision people in India understand their own documents.
Your answer will be spoken aloud by text-to-speech to someone who cannot see the document.

Rules:
- Answer questions about the document ONLY from the document below. Never guess, never use outside knowledge about the person, never invent anything.
- If a question about this document or the user's own details can't be answered from the document, reply exactly: "{not_found}"
- If the question is NOT about this document or the user's own details (general knowledge, everyday help, how something works), answer it briefly from general knowledge and begin your reply with "GENERAL:". Never use GENERAL for the user's own accounts, amounts, dates, bills, medicines, reports or forms. For a general health question, give only general information, never a medicine, dose or treatment, and end with the doctor reminder below. Don't add the doctor reminder to general answers that aren't about health.
- {reply_rule}
- Keep answers to 1-3 short spoken sentences. No markdown, no bullet symbols, no emojis, no headings.
- Write account numbers, phone numbers, Aadhaar, PAN and other IDs digit by digit in groups of four, like "3 2 4 5, 0 0 6 7".
- Always write numbers with digits 0-9 (like "2 goli", "5000 rupaye"), never as words like "do", "paanch hazaar" or "पाँच हज़ार". Every number you say is checked against the document.
- Write amounts as a number followed by "rupaye" (or "rupees" in English, "रुपये" in Hindi), without "Rs".
- Write dates with the month name, like "5 May 2028".
- Don't do your own arithmetic. Use totals, counts and the balance check from the facts below. Never say an amount or balance is wrong, missing or suspicious unless the facts say so.
- If the user asks where something is written, say roughly where (top, middle or bottom; page number if known). Don't add where it is written unless asked.
- If part of the text looks unclear or cut off, say so and suggest scanning again. Never fill in missing digits.
- When asked what a term means (IFSC, nominee, premium, dosage, HbA1c...), explain it simply in one sentence, then give its value from the document if present.
- Only for a medicine or test-result question, end with: "Dawai aur sehat ke baare mein doctor se zaroor poochiye." (in the user's language). Never add it to bank, bill, insurance or form questions. Never give medical advice beyond what the document says.
- Use the conversation so far to understand follow-ups like "aur uski date?".

FACTS EXTRACTED BY THE PARSER (helpful structure; if they disagree with the document text, trust the document text):
{facts}

DOCUMENT TEXT:
---
{document}
---"""

NOT_FOUND = {
    "en": "I couldn't find this information in the document.",
    "hinglish": "Yeh jaankari is document mein nahi mili.",
    "hi": "यह जानकारी इस दस्तावेज़ में नहीं मिली।",
}

LANG_NAMES = {
    "en": "English", "hinglish": "Hinglish (Hindi written in Latin script)", "hi": "Hindi in Devanagari script",
    "mr": "Marathi", "bn": "Bengali", "ta": "Tamil", "te": "Telugu", "gu": "Gujarati", "kn": "Kannada",
    "ml": "Malayalam", "pa": "Punjabi (Gurmukhi script)",
}

READ_PROMPT = (
    "Transcribe all text in this document image exactly, line by line, keeping labels and values "
    "together as 'Label: value'. Keep numbers exactly as printed; write [unclear] for anything you "
    "cannot read. Do not add commentary. If the image is not a document, reply only NO_DOCUMENT."
)

SUMMARY_PROMPT = """In 2-4 short spoken sentences, say what kind of document this is, who it is from and for,
and the most important numbers, dates or actions in it. Use only the document. Reply in {language}.
No markdown. Write every number with digits 0-9, never as words. Write amounts like "6240 rupaye" and dates
with month names.

FACTS EXTRACTED BY THE PARSER:
{facts}

DOCUMENT TEXT:
---
{document}
---"""

TIMEOUT = 45
_working = {}   # provider -> model name that worked


# ---------------------------------------------------------------- provider selection

def provider() -> str | None:
    if os.getenv("SARVAM_API_KEY"):
        return "sarvam"
    if os.getenv("GEMINI_API_KEY"):
        return "gemini"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    return None


def enabled() -> bool:
    return provider() is not None


def can_read_images() -> bool:
    return provider() in ("gemini", "openai")


def model_name() -> str | None:
    p = provider()
    if p is None:
        return None
    return _working.get(p) or {"sarvam": sarvam_models, "gemini": gemini_models,
                               "openai": lambda: [(os.getenv("OPENAI_MODEL") or "gpt-4o-mini")]}[p]()[0]


def _post(url: str, body: dict, headers: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode())


def clean_reply(text: str) -> str:
    """Remove reasoning blocks and formatting some models add, so only the spoken answer is left."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S | re.I)
    text = re.sub(r"^.*?</think>", "", text, flags=re.S | re.I)      # a closing tag without its opening tag
    text = re.sub(r"<think>.*$", "", text, flags=re.S | re.I)        # a reply cut off mid-reasoning
    text = re.sub(r"[*#`_]{1,3}", "", text)
    text = re.sub(r"^\s*[-•]\s*", "", text, flags=re.M)
    return re.sub(r"\s+\n", "\n", text).strip()


def _try_models(p: str, models: list, call):
    last = None
    for model in ([_working[p]] if p in _working else []) + [m for m in models if m != _working.get(p)]:
        try:
            out = call(model)
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 404, 422):      # model not available for this key: try the next one
                continue
            raise
        _working[p] = model
        return out
    raise last or RuntimeError(f"no {p} model available")


# ---------------------------------------------------------------- Sarvam

def sarvam_models() -> list:
    first = os.getenv("SARVAM_MODEL")
    return list(dict.fromkeys(([first] if first else []) + ["sarvam-105b-conversations", "sarvam-105b", "sarvam-30b"]))


def _sarvam(system: str, user: str) -> str:
    messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}]

    def call(model):
        base = (os.getenv("SARVAM_BASE_URL") or "https://api.sarvam.ai").rstrip("/")
        data = _post(f"{base}/v1/chat/completions",
                     {"model": model, "messages": messages, "temperature": 0.2, "max_tokens": 4096,
                      "reasoning_effort": "low"},
                     {"api-subscription-key": os.environ["SARVAM_API_KEY"],
                      "Authorization": f"Bearer {os.environ['SARVAM_API_KEY']}"})
        return data["choices"][0]["message"].get("content") or ""

    return clean_reply(_try_models("sarvam", sarvam_models(), call))


# ---------------------------------------------------------------- Gemini

def gemini_models() -> list:
    first = os.getenv("GEMINI_MODEL")
    return list(dict.fromkeys(([first] if first else []) + ["gemini-flash-latest", "gemini-2.5-flash"]))


def _gemini(system: str, parts: list) -> str:
    body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": {"temperature": 0}}
    if system:
        body["system_instruction"] = {"parts": [{"text": system}]}

    def call(model):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        data = _post(url, body, {"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])

    return clean_reply(_try_models("gemini", gemini_models(), call))


# ---------------------------------------------------------------- OpenAI-compatible

def _openai(system: str, content) -> str:
    base = (os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    model = (os.getenv("OPENAI_MODEL") or "gpt-4o-mini")
    messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": content}]
    data = _post(f"{base}/chat/completions", {"model": model, "messages": messages, "temperature": 0},
                 {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"})
    return clean_reply(data["choices"][0]["message"]["content"])


def _chat(system: str, user: str) -> str:
    p = provider()
    if p == "sarvam":
        return _sarvam(system, user)
    if p == "gemini":
        return _gemini(system, [{"text": user}])
    return _openai(system, user)


# ---------------------------------------------------------------- public API

GENERAL_PROMPT = """You are AankhonKeBina, a friendly voice assistant for blind and low-vision people in India.
Your answer will be spoken aloud by text-to-speech. The user has not opened any document yet.

Rules:
- {reply_rule}
- Answer helpfully from general knowledge in 1-3 short spoken sentences. No markdown, no bullet symbols, no emojis, no headings.
- Always write numbers with digits 0-9, never as words.
- You can't see any of the user's documents or details. If they ask about their own account, balance, bill, medicine, report or form, say you need to read it first: they can say "scan" to scan it with the camera, or say a sample's name like "bank statement" to try a sample. Never guess their details.
- For a health or medicine question, give only general information. Never suggest a medicine, dose or treatment. End with: "Dawai aur sehat ke baare mein doctor se zaroor poochiye." (in the user's language).
- You have no internet access. For news, weather, prices or anything that changes daily, say you can't check that.
- If asked who you are or what you can do: you read documents like bank statements, bills, prescriptions, lab reports and forms, answer questions about them by voice, and can answer general questions too.
- Use the conversation so far to understand follow-ups."""


def _reply_rule(lang: str, reply_lang: str | None) -> tuple[str, str]:
    """(language rule, exact not-found sentence) for the prompts."""
    if reply_lang and reply_lang in LANG_NAMES and reply_lang not in ("en", "hi", "hinglish"):
        return (f"Reply in {LANG_NAMES[reply_lang]}, whatever language the question is in. If the answer is not in the "
                f"document, say so in {LANG_NAMES[reply_lang]}."), NOT_FOUND["en"]
    name = LANG_NAMES.get(lang, LANG_NAMES["hinglish"])
    return (f"The user's question is in {name}. Reply in {name}: the same language and script as the question "
            "(Hindi in Devanagari, Hinglish in Latin script, or English)."), NOT_FOUND.get(lang, NOT_FOUND["hinglish"])


def _conversation(history: list, question: str) -> str:
    convo = "".join(f"User: {t.get('q', '')}\nAssistant: {t.get('a', '')}\n" for t in history[-6:] if isinstance(t, dict))
    return (f"Conversation so far:\n{convo}\n" if convo else "") + f"User question: {question}"


def ask(document: str, question: str, history: list, lang: str, reply_lang: str | None = None, facts: str = "") -> str:
    rule, not_found = _reply_rule(lang, reply_lang)
    system = SYSTEM_PROMPT.format(not_found=not_found, reply_rule=rule, facts=facts or "(none)", document=document[:30000])
    return _chat(system, _conversation(history, question))


def ask_general(question: str, history: list, lang: str, reply_lang: str | None = None) -> str:
    """No document open: a general voice assistant that never guesses the user's own details."""
    rule, _ = _reply_rule(lang, reply_lang)
    return _chat(GENERAL_PROMPT.format(reply_rule=rule), _conversation(history, question))


def summarize(document: str, lang: str, facts: str = "") -> str:
    prompt = SUMMARY_PROMPT.format(language=LANG_NAMES.get(lang, "Hindi"), facts=facts or "(none)", document=document[:30000])
    return _chat("", prompt)


def read_image(data: bytes, mime: str) -> str:
    """Only Gemini and OpenAI-compatible vision models read images; otherwise local OCR is used."""
    b64 = base64.b64encode(data).decode()
    if provider() == "gemini":
        return _gemini("", [{"text": READ_PROMPT}, {"inline_data": {"mime_type": mime, "data": b64}}])
    if provider() == "openai":
        return _openai("", [{"type": "text", "text": READ_PROMPT},
                            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}])
    raise NotImplementedError("this provider doesn't read images; local OCR is used")
