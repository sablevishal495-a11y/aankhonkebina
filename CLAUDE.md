# AankhonKeBina: context for Claude Code

Voice-first document assistant for blind and low-vision people in India. Built for the **Build for Bharat (Scaler × Wispr Flow) hackathon, "India runs on voice"**, theme *Everyday access for all*. Team of 3; **Yachika Rane (lead) submits**.

## Hackathon status (Round 2: build)
- **Deadline: 30 Nov 2026, 11:59 PM IST.** Submit: public GitHub code that **starts without secret keys**, a YouTube demo (≤3 min), a pitch deck PDF (problem, users, dependencies, launch plan), and optionally a live link (bonus; must work until 2 Dec).
- Round 1 (idea, prompt, impact) is done.
- The pitch deck lives in Claude (artifact). Its last slide still needs the **YouTube link**; then export it as a PDF.
- The hackathon's "Docker template" rule was never checked. Read the "See all rules" page on the dashboard and align the repo if needed.

## Open tasks
1. **Test AI mode with a real Sarvam key** (`SARVAM_API_KEY` in `.env`). It's tested only against a mock API so far (`tests/test_ai.py`, plus a manual browser run against a fake server). Check that `/api/health` shows `provider: sarvam, stt: true, tts: true`, then run a voice question end to end. Likely things to adjust: STT/TTS model names or fields in `app/speech.py` (`STT_MODELS`, `TTS_MODELS`, `target_language_code` vs `language_code`), and the chat model names in `app/llm.py`.
2. **Voice input on the user's Windows laptop.** It didn't hear him in Edge. Use Chrome, or Sarvam STT, which records in the browser and transcribes on the server. The app now shows a specific error message for each failure.
3. Record the demo video (`docs/DEMO_SCRIPT.md`).
4. Optional: deploy a live link (Render or Railway, Docker).

## Run and test
```bash
pip install -r requirements-dev.txt          # Tesseract with Hindi is needed for photo OCR (Docker includes it)
uvicorn app.main:app --port 8000             # open http://localhost:8000 in Chrome
python -m pytest -q                          # 43 tests; OCR tests skip without Tesseract
docker compose up --build                    # same app with OCR included
```
On Windows, if port 8000 is busy: `netstat -ano | findstr :8000`, then `taskkill /PID <pid> /F`.

## Architecture
- `app/engine.py`: keyless parser and Q&A engine. Handles real layouts (tables, several fields per line, OCR slips), bank transactions cross-checked against the running balance, lab tests, 1-0-1 dosage, Hindi/Hinglish/English intents, follow-ups via history, and `facts()` for the AI.
- `app/glossary.py`: plain-language explanations of ~35 terms ("IFSC kya hota hai?").
- `app/llm.py`: AI mode. **Sarvam** (`sarvam-30b`, then `sarvam-105b`) first, then Gemini, then OpenAI-compatible. Gets the document text plus the parser's facts.
- `app/speech.py`: Sarvam Saaras STT and Bulbul TTS.
- `app/main.py`: Starlette API (`/api/ask`, `/api/document`, `/api/samples`, `/api/stt`, `/api/tts`, `/api/health`). `answer_question()` holds the AI-vs-parser decision logic.
- `app/reader.py`: OCR (Tesseract, English first and Hindi only when the page really has Hindi), PDF text, photo quality checks.
- `app/static/`: single-page app (Web Speech API fallback, MediaRecorder for Sarvam STT, live camera guidance, PWA).
- `sample_docs/`: realistic photos and PDFs with fake data (`tools/make_sample_docs.py` regenerates them).

## Rules to keep
- **The app must start and work with no API key.** Judges run it that way.
- **Never speak a number that isn't in the document** (`numbers_check_out` in `main.py`). Never guess unreadable values; ask for a re-scan.
- Health answers end with the doctor reminder. Never give medical advice beyond what the document says.
- All sample data is fake. Never commit `.env` or real documents.
- Accessibility first: large buttons, ARIA live regions, every result spoken, keyboard shortcuts (Space / R / N / D).
- Add or update tests in `tests/` for any engine change.
