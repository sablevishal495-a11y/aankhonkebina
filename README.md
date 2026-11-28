# AankhonKeBina — voice-first document assistant

**Theme:** Everyday access for all · **Build for Bharat (Scaler × Wispr Flow)**

> Nobody should need eyesight to understand their own documents.

AankhonKeBina ("without eyes") lets blind and low-vision people in India understand their own documents by **speaking**. Scan or upload a bank statement, prescription or government form, then ask in Hindi, English or Hinglish:

- "Mera account number kya hai?"
- "Total kitna kharcha hua?"
- "Is dawai ki expiry date kya hai?"
- "Is form mein kya-kya bharna hai?"
- "Is document ko simple Hindi mein samjhao."

The app finds the answer in the document and **speaks it back**: account numbers digit by digit, amounts in rupees, dates with month names, and dosages like `1-0-1` as "subah 1 aur raat 1 goli". If something isn't in the document, it says *"Yeh jaankari is document mein nahi mili"* instead of guessing.

## Two ways to run

| | **Without a key** (default) | **AI mode with Sarvam AI** (one key) |
|---|---|---|
| Answering | Built-in parser for common questions | **sarvam-105b-conversations** answers *any* question about the document, using the parser's facts, plus general questions (even with no document open), marked as general information |
| Listening | Browser speech recognition | **Saaras** speech-to-text (Hinglish and 22 Indian languages) |
| Speaking | Browser voice | **Bulbul** natural Indian voice |
| Safety | Answers only from the document | Plus: every AI number is checked against the document, and the parser wins if they disagree |

Setup takes about 5 minutes; see **[docs/AI_MODE.md](docs/AI_MODE.md)**. Judges can run everything without a key.

## Documents it understands (no API key needed)

| Document | Ask things like |
|---|---|
| Bank statement (table of transactions) | account number, IFSC, balance, total spent or received, "electricity bill kitna tha?", "Ramesh ne kitna bheja?" |
| Electricity bill | amount to pay, due date, units used, consumer number |
| Insurance premium notice | premium, due date, grace period, nominee, sum assured, policy number |
| Doctor's prescription | which medicines, how to take each one (1-0-1, after food, for N days), diagnosis, advice, next visit |
| Medicine strip label | expiry date, MRP, batch number, dosage |
| Lab test report | any test's value and normal range, "kya sab normal hai?" |
| Government form | which details to fill, which documents to attach, last date, where to submit |

It reads **real layouts**: tables, several fields on one line, labels without colons, values on the next line, and common OCR slips. Bank amounts are cross-checked against the running balance column, so a misread amount gets corrected. If a value can't be read clearly, it asks for a re-scan instead of guessing.

## Also built in

- **Explains difficult terms.** "IFSC kya hota hai?", "nominee ka matlab?", "1-0-1 ka matlab?", "HbA1c kya hota hai?" get a plain explanation, plus that value from the document. About 35 banking, bill, insurance, health and form terms are covered.
- **Follow-up questions, even without a key.** "Electricity bill kitna tha?" → "aur uski date?"; "Metformin kaise leni hai?" → "aur amlodipine?"
- **10 languages.** Hindi, English and Hinglish work everywhere. Marathi, Bengali, Tamil, Telugu, Gujarati, Kannada, Malayalam and Punjabi work in AI mode, for speech in, answers and speech out. Without a key, those languages get answers in Hindi or English, and the app says so.
- **Installable on Android.** In Chrome, use **Install app** (or menu → *Add to Home screen*). It opens full-screen from the home screen like a native app. Documents and answers are never cached.

## The core flow (works end to end)

1. Tap anywhere to start and hear the welcome message.
2. **Scan** with the live camera, which gives spoken guidance ("too dark", "left side is cut off, move left", "hold steady") and takes the photo automatically once the frame is good. You can also **upload** a photo or PDF, or pick one of 7 **sample documents** (fake data) by tapping it or just saying its name ("bijli ka bill", "डॉक्टर का पर्चा").
3. Hear a one-line summary of the document.
4. Press **Ask** (or Space) and speak. The answer is spoken aloud and shown in large text.
5. Ask follow-ups, or say "dobara bolo" (repeat), "dheere bolo" (slower), "naya document" (new), or "delete karo" (delete).

## Run it (no keys needed)

### With Docker (recommended)

```bash
docker compose up --build
```

Or without Compose:

```bash
docker build -t aankhonkebina .
docker run -p 8000:8000 aankhonkebina
```

Open **http://localhost:8000** in **Google Chrome** (or Edge). Chrome's built-in speech recognition supports Hindi (hi-IN).

### Without Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# For photo uploads in demo mode, install Tesseract with Hindi:
#   Ubuntu: sudo apt install tesseract-ocr tesseract-ocr-hin poppler-utils
#   macOS:  brew install tesseract tesseract-lang poppler
uvicorn app.main:app --port 8000
```

The sample documents and voice Q&A work even without Tesseract.

## Demo mode vs AI mode

| | Demo mode (default) | AI mode (optional) |
|---|---|---|
| Needs a key? | **No** | Yes: Sarvam AI (recommended), Gemini or OpenAI-compatible |
| Reading photos | Tesseract OCR (English + Hindi), runs locally | AI vision model, plus local OCR as fallback |
| Answering | Built-in engine for common questions in Hindi, Hinglish and English | Sarvam (or Gemini/OpenAI) model, given the document text plus the parser's facts |
| If the AI fails | n/a | Falls back to demo mode automatically |

To enable AI mode, copy `.env.example` to `.env`, add **one** key, and restart. Full steps are in **[docs/AI_MODE.md](docs/AI_MODE.md)**. The badge at the top of the page shows which mode is running.

**In AI mode every number in an AI answer is checked against the document.** If the AI says a number that isn't in the document, the app doesn't speak it and gives the built-in engine's answer instead.

## Safety rules (both modes)

- Answers come **only** from the document text. Nothing is guessed or invented.
- Missing information → "Yeh jaankari is document mein nahi mili."
- IDs and account numbers are read digit by digit in groups of four.
- Blurry, dark or empty photos get spoken retake guidance.
- Medicine answers always end with "Dawai ke baare mein doctor se zaroor poochiye."

## Accessibility

- Three very large buttons (Scan, Ask, Repeat), a high-contrast dark theme and 20px+ text.
- Works with TalkBack, VoiceOver and NVDA: every control is labelled, and status and answers are announced through `aria-live` regions.
- Keyboard: **Space** = ask, **R** = repeat, **N** = new document, **D** = delete.
- Beeps when listening starts and stops; the mic button pulses while listening.
- If the microphone is blocked or unsupported, the user can type a question and still hears the spoken answer.
- Hindi and English interface, plus a language menu at top right.
- The privacy promise is spoken in the welcome message.

## Privacy

The server stores nothing: no database, no files written. The document text lives only in the browser tab's memory and is sent along with each question. "Delete document" clears it immediately. In AI mode, document text is sent to the chosen AI provider to answer the question.

## Test files

`sample_docs/` has realistic photos (tilted, shadowed, on a table) and PDFs of every sample, plus `dark_photo.jpg` to demo the retake guidance. Upload them with **Upload a file** to test the full scan path. To regenerate them, run `python tools/make_sample_docs.py`.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

74 tests cover the acceptance cases on every document type, including AI mode with the Sarvam API mocked (request format, fact passing, invented-number rejection including wrong doses and amounts in words, model fallback, speech endpoints). That includes end-to-end OCR of the realistic photos and PDFs, correcting a misread amount from the running balance, refusing to guess an unreadable lab value, "not found" instead of guessing, language matching, dark-photo guidance, and starting with no keys. The OCR tests are skipped if Tesseract isn't installed.

## Project structure

```
app/
  main.py      # web server and API routes (Starlette)
  engine.py    # keyless Q&A engine: intents, extraction, speech formatting
  reader.py    # OCR, PDF text, photo quality checks
  llm.py       # AI mode: Sarvam / Gemini / OpenAI-compatible chat, with parser facts
  speech.py    # Sarvam Saaras speech-to-text and Bulbul text-to-speech
  glossary.py  # plain-language explanations of ~35 document terms
  samples.py   # 7 realistic sample documents with fake data
  static/      # index.html, app.js (Web Speech API), style.css
tests/         # pytest acceptance tests (engine, API, OCR on photos)
sample_docs/   # realistic test photos and PDFs (fake data)
tools/         # script that generates sample_docs/
docs/          # AI mode setup, demo video script
Dockerfile, docker-compose.yml, .env.example
```

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Status and mode (`demo` / `ai`) |
| GET | `/api/samples` | List the sample documents |
| GET | `/api/samples/{id}?lang=hi\|en\|hinglish` | A sample's text and spoken summary |
| POST | `/api/document?lang=…` | Upload a photo or PDF (`file`); returns text and summary, or retake guidance |
| POST | `/api/ask` | `{text, question, history, lang}` → `{answer, speech, lang, source}` |
| POST | `/api/stt?lang=hi` | Recorded question (`audio`) → `{transcript}` (Sarvam Saaras; needs the key) |
| POST | `/api/tts` | `{text, lang, pace}` → `{audios: [base64 wav]}` (Sarvam Bulbul; needs the key) |

## Known limits

- Voice input needs a browser with the Web Speech API (Chrome or Edge). Other browsers use the typed fallback.
- The live camera needs `localhost` or HTTPS. Elsewhere, Scan opens the phone's camera app instead.
- Demo mode understands common document questions. Open-ended questions work best in AI mode.
- Handwriting and very poor photos need AI mode.

## License

MIT
