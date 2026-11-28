# AI mode with Sarvam AI (recommended)

AankhonKeBina runs fully **without** a key, using the built-in parser. Adding a **Sarvam AI** key turns it into a full AI assistant built on Indian-language models:

| Part | Sarvam model | What it does in the app |
|---|---|---|
| Brain | **sarvam-105b-conversations** (about 1 second per answer; falls back to sarvam-105b) | Answers *any* question about the document: "Sabse bada kharcha kaunsa tha?", "Is bill mein kuch galat lag raha hai?", "Mujhe agle mahine kya karna hai?" |
| Ears | **Saaras** speech-to-text | Your question is recorded in the browser and transcribed by Sarvam, which handles Hindi, Hinglish and 22 Indian languages. This works even where the browser's own recognition doesn't (for example Edge). |
| Voice | **Bulbul** text-to-speech | Answers and summaries are spoken in a natural Indian voice. |

## General questions

In AI mode you can ask anything, even with no document open: "UPI kaise kaam karta hai?", "Bharat ki rajdhani kya hai?". These answers come from the model's general knowledge and are marked **"Answer from general knowledge, not from your document"**.

- Questions about **your own** details ("mera balance kitna hai?") are never answered from general knowledge. With no document open, the app asks you to scan it first; with a document open, the parser's answer is used.
- General health questions get general information only, never a medicine, dose or treatment, and end with the doctor reminder.
- The model has no internet access, so it says so for news, weather or prices.
- Without a key, the app still explains terms like "IFSC kya hota hai?" with no document open.

## How it stays accurate (hybrid design)

1. The **built-in parser reads the document first**: fields, bank transactions (cross-checked against the running balance), lab tests with normal ranges, and medicines with 1-0-1 dosage.
2. Sarvam's model gets those **structured facts plus the full document text**, and is told to answer only from the document.
3. **Every number in the AI's answer is checked against the document.** If it says a number that isn't there, the app speaks the parser's answer instead.
4. If the AI says "not found" but the parser found the answer for certain, the parser's answer is used.
5. If Sarvam is down or slow, the parser answers, and the browser's voice and speech recognition take over.

The answer card shows **"Answer from AI"** or **"Answer from the document"**, so you always know which answered.

## Setup (about 5 minutes)

1. Sign up at **https://indus.sarvam.ai/key-management** and create an API key. New accounts get free credits.
2. In the project folder, copy `.env.example` to `.env` and paste the key after `SARVAM_API_KEY=`. Both Docker and `uvicorn` read this file.
3. Restart the app (`docker compose up --build`, or restart `uvicorn`).
4. The badge at the top now says **AI mode · Sarvam AI (sarvam-105b-conversations)**. `http://localhost:8000/api/health` should show `"provider": "sarvam", "stt": true, "tts": true`.

Optional settings in `.env`: `SARVAM_MODEL=sarvam-105b` for the reasoning model (10 seconds or more per answer), `SARVAM_TTS_SPEAKER=kavya_hi_conversational` for another voice.

## Cost and privacy

- Speech-to-text and text-to-speech use your free credits as you go. Check usage in the Sarvam dashboard.
- In AI mode, the document text and your question are sent to Sarvam to get the answer. **For demos, use the sample documents**, not real personal documents.
- Without a key, nothing leaves your computer: OCR, answers and voice all run locally or in the browser.

## Other providers

`GEMINI_API_KEY` (Google Gemini, which can also read photos directly) or `OPENAI_API_KEY` (any OpenAI-compatible service) also work. With several keys set, Sarvam is used first. Speech-to-text and natural voices need the Sarvam key.

## Never commit `.env`

`.env` is in `.gitignore`. Run `git status` before pushing and make sure `.env` isn't listed.
