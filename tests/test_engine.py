"""Acceptance tests for the keyless engine (the core flow judges can run without any API key).

Run:  python -m pytest -q
"""

from app.engine import answer, detect_lang, summarize, parse
from app.samples import SAMPLES

S = {k: v["text"] for k, v in SAMPLES.items()}
NOT_FOUND = "Yeh jaankari is document mein nahi mili."


def ask(doc, q):
    return answer(S[doc], q)


# --- bank statement (table layout) -------------------------------------------

def test_account_number_spoken_digit_by_digit():
    r = ask("bank", "Account number kya hai?")
    assert "32450067891234" in r["answer"]
    assert "3 2 4 5, 0 0 6 7, 8 9 1 2, 3 4" in r["speech"]


def test_account_number_in_devanagari():
    r = ask("bank", "मेरा अकाउंट नंबर क्या है")
    assert r["lang"] == "hi" and "3 2 4 5" in r["speech"]


def test_totals_and_balance():
    assert "10,500" in ask("bank", "Total kitna kharcha hua?")["answer"]
    assert "15,000" in ask("bank", "kitna paisa jama hua")["answer"]
    r = ask("bank", "बैलेंस कितना बचा है")
    assert "22,750" in r["answer"] and "रुपये" in r["speech"]


def test_specific_transactions():
    assert "1,450" in ask("bank", "electricity bill kitna tha?")["answer"]
    r = ask("bank", "Ramesh ne kitna bheja")
    assert "3,000" in r["answer"] and "jama" in r["answer"]


def test_table_parsing_and_balance_check():
    d = parse(S["bank"])
    assert len(d.txns) == 7
    assert [t.kind for t in d.txns] == ["cr", "dr", "dr", "dr", "cr", "dr", "dr"]


def test_ocr_misread_amount_is_corrected_by_running_balance():
    text = ("Txn Date Description Debit Credit Balance\n"
            "01-10-2026 OPENING BALANCE 30,250.00\n"
            "@5-10-2026 BILLPAY ELECTRICITY 1,450.60 28,800.00\n")
    t = parse(text).txns[0]
    assert t.date == "05-10-2026" and t.amount == "1,450.00"


def test_ifsc_ocr_letter_o_fixed():
    assert "BJBK0001234" in answer("Account Statement\nIFSC BJBKO001234\nbalance", "IFSC code batao")["answer"]


def test_missing_information_is_not_guessed():
    r = ask("bank", "Mera PAN number kya hai?")
    assert r["answer"] == NOT_FOUND and r["found"] is False


def test_where_is_it_written():
    assert "upar" in ask("bank", "account number kahan likha hai")["answer"]


# --- bills and insurance -------------------------------------------------------

def test_electricity_bill():
    assert "1,368" in ask("electricity", "bill kitna hai")["answer"]
    assert "20-11-2026" in ask("electricity", "bill kab tak bharna hai")["answer"]
    assert "186" in ask("electricity", "kitne unit bijli lagi")["answer"]


def test_insurance():
    assert "6,240" in ask("insurance", "premium kitna hai")["answer"]
    assert "15-12-2026" in ask("insurance", "premium kab tak bharna hai")["answer"]
    assert "RAMESH KUMAR" in ask("insurance", "nominee kaun hai")["answer"]


# --- health ---------------------------------------------------------------------

def test_prescription_dosage_in_plain_words():
    r = ask("prescription", "metformin kaise leni hai")
    assert "subah 1 aur raat 1 goli" in r["answer"] and "khane ke baad" in r["answer"]
    assert "doctor" in r["answer"].lower()


def test_medicine_expiry_with_doctor_reminder():
    r = ask("medicine", "Is dawai ki expiry date kya hai?")
    assert "05/2028" in r["answer"] and "May 2028" in r["speech"] and "doctor" in r["answer"].lower()


def test_lab_report():
    r = ask("lab", "sugar kitni hai")
    assert "132" in r["answer"] and "zyada" in r["answer"]
    r = ask("lab", "kya sab normal hai")
    assert "Haemoglobin" in r["answer"] and "Cholesterol" not in r["answer"]


def test_unreadable_lab_value_is_not_guessed():
    text = "CARE DIAGNOSTICS\nLaboratory Test Report\nReference Range\nHaemoglobin Tie g/dL 12.0 - 15.0 Low\n"
    r = answer(text, "khoon kitna hai")
    assert "saaf nahi" in r["answer"] and "12.0" not in r["answer"]


# --- forms -----------------------------------------------------------------------

def test_form_fields_and_documents():
    r = ask("form", "Is form mein kya-kya bharna hai?")
    assert "7 details" in r["answer"] and "Bank Account Number and IFSC" in r["answer"]
    assert "Income certificate" in ask("form", "कौन से कागज़ लगेंगे")["answer"]
    assert ask("form", "Account number kya hai?")["answer"] == NOT_FOUND


# --- language and summaries ---------------------------------------------------------

def test_language_matches_question():
    assert detect_lang("What is my account number?") == "en"
    assert detect_lang("account number kya hai") == "hinglish"
    assert detect_lang("Is document ko samjhao") == "hinglish"
    assert detect_lang("खाता संख्या क्या है") == "hi"


def test_summary_for_each_sample():
    kinds = {k: summarize(t, "hinglish")["type"] for k, t in S.items()}
    assert kinds == {"bank": "bank", "electricity": "bill", "insurance": "insurance", "prescription": "prescription",
                     "medicine": "medicine", "lab": "lab", "form": "form"}


# --- explaining terms ---------------------------------------------------------------

def test_explains_terms_and_adds_document_value():
    r = ask("bank", "IFSC kya hota hai?")
    assert "branch" in r["answer"] and "BJBK0001234" in r["answer"] and r["intent"] == "explain"
    assert "Nominee woh vyakti" in ask("insurance", "nominee ka matlab kya hai")["answer"]
    assert "subah 1, dopahar 0, raat 1" in ask("prescription", "1-0-1 ka matlab kya hai")["answer"]
    assert "average blood sugar" in ask("lab", "HbA1c kya hota hai")["answer"]


def test_asking_for_a_value_is_not_an_explanation():
    assert ask("bank", "IFSC code kya hai?")["answer"] == "IFSC code hai: BJBK0001234."


# --- follow-up questions (no API key) -----------------------------------------------

def follow(doc, prev, q):
    return answer(S[doc], q, [{"q": prev, "a": ""}])


def test_follow_up_questions():
    assert "05-10-2026" in follow("bank", "electricity bill kitna tha?", "aur uski date?")["answer"]
    assert "18-10-2026" in follow("bank", "Ramesh ne kitna bheja", "kab bheja?")["answer"]
    r = follow("prescription", "metformin kaise leni hai", "aur amlodipine?")
    assert "Amlodipine" in r["answer"] and "Metformin" not in r["answer"]
    assert "15-12-2026" in follow("insurance", "premium kitna hai", "aur kab tak bharna hai?")["answer"]


def test_follow_up_does_not_break_new_questions():
    assert follow("bank", "account number kya hai", "Mera PAN number kya hai?")["answer"] == NOT_FOUND


def test_unrelated_question_is_not_glued_to_the_previous_one():
    # Seen on the live site: after a bill question, "Bharat ki rajdhani kya hai?" got the bill's last date.
    for q in ("Bharat ki rajdhani kya hai?", "mausam kaisa hai"):
        r = follow("electricity", "kitna paisa dena hai aur kab tak", q)
        assert "20-11-2026" not in r["answer"] and r["intent"] in (None, "search")
    r = follow("prescription", "metformin kaise leni hai", "amlodipine?")      # a bare subject still follows up
    assert "Amlodipine" in r["answer"] and "Metformin" not in r["answer"]
