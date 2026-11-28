# 3-minute demo video script

Record in **Chrome** with **system audio on**, so the app's spoken answers are in the video. A phone-width window looks best (DevTools → device toolbar), or record the Android emulator. Keep `sample_docs/` open in a file window for the upload step.

| Time | On screen | What you say / do |
|---|---|---|
| 0:00–0:15 | App start screen | "Millions of blind and low-vision people in India depend on someone else to read their bank statements, prescriptions and bills. AankhonKeBina lets them understand their own documents by speaking." |
| 0:15–0:25 | Tap the start screen | Let the welcome message play. Point at the **Demo mode** badge: "No API key. Everything runs locally." |
| 0:25–1:00 | **Upload a file** → `sample_docs/bank_photo.jpg` | "This is a photo of a real-style bank statement." Let the summary play. Press **Ask** and say **"Account number kya hai?"** (digits read one by one), then **"Electricity bill kitna tha?"** |
| 1:00–1:15 | Same document | Ask **"Mera PAN number kya hai?"** → "Yeh jaankari is document mein nahi mili." Say: "It never guesses." |
| 1:15–1:45 | Pick **Doctor's prescription** | Ask **"Metformin kaise leni hai?"** → "subah 1 aur raat 1 goli, khane ke baad, 30 din tak". Say: "It turns doctor shorthand like 1-0-1 into plain words." |
| 1:45–2:05 | Pick **Blood test report** | Ask in Hindi: **"क्या सब नॉर्मल है?"** → lists what's high or low, plus the doctor reminder. |
| 2:05–2:30 | Press **Scan document** (live camera, on a phone or the emulator) | Point the camera at a printed sample, partly off-screen. Let it say "left side is cut off…", then "hold still… taking the photo". |
| 2:30–2:45 | Upload `sample_docs/dark_photo.jpg` | It says the photo is too dark and how to retake it. |
| 2:45–3:00 | Closing slide | "Nobody should need eyesight to understand their own documents. It runs with one command: docker compose up." |

## Tips

- Practise once. Press **Ask**, wait for the beep, then speak clearly.
- If the room is noisy, type the question in the box. The answer is still spoken.
- Upload to YouTube as **Unlisted**, titled "AankhonKeBina – voice-first document assistant (Build for Bharat)".
- Keep it under **3:00**. Cut the dark-photo step if you're over.
