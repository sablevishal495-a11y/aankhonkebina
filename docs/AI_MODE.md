# Turning on AI mode (optional)

AankhonKeBina works fully **without** any key (demo mode). AI mode adds:

- better reading of messy photos, handwriting and unusual layouts (the AI reads the image directly)
- answers to open-ended questions the built-in engine doesn't recognise
- spoken summaries for document types the engine doesn't know

## Safety stays on in AI mode

- The AI is told to answer **only** from the document text.
- **Every number in an AI answer is checked against the document.** If the AI says a number that isn't in the document, the app doesn't speak it and gives the built-in engine's answer instead.
- If the AI service fails or is slow, the app falls back to demo mode automatically.

## Set up with Google Gemini (about 5 minutes)

1. Go to **Google AI Studio** (aistudio.google.com), sign in with a Google account, and click **Get API key → Create API key**.
2. In the project folder, copy `.env.example` to a new file named `.env`.
3. Paste the key after `GEMINI_API_KEY=`.
4. Restart the app (`docker compose up --build`, or restart `uvicorn`).
5. The badge at the top of the page now says **AI mode**. `http://localhost:8000/api/health` shows the model in use.

The app tries `GEMINI_MODEL` if you set one, then Google's `gemini-flash-latest` alias, then `gemini-2.5-flash`. Set `GEMINI_MODEL` in `.env` to pin a specific model.

**Privacy note:** on Google's free tier, Google may use the content you send to improve its products. Use the **sample documents** for demos and testing, not real personal documents. For real users, use a paid tier or keep demo mode, which never sends anything to an outside service.

## Any OpenAI-compatible service instead

Set `OPENAI_API_KEY`, plus `OPENAI_MODEL` and `OPENAI_BASE_URL` if needed, in `.env`. Use only one provider at a time.

## Never commit `.env`

`.env` is listed in `.gitignore`. Check `git status` before pushing and make sure `.env` isn't listed.
