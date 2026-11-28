# AankhonKeBina: context for Claude Code

Voice-first document assistant for blind and low-vision people in India. Built for the **Build for Bharat (Scaler × Wispr Flow) hackathon, "India runs on voice"**, theme *Everyday access for all*.

## Run and test
```bash
pip install -r requirements-dev.txt          # Tesseract with Hindi is needed for photo OCR (Docker includes it)
uvicorn app.main:app --port 8000             # open http://localhost:8000 in Chrome
python -m pytest -q                          # 74 tests; OCR tests skip without Tesseract
docker compose up --build                    # same app with OCR included
```
On Windows, if port 8000 is busy: `netstat -ano | findstr :8000`, then `taskkill /PID <pid> /F`.

## Architecture
- `app/engine.py`: keyless parser and Q&A engine. Handles real layouts (tables, several fields per line, OCR slips), bank transactions cross-checked against the running balance, lab tests, 1-0-1 dosage, Hindi/Hinglish/English intents, follow-ups via history, and `facts()` for the AI.
- `app/glossary.py`: plain-language explanations of ~35 terms ("IFSC kya hota hai?").
- `app/llm.py`: AI mode. **Sarvam** (`sarvam-105b-conversations`, about 1 s per answer, then the slower reasoning model `sarvam-105b`) first, then Gemini, then OpenAI-compatible. Gets the document text plus the parser's facts.
- `app/speech.py`: Sarvam Saaras STT (`saaras:v4`) and Bulbul TTS (`bulbul:v4-flash`), checked against the real API on 28 Nov 2026.
- `app/main.py`: Starlette API (`/api/ask`, `/api/document`, `/api/samples`, `/api/stt`, `/api/tts`, `/api/health`). `answer_question()` holds the AI-vs-parser decision logic.
- `app/reader.py`: OCR (Tesseract, English first and Hindi only when the page really has Hindi), PDF text, photo quality checks.
- `app/static/`: single-page app (Web Speech API fallback, MediaRecorder for Sarvam STT, live camera guidance, PWA).
- `sample_docs/`: realistic photos and PDFs with fake data (`tools/make_sample_docs.py` regenerates them).

## Rules to keep
- **The app must start and work with no API key.** Judges run it that way.
- **Never speak a number that isn't in the document** in a document answer (`numbers_check_out` in `main.py` compares every number whole, including small ones like doses). Never guess unreadable values; ask for a re-scan.
- Health answers end with the doctor reminder. Never give medical advice beyond what the document says.
- **General questions (AI mode only)** are answered from general knowledge and labelled `source: "general"`. The user's own details are never answered that way: `answer_question()` falls back to the parser when it sees a document intent, and `ask_general()` tells the user to scan first. General health answers: no medicine, dose or treatment, plus the doctor reminder.
- Samples announce that their data is fake. A question like "mera bijli ka bill kitna hai?" must never open a sample (`matchCommand()` in `app.js`).
- All sample data is fake. Never commit `.env` or real documents.
- Accessibility first: large buttons, ARIA live regions, every result spoken, keyboard shortcuts (Space / R / N / D).
- Add or update tests in `tests/` for any engine change.
