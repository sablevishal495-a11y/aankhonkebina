/* AankhonKeBina – voice-first document assistant (frontend).
 * Speech-to-text and text-to-speech use the browser's Web Speech API.
 * The document text stays in this tab's memory only; nothing is saved.
 */
(() => {
  "use strict";

  // ---------------------------------------------------------------- strings
  const S = {
    hi: {
      tagline: "आँखों के बिना भी अपने दस्तावेज़ समझिए।",
      langBtn: "English",
      langHelp: "भाषा बदलें",
      docHeading: "मौजूदा दस्तावेज़",
      scan: "दस्तावेज़ स्कैन करें",
      ask: "बोलकर पूछें",
      listening: "सुन रहा हूँ… दोबारा दबाकर रोकें",
      repeat: "दोबारा सुनें",
      samples: "नमूना दस्तावेज़ (टेस्ट के लिए)",
      typeLabel: "या अपना सवाल लिखें",
      send: "पूछें",
      conversation: "बातचीत",
      settings: "सेटिंग",
      speed: "बोलने की गति:",
      slow: "धीमी",
      normal: "सामान्य",
      fast: "तेज़",
      upload: "फ़ाइल अपलोड करें (फ़ोटो या PDF)",
      delete: "दस्तावेज़ डिलीट करें",
      shortcuts: "कीबोर्ड: स्पेस = पूछें, R = दोबारा सुनें, N = नया दस्तावेज़, D = डिलीट।",
      privacy: "आपका दस्तावेज़ सेव नहीं होता, सिर्फ़ आपके सवालों के जवाब के लिए इस्तेमाल होता है।",
      welcome: "नमस्ते, मैं AankhonKeBina हूँ। दस्तावेज़ स्कैन करने के लिए सबसे ऊपर वाला बड़ा बटन दबाइए, या टेस्ट के लिए नमूना दस्तावेज़ चुनिए। फिर बीच वाला बटन दबाकर बोलिए। आपका दस्तावेज़ सेव नहीं होता, सिर्फ़ आपके सवालों के जवाब के लिए इस्तेमाल होता है।",
      noDoc: "अभी कोई दस्तावेज़ नहीं है।",
      needDoc: "अभी कोई दस्तावेज़ नहीं है। अपना दस्तावेज़ स्कैन करने के लिए 'स्कैन' बोलिए। या टेस्ट के लिए किसी नमूने का नाम बोलिए: बैंक स्टेटमेंट, बिजली का बिल, बीमा नोटिस, डॉक्टर का पर्चा, दवा की पट्टी, खून की जाँच रिपोर्ट, या पेंशन फ़ॉर्म।",
      needDocShort: "पहले कोई दस्तावेज़ खोलिए: 'स्कैन' बोलिए, या किसी नमूने का नाम, जैसे 'बैंक स्टेटमेंट'।",
      welcomeAI: "बिना दस्तावेज़ के भी आप कोई भी सवाल पूछ सकते हैं।",
      sampleIntro: "यह टेस्ट के लिए नमूना दस्तावेज़ है, इसकी जानकारी असली नहीं है।",
      srcGeneral: "आम जानकारी से जवाब, आपके दस्तावेज़ से नहीं",
      reading: "दस्तावेज़ पढ़ रहा हूँ, थोड़ा रुकिए…",
      askAnything: "आप कुछ भी पूछ सकते हैं।",
      thinking: "जवाब ढूँढ रहा हूँ…",
      deleted: "दस्तावेज़ और बातचीत मिटा दी गई।",
      newDoc: "नया दस्तावेज़। स्कैन बटन दबाइए, या बोलकर पूछें बटन दबाकर 'स्कैन' या किसी नमूने का नाम बोलिए।",
      nothingToRepeat: "दोहराने के लिए अभी कुछ नहीं है।",
      noMic: "माइक्रोफ़ोन की अनुमति नहीं मिली। पता बार में ताले के निशान पर क्लिक करके माइक्रोफ़ोन को Allow कीजिए। तब तक नीचे लिखकर पूछ सकते हैं।",
      noMicDevice: "कोई माइक्रोफ़ोन नहीं मिला। माइक्रोफ़ोन या हेडसेट लगाइए, या नीचे लिखकर पूछिए।",
      network: "आवाज़ पहचानने की सेवा से जुड़ नहीं पाया। इंटरनेट जाँचिए, या नीचे लिखकर पूछिए।",
      edgeNetwork: "Edge ब्राउज़र में आवाज़ पहचान काम नहीं कर रही। यह पेज Google Chrome में खोलिए, या नीचे लिखकर पूछिए।",
      edgeNothing: "कुछ सुनाई नहीं दिया। अगर Edge में बार-बार ऐसा हो, तो यह पेज Google Chrome में खोलिए।",
      hearing: "सुन रहा हूँ:",
      transcribing: "आपकी बात समझ रहा हूँ…",
      youAsked: "आपने पूछा:",
      sttFallback: "आवाज़ पहचानने की सेवा अभी उपलब्ध नहीं है। फिर से बटन दबाइए, अब ब्राउज़र की आवाज़ पहचान इस्तेमाल होगी।",
      noSR: "यह ब्राउज़र बोलकर पूछना सपोर्ट नहीं करता। Chrome इस्तेमाल करें, या नीचे लिखकर पूछें।",
      notHeard: "कुछ सुनाई नहीं दिया। दोबारा बटन दबाकर बोलिए।",
      error: "कुछ गड़बड़ हो गई। कृपया दोबारा कोशिश कीजिए।",
      slower: "ठीक है, धीरे बोलूँगा।",
      faster: "ठीक है, तेज़ बोलूँगा।",
      modeDemo: "डेमो मोड (बिना API key)",
      modeAI: "AI मोड",
      modeOffline: "सर्वर से नहीं जुड़ा",
      offline: "AankhonKeBina का सर्वर नहीं मिल रहा, इसलिए अभी कुछ नहीं हो पाएगा। इंटरनेट जाँचिए, या अगर ऐप इसी कंप्यूटर पर चलता है तो उसे शुरू कीजिए। सर्वर मिलते ही मैं बता दूँगा।",
      backOnline: "सर्वर से फिर जुड़ गया। अब आप दस्तावेज़ खोल सकते हैं और सवाल पूछ सकते हैं।",
      you: "आप",
      current: "दस्तावेज़",
      langChanged: "भाषा हिंदी कर दी गई।",
      howto: "कैसे इस्तेमाल करें: 1. दस्तावेज़ स्कैन करें या नीचे से नमूना चुनें। 2. 'बोलकर पूछें' दबाएँ और बीप के बाद बोलें। 3. जवाब सुनें।",
      camTitle: "कैमरा",
      camShoot: "अभी फ़ोटो लें",
      camCancel: "बंद करें",
      camStart: "कैमरा खुल गया। फ़ोन को दस्तावेज़ के ऊपर लगभग एक हाथ की दूरी पर रखिए। ठीक लगने पर फ़ोटो अपने आप ली जाएगी।",
      camDark: "बहुत अंधेरा है। रोशनी की ओर जाइए।",
      camBlur: "फ़ोन स्थिर रखिए।",
      camNone: "दस्तावेज़ नहीं दिख रहा। फ़ोन को दस्तावेज़ के ठीक ऊपर रखिए।",
      camFar: "दस्तावेज़ बहुत छोटा दिख रहा है। फ़ोन थोड़ा पास लाइए।",
      camClose: "फ़ोन बहुत पास है। थोड़ा ऊपर उठाइए।",
      camLeft: "बायाँ हिस्सा कट रहा है। फ़ोन थोड़ा बाईं ओर ले जाइए।",
      camRight: "दायाँ हिस्सा कट रहा है। फ़ोन थोड़ा दाईं ओर ले जाइए।",
      camTop: "ऊपर का हिस्सा कट रहा है। फ़ोन थोड़ा ऊपर की ओर ले जाइए।",
      camBottom: "नीचे का हिस्सा कट रहा है। फ़ोन थोड़ा नीचे की ओर ले जाइए।",
      camGood: "बहुत बढ़िया, ऐसे ही रखिए… फ़ोटो ले रहा हूँ।",
      camDenied: "कैमरा नहीं खुल सका। फ़ोन का कैमरा ऐप खुलेगा।",
      install: "📲 ऐप इंस्टॉल करें",
      installed: "ऐप इंस्टॉल हो गया। अब होम स्क्रीन से खोलिए।",
      srcAI: "AI से जवाब",
      srcDemo: "दस्तावेज़ से जवाब",
      srcVerified: "AI का नंबर दस्तावेज़ में नहीं मिला, इसलिए दस्तावेज़ से जवाब",
    },
    en: {
      tagline: "Nobody should need eyesight to understand their own documents.",
      langBtn: "हिंदी",
      langHelp: "Change language",
      docHeading: "Current document",
      scan: "Scan document",
      ask: "Ask by voice",
      listening: "Listening… press again to stop",
      repeat: "Repeat",
      samples: "Sample documents (for testing)",
      typeLabel: "Or type your question",
      send: "Ask",
      conversation: "Conversation",
      settings: "Settings",
      speed: "Speaking speed:",
      slow: "Slow",
      normal: "Normal",
      fast: "Fast",
      upload: "Upload a file (photo or PDF)",
      delete: "Delete document",
      shortcuts: "Keyboard: Space = ask, R = repeat, N = new document, D = delete.",
      privacy: "Your document is not saved. It is only used to answer your questions.",
      welcome: "Hello, I am AankhonKeBina. Press the big top button to scan a document, or choose a sample document to try. Then press the middle button and speak your question. Your document is not saved; it is only used to answer your questions.",
      noDoc: "No document yet.",
      needDoc: "There's no document yet. Say 'scan' to scan your document. Or, to try it out, say a sample's name: bank statement, electricity bill, insurance notice, doctor's prescription, medicine strip, blood test report, or pension form.",
      needDocShort: "Open a document first: say 'scan', or a sample's name, like 'bank statement'.",
      welcomeAI: "You can also ask me any question, even without a document.",
      sampleIntro: "This is a sample document for testing; its details are not real.",
      srcGeneral: "Answer from general knowledge, not from your document",
      reading: "Reading the document, please wait…",
      askAnything: "You can ask me anything about it.",
      thinking: "Finding the answer…",
      deleted: "The document and conversation have been deleted.",
      newDoc: "New document. Press scan, or press Ask by voice and say 'scan' or a sample's name.",
      nothingToRepeat: "There is nothing to repeat yet.",
      noMic: "Microphone permission is blocked. Click the lock icon in the address bar and allow the microphone. Until then, you can type your question below.",
      noMicDevice: "No microphone was found. Connect a microphone or headset, or type your question below.",
      network: "I couldn't reach the speech recognition service. Check your internet, or type your question below.",
      edgeNetwork: "Voice input isn't working in the Edge browser. Please open this page in Google Chrome, or type your question below.",
      edgeNothing: "I didn't hear anything. If this keeps happening in Edge, please open this page in Google Chrome.",
      hearing: "Hearing:",
      transcribing: "Understanding what you said…",
      youAsked: "You asked:",
      sttFallback: "The speech service isn't available right now. Press the button again; the browser's own recognition will be used.",
      noSR: "This browser doesn't support voice input. Please use Chrome, or type your question below.",
      notHeard: "I didn't hear anything. Press the button and speak again.",
      error: "Something went wrong. Please try again.",
      slower: "Okay, I will speak slower.",
      faster: "Okay, I will speak faster.",
      modeDemo: "Demo mode (no API key)",
      modeAI: "AI mode",
      modeOffline: "Not connected to the server",
      offline: "Can't reach the AankhonKeBina server, so nothing will work right now. Check your internet, or if the app runs on this computer, start it. I'll tell you as soon as it's back.",
      backOnline: "Connected to the server again. You can open a document and ask questions now.",
      you: "You",
      current: "Document",
      langChanged: "Language changed to English.",
      howto: "How to use: 1. Scan a document or pick a sample below. 2. Press 'Ask by voice' and speak after the beep. 3. Listen to the answer.",
      camTitle: "Camera",
      camShoot: "Take photo now",
      camCancel: "Close",
      camStart: "Camera is on. Hold the phone about an arm's length above the document. I'll take the photo automatically when it looks right.",
      camDark: "It's too dark. Move towards the light.",
      camBlur: "Hold the phone steady.",
      camNone: "I can't see a document. Hold the phone right above it.",
      camFar: "The document looks small. Bring the phone a little closer.",
      camClose: "The phone is too close. Lift it up a little.",
      camLeft: "The left side is cut off. Move the phone a little to the left.",
      camRight: "The right side is cut off. Move the phone a little to the right.",
      camTop: "The top is cut off. Move the phone a little up.",
      camBottom: "The bottom is cut off. Move the phone a little down.",
      camGood: "Good, hold still… taking the photo.",
      camDenied: "The camera couldn't open. Your phone's camera app will open instead.",
      install: "📲 Install app",
      installed: "The app is installed. Open it from your home screen.",
      srcAI: "Answer from AI",
      srcDemo: "Answer from the document",
      srcVerified: "AI's number wasn't in the document, so this answer comes straight from the document",
    },
  };

  // Voice commands, matched before a question is sent.
  const COMMANDS = [
    { name: "repeat", words: ["dobara bolo", "phir se bolo", "fir se bolo", "repeat", "say again", "say that again", "दोबारा बोलो", "दोबारा बोलिए", "फिर से बोलो", "फिर से बोलिए"] },
    { name: "slower", words: ["dheere bolo", "dhire bolo", "speak slower", "slower", "धीरे बोलो", "धीरे बोलिए"] },
    { name: "faster", words: ["tez bolo", "jaldi bolo", "speak faster", "faster", "तेज़ बोलो", "तेज बोलो", "जल्दी बोलो"] },
    { name: "new", words: ["naya document", "new document", "नया दस्तावेज़", "नया दस्तावेज", "नया डॉक्यूमेंट"] },
    { name: "delete", words: ["delete", "hatao", "mitao", "डिलीट", "हटाओ", "मिटाओ", "मिटा दो"] },
    { name: "scan", words: ["scan", "photo lo", "स्कैन", "फोटो लो", "फ़ोटो लो"] },
  ];
  const SAMPLE_WORDS = {
    bank: ["bank", "बैंक", "statement", "स्टेटमेंट"],
    electricity: ["bijli", "electricity", "बिजली", "bill", "बिल"],
    insurance: ["insurance", "beema", "bima", "बीमा", "policy", "पॉलिसी"],
    prescription: ["prescription", "parcha", "पर्चा", "doctor", "डॉक्टर"],
    medicine: ["medicine", "dawai", "दवा", "strip", "पट्टी", "label"],
    lab: ["report", "test", "रिपोर्ट", "जाँच", "जांच", "khoon", "खून", "blood"],
    form: ["form", "फ़ॉर्म", "फॉर्म", "pension", "पेंशन"],
  };
  // Saying one of these with a sample's name opens the sample, even while another document is open.
  const OPEN_WORDS = /sample|demo|namuna|नमूना|नमूने|kholo|kholiye|khol do|खोलो|खोलिए|खोल दो|open|load/;
  const SAMPLE_WORD = /sample|demo|namuna|नमूना|नमूने/;
  // With no document open, these also open a named sample ("bank statement sunao").
  const SHOW_WORDS = /dikhao|dikhaiye|sunao|sunaiye|padho|padhiye|chalao|दिखाओ|दिखाइए|सुनाओ|सुनाइए|पढ़ो|पढ़िए|चलाओ|\bshow\b|\bread\b/;
  // "Mera bijli ka bill" means the user's own bill, never a sample.
  const PERSONAL = /\b(mera|meri|mere|apna|apni|apne|my)\b|मेरा|मेरी|मेरे|अपना|अपनी|अपने/;
  // With no document open, a sentence naming a sample opens it ("bijli ka bill", "mujhe bank statement sunao"),
  // unless it's a question: "mera bijli ka bill kitna hai?" must never be answered from a fake sample.
  const QUESTION_WORDS = /\b(kya|kitna|kitni|kitne|kab|kaun|kaunsa|kaise|kahan|kyon|kyun|what|how|when|which|who|where|why)\b|क्या|कितना|कितनी|कितने|कब|कौन|कैसे|कहाँ|कहां|क्यों/;

  function sampleIn(q) {
    for (const [id, words] of Object.entries(SAMPLE_WORDS)) if (words.some((w) => q.includes(w))) return id;
    return null;
  }

  // ---------------------------------------------------------------- state
  const state = {
    lang: load("akb-lang") || "hi",
    rate: Number(load("akb-rate")) || 1,
    doc: null,          // { title, type, text, summary, summary_speech }
    history: [],        // [{ q, a }]
    last: null,         // { text, lang } last thing spoken
    listening: false,
  };

  const $ = (id) => document.getElementById(id);
  const els = {
    start: $("start"), startBtn: $("startBtn"), status: $("status"), docTitle: $("docTitle"),
    scanBtn: $("scanBtn"), askBtn: $("askBtn"), askLabel: $("askLabel"), repeatBtn: $("repeatBtn"),
    cameraInput: $("cameraInput"), fileInput: $("fileInput"), uploadBtn: $("uploadBtn"),
    deleteBtn: $("deleteBtn"), samples: $("samples"), log: $("log"), typeForm: $("typeForm"),
    typeInput: $("typeInput"), langSelect: $("langSelect"), mode: $("mode"),
  };

  function load(key) { try { return localStorage.getItem(key); } catch { return null; } }
  function save(key, val) { try { localStorage.setItem(key, val); } catch { /* storage unavailable */ } }
  const UI = (lang) => (S[lang] ? lang : lang === "mr" ? "hi" : "en");
  const t = (key) => S[UI(state.lang)][key];

  // ---------------------------------------------------------------- speech output
  let voices = [];
  function refreshVoices() { voices = window.speechSynthesis ? speechSynthesis.getVoices() : []; }
  if (window.speechSynthesis) {
    refreshVoices();
    speechSynthesis.onvoiceschanged = refreshVoices;
  }

  function pickVoice(lang) {
    const want = lang === "en" ? ["en-IN", "en-GB", "en-US", "en"]
      : lang === "hi" || lang === "hinglish" ? ["hi-IN", "hi"]
      : [`${lang}-IN`, lang, "hi-IN"];
    for (const code of want) {
      const v = voices.find((x) => x.lang && x.lang.replace("_", "-").toLowerCase().startsWith(code.toLowerCase()));
      if (v) return v;
    }
    return null;
  }

  // lang: "hi" | "hinglish" | "en"
  let playToken = 0;
  let currentAudio = null;

  function stopSpeaking() {
    playToken++;
    if (currentAudio) { currentAudio.pause(); currentAudio = null; }
    if (window.speechSynthesis) speechSynthesis.cancel();
  }

  // natural: answers and summaries use Sarvam's Indian voice when the server has a key.
  function speak(text, lang = UI(state.lang), { remember = true, natural = false } = {}) {
    setStatus(text);
    if (remember) state.last = { text, lang, natural };
    stopSpeaking();
    if (natural && server.tts) { speakNatural(text, lang, playToken); return; }
    browserSpeak(text, lang);
  }

  // Sentences for speaking one by one ("11.2 g/dL" stays whole); very short ones join the next.
  function sentences(text) {
    const out = [];
    for (const s of text.split(/(?<=[.!?।])\s+/).map((x) => x.trim()).filter(Boolean)) {
      if (out.length && out[out.length - 1].length < 40) out[out.length - 1] += ` ${s}`;
      else out.push(s);
    }
    return out.length ? out : [text];
  }

  function ttsClips(text, lang) {
    return fetch("/api/tts", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, lang, pace: state.rate }),
    }).then(async (res) => {
      const data = await res.json();
      if (!res.ok || !data.audios || !data.audios.length) throw new Error("tts");
      return data.audios;
    });
  }

  function playClip(clip) {
    return new Promise((resolve, reject) => {
      currentAudio = new Audio(`data:audio/wav;base64,${clip}`);
      currentAudio.onended = resolve;
      currentAudio.onerror = reject;
      currentAudio.play().catch(reject);
    });
  }

  // All sentences are voiced at once and played in order, so speech starts after the first one is ready
  // (about a second) instead of after the whole answer. If Sarvam fails, the browser says the rest.
  async function speakNatural(text, lang, token) {
    const parts = sentences(text);
    const pending = parts.map((p) => ttsClips(p, lang));
    pending.forEach((p) => p.catch(() => {}));
    for (let i = 0; i < parts.length; i++) {
      try {
        for (const clip of await pending[i]) {
          if (token !== playToken) return;               // something newer is being said
          await playClip(clip);
        }
      } catch {
        if (token === playToken) browserSpeak(parts.slice(i).join(" "), lang);
        return;
      }
    }
  }

  function browserSpeak(text, lang) {
    if (!window.speechSynthesis) return;
    const u = new SpeechSynthesisUtterance(text);
    const voice = pickVoice(lang);
    if (voice) u.voice = voice;
    u.lang = voice ? voice.lang : lang === "en" ? "en-IN" : lang === "hi" || lang === "hinglish" ? "hi-IN" : `${lang}-IN`;
    u.rate = state.rate;
    speechSynthesis.speak(u);
  }

  function setStatus(text) { els.status.textContent = text; }

  // Short beep so the user knows when listening starts and stops.
  let audioCtx;
  function beep(freq = 880, ms = 120) {
    try {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      const o = audioCtx.createOscillator();
      const g = audioCtx.createGain();
      o.frequency.value = freq;
      g.gain.value = 0.15;
      o.connect(g).connect(audioCtx.destination);
      o.start();
      o.stop(audioCtx.currentTime + ms / 1000);
    } catch { /* audio not available */ }
  }

  // ---------------------------------------------------------------- speech input
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recognition = null;

  const IS_EDGE = /Edg\//.test(navigator.userAgent);
  let listenTimer = null;

  // Ask for the microphone once, up front, so permission problems give a clear message.
  async function micReady() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return "ok";
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((tr) => tr.stop());
      return "ok";
    } catch (err) {
      // Only a clear "blocked" stops us; for anything else let speech recognition try and report its own error.
      if (err && (err.name === "NotAllowedError" || err.name === "SecurityError")) return "denied";
      return "ok";
    }
  }

  async function startListening(langOverride) {
    if (!SR) { speak(t("noSR")); els.typeInput.focus(); return; }
    if (state.listening) { if (rec) rec.stop(); else if (recognition) recognition.stop(); return; }
    stopSpeaking();
    if (server.stt && window.MediaRecorder && navigator.mediaDevices) { recordQuestion(); return; }

    const mic = await micReady();
    if (mic !== "ok") {
      speak(t(mic === "none" ? "noMicDevice" : "noMic"));
      els.typeInput.focus();
      return;
    }

    recognition = new SR();
    recognition.lang = langOverride || `${state.lang}-IN`;
    recognition.interimResults = true;   // show words as they are heard
    recognition.continuous = false;
    recognition.maxAlternatives = 1;
    let heard = false, failed = false, finalText = "";

    recognition.onstart = () => {
      setListening(true);
      beep(880);
      setStatus(t("listening"));
      clearTimeout(listenTimer);
      listenTimer = setTimeout(() => { try { recognition.stop(); } catch { /* already stopped */ } }, 12000);
    };
    recognition.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i];
        if (r.isFinal) finalText += r[0].transcript;
        else interim += r[0].transcript;
      }
      if (interim) setStatus(`${t("hearing")} ${interim}`);
      if (finalText.trim()) {
        heard = true;
        try { recognition.stop(); } catch { /* fine */ }
      }
    };
    recognition.onerror = (e) => {
      failed = true;
      if (e.error === "not-allowed" || e.error === "service-not-allowed") {
        speak(t("noMic")); els.typeInput.focus();
      } else if (e.error === "audio-capture") {
        speak(t("noMicDevice")); els.typeInput.focus();
      } else if (e.error === "network") {
        speak(t(IS_EDGE ? "edgeNetwork" : "network")); els.typeInput.focus();
      } else if (e.error === "language-not-supported" && recognition.lang !== "en-IN") {
        failed = "retry";
      } else if (e.error === "no-speech") {
        speak(t("notHeard"));
      } else if (e.error !== "aborted") {
        speak(`${t("error")} (${e.error})`);
      }
    };
    recognition.onend = () => {
      clearTimeout(listenTimer);
      setListening(false);
      beep(440);
      if (failed === "retry") { startListening("en-IN"); return; }
      if (heard) { handleInput(finalText.trim()); return; }
      if (!failed) speak(t(IS_EDGE ? "edgeNothing" : "notHeard"));
    };
    try { recognition.start(); } catch { speak(t("error")); }
  }

  function setListening(on) {
    state.listening = on;
    els.askBtn.setAttribute("aria-pressed", String(on));
    els.askLabel.textContent = on ? t("listening") : t("ask");
  }

  // ---------------------------------------------------------------- input handling
  function matchCommand(text) {
    const q = text.toLowerCase().trim().replace(/[\s?।.!,]+$/, "");
    const n = q.split(/\s+/).length;
    // Only treat short utterances as commands, so a real question isn't swallowed.
    if (n <= 5) for (const c of COMMANDS) if (c.words.some((w) => q.includes(w))) return c.name;
    if (n > 8) return null;
    const question = QUESTION_WORDS.test(q);
    if (/scan|स्कैन/.test(q) && !question) return "scan";                // "mujhe apna bill scan karna hai"
    const sample = sampleIn(q);
    if (!sample) return null;
    if (SAMPLE_WORD.test(q)) return "sample:" + sample;                   // "bank ka namuna kholo"
    if (question || PERSONAL.test(q)) return null;                        // a question, or the user's own document
    if (OPEN_WORDS.test(q)) return "sample:" + sample;                    // "bank statement kholo"
    if (!state.doc && (n <= 4 || SHOW_WORDS.test(q))) return "sample:" + sample;   // "bijli ka bill"
    return null;
  }

  function handleInput(text) {
    const cmd = matchCommand(text);
    if (cmd === "repeat") return repeatLast();
    if (cmd === "slower") return setRate(Math.max(0.6, state.rate - 0.25), t("slower"));
    if (cmd === "faster") return setRate(Math.min(1.6, state.rate + 0.25), t("faster"));
    if (cmd === "new") return newDocument();
    if (cmd === "delete") return deleteDocument();
    if (cmd === "scan") return openCamera();
    if (cmd && cmd.startsWith("sample:")) return loadSample(cmd.slice(7));
    return askQuestion(text);
  }

  // Without a document the server still answers: general questions in AI mode, term explanations without a key.
  async function askQuestion(question) {
    setStatus(t("thinking"));
    try {
      const res = await api("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: state.doc ? state.doc.text : "", question, history: state.history.slice(-6), lang: state.lang }),
      });
      if (!res.ok) throw new Error(String(res.status));
      const data = await res.json();
      if (data.need_document) {               // nothing to answer without a document: say how to open one
        speak(state.needDocSaid ? t("needDocShort") : t("needDoc"));
        state.needDocSaid = true;
        return;
      }
      state.history.push({ q: question, a: data.answer });
      addLog(question, data.answer, data.source);
      let spoken = data.speech || data.answer;
      if (data.notice && !state.noticeGiven) { spoken = `${data.notice} ${spoken}`; state.noticeGiven = true; }
      speak(spoken, data.lang || state.lang, { natural: true });
    } catch (err) {
      failed(err);
    }
  }

  function addLog(q, a, source) {
    const li = document.createElement("li");
    const pq = document.createElement("p");
    pq.className = "q";
    pq.textContent = `${t("you")}: ${q}`;
    const pa = document.createElement("p");
    pa.className = "a";
    pa.textContent = a;
    li.append(pq, pa);
    if (source) {
      const ps = document.createElement("span");
      ps.className = "src";
      ps.textContent = source === "ai" ? t("srcAI") : source === "general" ? t("srcGeneral")
        : source === "demo-verified" ? t("srcVerified") : t("srcDemo");
      li.append(ps);
    }
    els.log.prepend(li);
  }

  function repeatLast() {
    if (!state.last) { speak(t("nothingToRepeat"), UI(state.lang), { remember: false }); return; }
    speak(state.last.text, state.last.lang, { natural: state.last.natural });
  }

  function setRate(rate, message) {
    state.rate = rate;
    save("akb-rate", String(rate));
    updateSpeedButtons();
    speak(message, UI(state.lang), { remember: false });
  }

  // ---------------------------------------------------------------- documents
  function setDocument(doc) {
    state.doc = doc;
    state.history = [];
    els.log.replaceChildren();
    els.docTitle.textContent = doc ? `${t("current")}: ${doc.title}` : t("noDoc");
    // A sample says it's fake first, so its amounts are never mistaken for the user's own.
    const intro = doc && doc.sample ? `${t("sampleIntro")} ` : "";
    if (doc) speak(`${intro}${doc.summary_speech} ${t("askAnything")}`, mode === "ai" ? state.lang : UI(state.lang), { natural: true });
  }

  async function loadSample(id) {
    try {
      const res = await api(`/api/samples/${id}?lang=${state.lang}`);
      if (!res.ok) throw new Error();
      setDocument({ ...(await res.json()), sample: true });
      els.askBtn.focus();
    } catch (err) { failed(err); }
  }

  async function uploadFile(file) {
    if (!file) return;
    speak(t("reading"), UI(state.lang), { remember: false });
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await api(`/api/document?lang=${state.lang}`, { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) { speak(data.message || t("error")); return; }
      setDocument(data);
      els.askBtn.focus();
    } catch (err) {
      failed(err);
    } finally {
      els.cameraInput.value = "";
      els.fileInput.value = "";
    }
  }

  function newDocument() {
    setDocument(null);
    state.last = null;
    speak(t("newDoc"), UI(state.lang), { remember: false });
    els.scanBtn.focus();
  }

  function deleteDocument() {
    setDocument(null);
    state.last = null;
    els.typeInput.value = "";
    speak(t("deleted"), UI(state.lang), { remember: false });
  }

  async function renderSamples() {
    try {
      const res = await fetch("/api/samples");
      const { samples } = await res.json();
      els.samples.replaceChildren(...samples.map((s) => {
        const b = document.createElement("button");
        b.className = "small-btn";
        b.textContent = UI(state.lang) === "hi" ? s.title_hi : s.title;
        b.addEventListener("click", () => loadSample(s.id));
        return b;
      }));
    } catch { /* server unreachable; status will show errors on use */ }
  }

  // ---------------------------------------------------------------- UI text and language
  function applyStrings() {
    document.documentElement.lang = state.lang === "hinglish" ? "hi" : state.lang;
    document.querySelectorAll("[data-s]").forEach((el) => { el.textContent = t(el.dataset.s); });
    els.langSelect.value = state.lang;
    els.askLabel.textContent = state.listening ? t("listening") : t("ask");
    els.docTitle.textContent = state.doc ? `${t("current")}: ${state.doc.title}` : t("noDoc");
    updateSpeedButtons();
    renderSamples();
    renderMode();
  }

  function updateSpeedButtons() {
    document.querySelectorAll(".speed").forEach((b) => {
      b.setAttribute("aria-pressed", String(Math.abs(Number(b.dataset.rate) - state.rate) < 0.01));
    });
  }

  let mode = "demo";
  const server = { stt: false, tts: false, provider: null, model: null, reachable: true };
  async function fetchMode() {
    try {
      const res = await fetch("/api/health", { cache: "no-store" });
      if (!res.ok) throw new Error(String(res.status));
      const h = await res.json();
      mode = h.mode;
      Object.assign(server, { stt: !!h.stt, tts: !!h.tts, provider: h.provider, model: h.model });
      setReachable(true);
    } catch {
      setReachable(false);
    }
  }
  function renderMode() {
    const offline = !server.reachable;
    const who = server.provider === "sarvam" ? "Sarvam AI" : server.provider === "gemini" ? "Gemini" : server.provider;
    els.mode.textContent = offline ? t("modeOffline")
      : mode === "ai" ? `${t("modeAI")} · ${who}${server.model ? ` (${server.model})` : ""}` : t("modeDemo");
    els.mode.classList.toggle("ai", !offline && mode === "ai");
    els.mode.classList.toggle("offline", offline);
  }

  // ---------------------------------------------------------------- server connection
  // The start screen can open from the app's saved copy (service worker) while the server is stopped or there's
  // no internet. Then say so plainly instead of a vague error, keep checking, and say when it's back.
  let reconnectTimer = null;

  async function api(url, opts) {
    try { return await fetch(url, opts); }
    catch { const err = new Error("offline"); err.offline = true; throw err; }   // couldn't reach the server at all
  }

  function failed(err) {
    if (err && err.offline) { setReachable(false); speak(t("offline"), UI(state.lang), { remember: false }); }
    else speak(t("error"));
  }

  function setReachable(ok) {
    const was = server.reachable;
    server.reachable = ok;
    if (!ok && !reconnectTimer) reconnectTimer = setInterval(fetchMode, 5000);
    if (ok && reconnectTimer) { clearInterval(reconnectTimer); reconnectTimer = null; }
    renderMode();
    if (ok && !was) {
      renderSamples();
      if (els.start.hidden) speak(t("backOnline"), UI(state.lang), { remember: false });
    }
  }

  // ---------------------------------------------------------------- recording for Sarvam speech-to-text
  let rec = null;

  function pickMime() {
    const types = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"];
    return types.find((m) => window.MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(m)) || "";
  }

  async function recordQuestion() {
    if (rec) { rec.stop(); return; }                      // second press stops early
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch (err) {
      speak(t(err && err.name === "NotFoundError" ? "noMicDevice" : "noMic"));
      els.typeInput.focus();
      return;
    }
    const mime = pickMime();
    const chunks = [];
    const recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
    rec = recorder;
    let spoke = false, silentSince = 0, noise = 0, frames = 0;
    const started = Date.now();

    // Stop automatically shortly after the person stops talking.
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 1024;
    ctx.createMediaStreamSource(stream).connect(analyser);
    const buf = new Float32Array(analyser.fftSize);
    const vad = setInterval(() => {
      analyser.getFloatTimeDomainData(buf);
      let sum = 0;
      for (const v of buf) sum += v * v;
      const rms = Math.sqrt(sum / buf.length);
      const now = Date.now();
      frames++;
      if (frames <= 3) { noise = Math.max(noise, rms); return; }     // first 0.3 s: measure the room's background noise
      const loud = rms > Math.max(0.01, noise * 2.5);
      if (loud) { spoke = true; silentSince = 0; }
      else if (spoke) { silentSince = silentSince || now; }
      const level = Math.min(1, rms * 12);
      els.askBtn.style.boxShadow = `0 0 0 ${Math.round(4 + level * 18)}px rgba(255,107,107,0.35)`;
      if ((spoke && silentSince && now - silentSince > 1300) || now - started > 15000 || (!spoke && now - started > 7000)) {
        if (recorder.state === "recording") recorder.stop();
      }
    }, 100);

    recorder.ondataavailable = (e) => { if (e.data && e.data.size) chunks.push(e.data); };
    recorder.onstop = async () => {
      clearInterval(vad);
      ctx.close();
      stream.getTracks().forEach((tr) => tr.stop());
      els.askBtn.style.boxShadow = "";
      rec = null;
      setListening(false);
      beep(440);
      if (Date.now() - started < 600 || !chunks.length) { speak(t("notHeard")); return; }
      setStatus(t("transcribing"));   // even if it seemed quiet, let the speech model decide
      const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
      const ext = (recorder.mimeType || "").includes("ogg") ? "ogg" : (recorder.mimeType || "").includes("mp4") ? "m4a" : "webm";
      const form = new FormData();
      form.append("audio", blob, `question.${ext}`);
      try {
        const res = await api(`/api/stt?lang=${encodeURIComponent(state.lang)}`, { method: "POST", body: form });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "stt");
        const text = (data.transcript || "").trim();
        if (!text) { speak(t("notHeard")); return; }
        setStatus(`${t("youAsked")} ${text}`);
        handleInput(text);
      } catch (err) {
        if (err && err.offline) { failed(err); return; }   // the whole server is unreachable, not just Sarvam
        // Sarvam unreachable: use the browser's own recognition for this question
        server.stt = false;
        speak(t("sttFallback"));
      }
    };

    recorder.start(250);
    setListening(true);
    beep(880);
    setStatus(t("listening"));
  }


  // ---------------------------------------------------------------- live camera with spoken guidance
  const cam = {
    el: $("camera"), video: $("camVideo"), status: $("camStatus"), shoot: $("camShoot"), cancel: $("camCancel"),
    canvas: $("camCanvas"), stream: null, timer: null, lastMsg: "", lastSpoken: 0, good: 0, prev: null,
  };

  async function openCamera() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.isSecureContext) {
      els.cameraInput.click();
      return;
    }
    try {
      cam.stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1080 } }, audio: false,
      });
    } catch {
      speak(t("camDenied"), UI(state.lang), { remember: false });
      els.cameraInput.click();
      return;
    }
    cam.video.srcObject = cam.stream;
    cam.el.hidden = false;
    cam.good = 0; cam.prev = null; cam.lastMsg = ""; cam.lastSpoken = 0;
    cam.status.textContent = t("camStart");
    speak(t("camStart"), UI(state.lang), { remember: false });
    cam.shoot.focus();
    // Give the user time to hear the instructions before guidance starts.
    setTimeout(() => { if (cam.stream) cam.timer = setInterval(checkFrame, 700); }, 3500);
  }

  function closeCamera() {
    clearInterval(cam.timer);
    cam.timer = null;
    if (cam.stream) cam.stream.getTracks().forEach((tr) => tr.stop());
    cam.stream = null;
    cam.video.srcObject = null;
    cam.el.hidden = true;
    els.scanBtn.focus();
  }

  // Look at a small copy of the frame: brightness, sharpness, movement, and where the bright paper is.
  function analyse() {
    const v = cam.video;
    if (!v.videoWidth) return null;
    const w = 160, h = Math.round((160 * v.videoHeight) / v.videoWidth);
    const c = cam.canvas; c.width = w; c.height = h;
    const ctx = c.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(v, 0, 0, w, h);
    const px = ctx.getImageData(0, 0, w, h).data;
    const g = new Float32Array(w * h);
    let sum = 0;
    for (let i = 0; i < w * h; i++) { g[i] = 0.299 * px[i * 4] + 0.587 * px[i * 4 + 1] + 0.114 * px[i * 4 + 2]; sum += g[i]; }
    const mean = sum / (w * h);
    let edge = 0;
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      edge += Math.abs(4 * g[i] - g[i - 1] - g[i + 1] - g[i - w] - g[i + w]);
    }
    edge /= (w - 2) * (h - 2);
    let motion = 0;
    if (cam.prev) { for (let i = 0; i < g.length; i += 7) motion += Math.abs(g[i] - cam.prev[i]); motion /= g.length / 7; }
    cam.prev = g;
    // Paper is the bright region: find its bounding box.
    const thr = Math.min(235, mean + 25);
    const rows = new Array(h).fill(0), cols = new Array(w).fill(0);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (g[y * w + x] > thr) { rows[y]++; cols[x]++; }
    const rowOn = rows.map((n) => n > w * 0.3), colOn = cols.map((n) => n > h * 0.3);
    const top = rowOn.indexOf(true), bottom = rowOn.lastIndexOf(true);
    const left = colOn.indexOf(true), right = colOn.lastIndexOf(true);
    const found = top >= 0 && left >= 0;
    const area = found ? ((bottom - top + 1) * (right - left + 1)) / (w * h) : 0;
    const m = 2;
    return { mean, edge, motion, found, area,
      cutTop: found && top <= m, cutBottom: found && bottom >= h - 1 - m,
      cutLeft: found && left <= m, cutRight: found && right >= w - 1 - m };
  }

  function guidance(a) {
    if (a.mean < 55) return "camDark";
    if (a.motion > 14) return "camBlur";
    if (!a.found || a.area < 0.08) return "camNone";
    const cuts = [a.cutTop, a.cutBottom, a.cutLeft, a.cutRight].filter(Boolean).length;
    if (cuts >= 3) return "camClose";
    if (a.cutLeft && !a.cutRight) return "camLeft";
    if (a.cutRight && !a.cutLeft) return "camRight";
    if (a.cutTop && !a.cutBottom) return "camTop";
    if (a.cutBottom && !a.cutTop) return "camBottom";
    if (a.area < 0.25) return "camFar";
    if (a.edge < 6) return "camBlur";
    return "ok";
  }

  function checkFrame() {
    const a = analyse();
    if (!a) return;
    const key = guidance(a);
    if (key === "ok") {
      cam.good++;
      if (cam.good === 1) say("camGood", true);
      if (cam.good >= 3) capture();
      return;
    }
    cam.good = 0;
    say(key);
  }

  function say(key, force = false) {
    const now = Date.now();
    cam.status.textContent = t(key);
    if (force || key !== cam.lastMsg || now - cam.lastSpoken > 4000) {
      if (force || now - cam.lastSpoken > 2200) {
        speak(t(key), UI(state.lang), { remember: false });
        cam.lastSpoken = now;
        cam.lastMsg = key;
      }
    }
  }

  function capture() {
    const v = cam.video;
    if (!v.videoWidth) return;
    clearInterval(cam.timer);
    const c = document.createElement("canvas");
    c.width = v.videoWidth; c.height = v.videoHeight;
    c.getContext("2d").drawImage(v, 0, 0);
    beep(1200, 150);
    c.toBlob((blob) => {
      closeCamera();
      if (blob) uploadFile(new File([blob], "scan.jpg", { type: "image/jpeg" }));
    }, "image/jpeg", 0.92);
  }

  cam.shoot.addEventListener("click", capture);
  cam.cancel.addEventListener("click", closeCamera);
  cam.el.addEventListener("keydown", (e) => { if (e.key === "Escape") closeCamera(); });

  // ---------------------------------------------------------------- events
  els.startBtn.addEventListener("click", () => {
    els.start.hidden = true;
    const welcome = mode === "ai" ? `${t("welcome")} ${t("welcomeAI")}` : t("welcome");
    speak(server.reachable ? welcome : t("offline"), UI(state.lang), { remember: false });
    els.scanBtn.focus();
  });
  els.scanBtn.addEventListener("click", () => openCamera());
  els.uploadBtn.addEventListener("click", () => els.fileInput.click());
  els.cameraInput.addEventListener("change", () => uploadFile(els.cameraInput.files[0]));
  els.fileInput.addEventListener("change", () => uploadFile(els.fileInput.files[0]));
  els.askBtn.addEventListener("click", () => startListening());
  els.repeatBtn.addEventListener("click", repeatLast);
  els.deleteBtn.addEventListener("click", deleteDocument);
  document.querySelectorAll(".speed").forEach((b) =>
    b.addEventListener("click", () => setRate(Number(b.dataset.rate), b.textContent)));
  els.typeForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const q = els.typeInput.value.trim();
    if (!q) return;
    els.typeInput.value = "";
    handleInput(q);
  });
  els.langSelect.addEventListener("change", () => {
    state.lang = els.langSelect.value;
    state.noticeGiven = false;
    save("akb-lang", state.lang);
    applyStrings();
    speak(t("langChanged"), UI(state.lang), { remember: false });
  });

  // Keyboard shortcuts (ignored while typing in the text box).
  document.addEventListener("keydown", (e) => {
    if (!els.start.hidden || !cam.el.hidden) return;
    const tag = (e.target.tagName || "").toLowerCase();
    if (["input", "textarea", "select"].includes(tag) || e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key.toLowerCase();
    // On a focused button, Space presses that button as usual; elsewhere it starts listening.
    if (e.code === "Space") { if (tag !== "button") { e.preventDefault(); startListening(); } }
    else if (k === "r") repeatLast();
    else if (k === "n") newDocument();
    else if (k === "d") deleteDocument();
  });

  if (!SR) els.askBtn.setAttribute("aria-describedby", "typeInput");

  // ---------------------------------------------------------------- installable app (PWA)
  let installEvent = null;
  const installBtn = $("installBtn");
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    installEvent = e;
    installBtn.hidden = false;
  });
  installBtn.addEventListener("click", async () => {
    if (!installEvent) return;
    installEvent.prompt();
    const choice = await installEvent.userChoice;
    if (choice.outcome === "accepted") { installBtn.hidden = true; speak(t("installed"), UI(state.lang), { remember: false }); }
    installEvent = null;
  });
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => { /* app still works */ }));
  }

  applyStrings();
  fetchMode();
})();
