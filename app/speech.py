"""Sarvam AI speech: Saaras speech-to-text and Bulbul text-to-speech (optional, needs SARVAM_API_KEY).

Without a key the browser's own speech recognition and voices are used instead.
Only the Python standard library is used for HTTP.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
import uuid

TIMEOUT = 40
STT_MODELS = ["saaras:v4", "saaras:v3", "saarika:v2.5"]
TTS_MODELS = ["bulbul:v4-flash", "bulbul:v3", "bulbul:v2"]
TTS_CHUNK = 450                      # characters per request; long answers are split at sentence ends
SAMPLE_RATE = 16000                  # smaller WAV clips, so they arrive and start playing sooner
_working = {}

LANG_CODES = {"hi": "hi-IN", "hinglish": "hi-IN", "en": "en-IN", "mr": "mr-IN", "bn": "bn-IN", "ta": "ta-IN",
              "te": "te-IN", "gu": "gu-IN", "kn": "kn-IN", "ml": "ml-IN", "pa": "pa-IN"}


def base() -> str:
    return (os.getenv("SARVAM_BASE_URL") or "https://api.sarvam.ai").rstrip("/")


def enabled() -> bool:
    return bool(os.getenv("SARVAM_API_KEY"))


def _key() -> dict:
    return {"api-subscription-key": os.environ["SARVAM_API_KEY"]}


def _multipart(fields: dict, file_field: str, filename: str, content: bytes, content_type: str):
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
                 f"Content-Type: {content_type}\r\n\r\n".encode() + content + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _send(req) -> dict:
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode())


def transcribe(audio: bytes, filename: str, content_type: str, lang: str | None = None) -> dict:
    """Audio (webm/ogg/wav/mp3, up to 30 s) -> {"transcript", "language_code"}. lang None = auto-detect."""
    code = LANG_CODES.get(lang or "", "unknown")
    last = None
    order = ([_working["stt"]] if "stt" in _working else []) + [m for m in STT_MODELS if m != _working.get("stt")]
    for model in order:
        fields = {"model": model, "language_code": code}
        if model.startswith("saaras"):
            fields["mode"] = "transcribe"
        body, ctype = _multipart(fields, "file", filename or "audio.webm", audio, content_type or "audio/webm")
        req = urllib.request.Request(f"{base()}/speech-to-text", data=body, method="POST",
                                     headers={"Content-Type": ctype, **_key()})
        try:
            data = _send(req)
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 404, 422) and "model" in (e.read().decode(errors="ignore") or "model").lower():
                continue
            raise
        _working["stt"] = model
        return {"transcript": (data.get("transcript") or "").strip(), "language_code": data.get("language_code")}
    raise last or RuntimeError("no speech-to-text model available")


def split_for_tts(text: str, limit: int = TTS_CHUNK) -> list:
    sentences = re.split(r"(?<=[.!?।])\s+", text.strip())
    chunks, cur = [], ""
    for s in sentences:
        while len(s) > limit:                       # a very long sentence: split at a comma or space
            cut = max(s.rfind(",", 0, limit), s.rfind(" ", 0, limit))
            cut = cut if cut > 0 else limit
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(s[:cut].strip())
            s = s[cut:].strip(" ,")
        if len(cur) + len(s) + 1 > limit and cur:
            chunks.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        chunks.append(cur)
    return [c for c in chunks if c]


def synthesize(text: str, lang: str, pace: float = 1.0) -> list:
    """Text -> list of base64 WAV clips (one per chunk), in order."""
    code = LANG_CODES.get(lang, "hi-IN")
    speaker = os.getenv("SARVAM_TTS_SPEAKER")      # unset = the model's default voice (names differ per model)
    clips = []
    for chunk in split_for_tts(text):
        clips.extend(_tts_one(chunk, code, speaker, max(0.5, min(2.0, pace))))
    return clips


def _tts_one(text: str, code: str, speaker: str | None, pace: float) -> list:
    """The first request shape Sarvam accepts is remembered, so later answers need one request each."""
    last = None
    templates = [_working["tts_body"]] if "tts_body" in _working else []
    for model in TTS_MODELS:
        full = {"language_code": code, "model": model, "pace": pace, "speech_sample_rate": SAMPLE_RATE}
        if speaker:
            templates.append({**full, "speaker": speaker})
        templates.append(full)
        templates.append({"language_code": code, "model": model})          # default voice and pace
        templates.append({"target_language_code": code, "model": model})   # older API field name
    for template in templates:
        body = {**template, "text": text}
        for key in ("language_code", "target_language_code"):
            if key in body:
                body[key] = code
        if "pace" in body:
            body["pace"] = pace
        req = urllib.request.Request(f"{base()}/text-to-speech", data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", **_key()})
        try:
            data = _send(req)
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 404, 422):
                continue
            raise
        _working["tts"] = body["model"]
        _working["tts_body"] = template
        return list(data.get("audios") or [])
    raise last or RuntimeError("no text-to-speech model available")
