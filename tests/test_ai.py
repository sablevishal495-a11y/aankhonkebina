"""AI mode tests with the Sarvam API mocked (no network, no key needed)."""

import io
import json
import urllib.error

import pytest

from app import llm, main, speech
from app.samples import SAMPLES

BANK = SAMPLES["bank"]["text"]


@pytest.fixture
def sarvam(monkeypatch):
    """Pretend a Sarvam key is set and capture what the app sends."""
    for k in ("GEMINI_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("SARVAM_API_KEY", "sk_test")
    llm._working.clear()
    sent = {"calls": [], "reply": "Account number hai: 3 2 4 5, 0 0 6 7, 8 9 1 2, 3 4."}

    def fake_post(url, body, headers):
        sent["calls"].append((url, body, headers))
        return {"choices": [{"message": {"content": sent["reply"]}}]}

    monkeypatch.setattr(llm, "_post", fake_post)
    return sent


def test_sarvam_is_used_with_the_right_request(sarvam):
    r = main.answer_question(BANK, "Mera account number kya hai?", [])
    assert r["source"] == "ai" and "3 2 4 5" in r["answer"]
    url, body, headers = sarvam["calls"][-1]
    assert url == "https://api.sarvam.ai/v1/chat/completions"
    assert headers["api-subscription-key"] == "sk_test"
    assert body["model"] == "sarvam-105b-conversations"
    system = body["messages"][0]["content"]
    assert "Transaction: 05-10-2026 | BILL PAYMENT ELECTRICITY BILL | 1,450.00 | debit" in system  # parser facts
    assert "32450067891234" in system                                                           # raw text


def test_reasoning_and_markdown_are_removed(sarvam):
    sarvam["reply"] = "<think>Let me look for the IFSC.</think>**IFSC code** hai: B J B K 0 0 0 1 2 3 4."
    r = main.answer_question(BANK, "IFSC code batao", [])
    assert r["answer"] == "IFSC code hai: B J B K 0 0 0 1 2 3 4."


def test_invented_number_is_never_spoken(sarvam):
    sarvam["reply"] = "Aapka balance 99,999 rupaye hai."
    r = main.answer_question(BANK, "balance kitna hai", [])
    assert r["source"] == "demo-verified" and "22,750" in r["answer"] and "99,999" not in r["answer"]


def test_parser_wins_when_ai_misses_a_sure_fact(sarvam):
    sarvam["reply"] = "Yeh jaankari is document mein nahi mili."
    r = main.answer_question(BANK, "Account number kya hai?", [])
    assert r["source"] == "demo" and "32450067891234" in r["answer"]


def test_free_form_question_goes_to_ai(sarvam):
    sarvam["reply"] = "October mein sabse bada kharch ATM se 5000 rupaye nikalna tha."
    r = main.answer_question(BANK, "Sabse bada kharcha kaunsa tha aur kya mujhe chinta karni chahiye?", [])
    assert r["source"] == "ai" and "5000" in r["answer"]


def test_follow_up_history_is_sent(sarvam):
    main.answer_question(BANK, "aur uski date?", [{"q": "electricity bill kitna tha?", "a": "1,450 rupaye"}])
    user_msg = sarvam["calls"][-1][1]["messages"][-1]["content"]
    assert "electricity bill kitna tha?" in user_msg and "aur uski date?" in user_msg


def test_model_fallback_when_first_model_unavailable(sarvam, monkeypatch):
    def flaky(url, body, headers):
        if body["model"] == "sarvam-105b-conversations":
            raise urllib.error.HTTPError(url, 404, "not found", {}, io.BytesIO(b"{}"))
        return {"choices": [{"message": {"content": "Aakhri balance 22,750 rupaye hai."}}]}

    monkeypatch.setattr(llm, "_post", flaky)
    r = main.answer_question(BANK, "balance?", [])
    assert r["source"] == "ai" and llm.model_name() == "sarvam-105b"


def test_api_failure_falls_back_to_parser(sarvam, monkeypatch):
    def down(url, body, headers):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(llm, "_post", down)
    r = main.answer_question(BANK, "Total kitna kharcha hua?", [])
    assert r["source"] == "demo" and "10,500" in r["answer"]


def test_no_key_means_parser_only(monkeypatch):
    for k in ("SARVAM_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    r = main.answer_question(BANK, "Account number kya hai?", [])
    assert r["source"] == "demo" and "32450067891234" in r["answer"]


# --- Sarvam speech -------------------------------------------------------------------

class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_speech_to_text_request(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "sk_test")
    speech._working.clear()
    seen = {}

    def fake_urlopen(req, timeout=0):
        seen["url"], seen["headers"], seen["body"] = req.full_url, dict(req.header_items()), req.data
        return FakeResp(json.dumps({"transcript": "मेरा अकाउंट नंबर क्या है", "language_code": "hi-IN"}).encode())

    monkeypatch.setattr(speech.urllib.request, "urlopen", fake_urlopen)
    out = speech.transcribe(b"x" * 2000, "q.webm", "audio/webm", "hi")
    assert out["transcript"] == "मेरा अकाउंट नंबर क्या है"
    assert seen["url"] == "https://api.sarvam.ai/speech-to-text"
    assert b'name="model"\r\n\r\nsaaras:v4' in seen["body"] and b"hi-IN" in seen["body"]


def test_text_to_speech_request_and_chunking(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "sk_test")
    speech._working.clear()
    bodies = []

    def fake_urlopen(req, timeout=0):
        bodies.append(json.loads(req.data))
        return FakeResp(json.dumps({"audios": ["UklGRg=="]}).encode())

    monkeypatch.setattr(speech.urllib.request, "urlopen", fake_urlopen)
    long_text = "Yeh pehla vakya hai. " * 60
    clips = speech.synthesize(long_text, "hinglish", 1.3)
    assert len(clips) == len(bodies) >= 2
    assert all(len(b["text"]) <= speech.TTS_CHUNK for b in bodies)
    assert bodies[0]["language_code"] == "hi-IN" and bodies[0]["model"] == "bulbul:v4-flash" and bodies[0]["pace"] == 1.3


# --- the number check that stops invented numbers being spoken -------------------------

RX = "Metformin 250mg 1-0-1 after food for 30 days. Expiry: 05/05/2028. Closing balance: 15,000.00"


@pytest.mark.parametrize("reply", [
    "Subah 2 goli aur raat 2 goli lijiye.",            # wrong dose: the prescription says 1-0-1
    "Balance 500 rupaye hai.",                         # 500 only appears inside 15000
    "Balance 1500 rupaye hai.",
    "बैलेंस पाँच हज़ार रुपये है।",                       # amount in words can't be checked
    "Balance paanch hazaar rupaye hai.",
    "बैलेंस ५०० रुपये है।",                              # Devanagari digits are checked too
])
def test_wrong_numbers_are_refused(reply):
    assert not main.numbers_check_out(reply, RX)


@pytest.mark.parametrize("reply", [
    "Metformin 250 mg, subah 1 aur raat 1 goli, 30 din tak.",
    "Balance 15000 rupaye hai.",
    "Balance 15,000 rupaye hai.",
    "बैलेंस १५००० रुपये है।",
    "Expiry date 5 May 2028 hai.",
    "1-0-1 ka matlab subah 1 goli aur raat 1 goli.",
])
def test_correct_numbers_pass(reply):
    assert main.numbers_check_out(reply, RX)


def test_ids_read_digit_by_digit_pass():
    doc = "A/c No: 3245 0067 8912 34\nIFSC: BJBK0001234\nMobile: 98765-43210"
    assert main.numbers_check_out("Account number 3 2 4 5, 0 0 6 7, 8 9 1 2, 3 4.", doc)
    assert main.numbers_check_out("Mobile 9 8 7 6, 5 4 3 2, 1 0.", doc)
    assert main.numbers_check_out("IFSC B J B K 0 0 0 1 2 3 4.", doc)
    assert not main.numbers_check_out("Account number 3 2 4 5, 0 0 6 8.", doc)


def test_computed_totals_from_parser_facts_pass():
    doc = "05-10-2026 ATM 5,000.00\n06-10-2026 BILL 5,500.00"
    assert not main.numbers_check_out("Total kharch 10500 rupaye.", doc)
    assert main.numbers_check_out("Total kharch 10500 rupaye.", doc, "Total debits (computed): 10,500.00")


def test_scale_word_used_by_the_document_passes():
    assert main.numbers_check_out("Sum assured 5 lakh rupaye hai.", "Sum Assured: Rs. 5 Lakh")


def test_wrong_dose_from_ai_is_not_spoken(sarvam):
    rx = SAMPLES["prescription"]["text"]
    sarvam["reply"] = "Har dawai din mein 7 baar lijiye."
    r = main.answer_question(rx, "Dawai kaise leni hai?", [])
    assert r["source"] != "ai" and "7 baar" not in r["answer"]


def test_reply_cut_off_mid_reasoning_is_not_spoken(sarvam):
    sarvam["reply"] = "<think>The balance is probably 22,750 but let me check the"
    r = main.answer_question(BANK, "balance kitna hai", [])
    assert r["source"] != "ai" and "<think>" not in r["answer"]


def test_not_found_tacked_onto_a_real_answer_is_dropped(sarvam):
    sarvam["reply"] = "Nahi, statement mein kuch ajeeb nahi hai, closing balance 22,750.00 rupaye hai. Yeh jaankari is document mein nahi mili."
    r = main.answer_question(BANK, "Is statement mein kuch ajeeb hai?", [])
    assert r["source"] == "ai" and r["found"] and "nahi mili" not in r["answer"] and "22,750" in r["answer"]


def test_facts_give_counts_and_balance_check():
    from app import engine
    facts = engine.facts(BANK)
    assert "Number of transactions: 7" in facts and "The statement adds up" in facts
    lab = engine.facts(SAMPLES["lab"]["text"])
    assert "outside the normal range: 3" in lab and "TSH" not in lab.split("outside the normal range")[1].splitlines()[0]
    assert main.numbers_check_out("Is document mein 7 transactions hain.", BANK, facts)


# --- questions with no document, and general questions ----------------------------------

def test_no_document_general_question_goes_to_ai(sarvam):
    sarvam["reply"] = "Bharat ki rajdhani New Delhi hai."
    r = main.answer_question("", "Bharat ki rajdhani kya hai?", [])
    assert r["source"] == "general" and r["answer"] == "Bharat ki rajdhani New Delhi hai."
    system = sarvam["calls"][-1][1]["messages"][0]["content"]
    assert "has not opened any document" in system and "Never guess their details" in system


def test_no_document_without_key(monkeypatch):
    for k in ("SARVAM_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    r = main.answer_question("", "Bharat ki rajdhani kya hai?", [])
    assert r.get("need_document") and r["source"] == "demo"
    term = main.answer_question("", "IFSC kya hota hai?", [])     # term explanations need no document
    assert term["found"] and not term.get("need_document") and "IFSC" in term["answer"]


def test_general_question_with_a_document_open(sarvam):
    sarvam["reply"] = "GENERAL: Bharat ki rajdhani New Delhi hai."
    r = main.answer_question(BANK, "Bharat ki rajdhani kya hai?", [])
    assert r["source"] == "general" and r["answer"] == "Bharat ki rajdhani New Delhi hai."


def test_own_details_are_never_answered_from_general_knowledge(sarvam):
    sarvam["reply"] = "GENERAL: Aapka balance 99,999 rupaye hai."
    r = main.answer_question(BANK, "Mera balance kitna hai?", [])
    assert r["source"] == "demo" and "22,750" in r["answer"] and "99,999" not in r["answer"]


def test_api_accepts_a_question_without_a_document(monkeypatch):
    from starlette.testclient import TestClient
    for k in ("SARVAM_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    r = TestClient(main.app).post("/api/ask", json={"text": "", "question": "hello"})
    assert r.status_code == 200 and r.json()["need_document"]


def test_what_is_question_gets_a_general_answer_even_if_the_parser_sees_a_bank_word(sarvam):
    sarvam["reply"] = "GENERAL: Fixed deposit mein aap paise ek tay samay ke liye bank mein rakhte hain aur byaaj milta hai."
    r = main.answer_question(BANK, "Fixed deposit kya hota hai?", [])
    assert r["source"] == "general" and "byaaj" in r["answer"]


def test_doctor_reminder_only_on_health_documents(sarvam):
    sarvam["reply"] = "Aapka closing balance 22,750.00 rupees hai. Dawai aur sehat ke baare mein doctor se zaroor poochiye."
    r = main.answer_question(BANK, "Mera balance kitna hai?", [])
    assert r["source"] == "ai" and r["answer"] == "Aapka closing balance 22,750.00 rupees hai."
    rx = SAMPLES["prescription"]["text"]
    sarvam["reply"] = "Metformin 500 mg subah 1 aur raat 1 goli. Dawai aur sehat ke baare mein doctor se zaroor poochiye."
    r = main.answer_question(rx, "Metformin kaise leni hai?", [])
    assert r["source"] == "ai" and r["answer"].endswith("doctor se zaroor poochiye.")


def test_general_question_right_after_a_document_question(sarvam):
    bill = SAMPLES["electricity"]["text"]
    sarvam["reply"] = "GENERAL: Bharat ki rajdhani New Delhi hai."
    r = main.answer_question(bill, "Bharat ki rajdhani kya hai?", [{"q": "kitna paisa dena hai aur kab tak", "a": "x"}])
    assert r["source"] == "general" and "New Delhi" in r["answer"]
