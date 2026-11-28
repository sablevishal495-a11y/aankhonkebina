"""Keyless question-answering engine for AankhonKeBina.

Works without any API key, on real document layouts:
  - "Label : value" fields, several on one line, or labels with no colon
  - values on the line after their label
  - bank statement tables (Date | Description | Debit | Credit | Balance)
  - lab report tables (Test | Result | Unit | Reference range | Flag)
  - prescriptions in Indian 1-0-1 notation ("Tab. Metformin 500 mg 1-0-1 after food x 30 days")
  - OCR noise (IFSC "0" read as "O", collapsed spaces)

It understands questions in Hindi (Devanagari), Hinglish and English, and returns
  display: text shown on screen
  speech:  text tuned for text-to-speech (digits spaced, dates and amounts in words)

The rule that never changes: answers come only from the document text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dc_field

from .glossary import MEANING_WORDS, TERMS

# ===========================================================================
# Language
# ===========================================================================

DEVANAGARI = re.compile(r"[ऀ-ॿ]")
HINGLISH_WORDS = {
    "kya", "hai", "hain", "kitna", "kitni", "kitne", "mera", "meri", "mere", "kahan", "kaha", "batao",
    "bataiye", "bolo", "ka", "ki", "ke", "mein", "kaun", "kaunsi", "samjhao", "samjhaiye", "dawai", "dawa",
    "kab", "kaise", "isme", "iska", "iski", "ye", "yeh", "likha", "bharna", "bharni", "tha", "thi", "chahiye",
    "lagenge", "khata", "paisa", "paise", "kharcha", "jama", "aur", "uski", "uska", "tareekh", "tarikh", "naam",
    "konsa", "kis", "liye", "karna", "hua", "hui", "aaya", "aayi", "dena", "lena", "leni", "kitni", "sab",
    "theek", "zyada", "kam", "kuch", "koi", "nahi", "par", "se", "tak", "wala", "wali", "bijli", "beema", "ko", "bhi",
}
ENGLISH_WORDS = {
    "what", "is", "the", "my", "how", "where", "when", "which", "who", "please", "tell", "me", "of", "this",
    "in", "are", "do", "does", "i", "to", "for", "much", "many", "explain", "read", "should", "take", "can",
    "you", "a", "an", "it", "and", "was", "did", "have", "has", "any", "there", "be", "will", "pay",
}


def detect_lang(text: str) -> str:
    """'hi' (Devanagari), 'hinglish' (Hindi in Latin script) or 'en'."""
    if DEVANAGARI.search(text or ""):
        return "hi"
    words = re.findall(r"[a-z]+", (text or "").lower())
    hinglish = sum(w in HINGLISH_WORDS for w in words)
    english = sum(w in ENGLISH_WORDS for w in words)
    return "hinglish" if hinglish and hinglish >= english else "en"


def L(lang: str, en: str, hinglish: str, hi: str) -> str:
    return {"en": en, "hinglish": hinglish, "hi": hi}[lang]


def end(lang: str) -> str:
    return "।" if lang == "hi" else "."


NOT_FOUND = {
    "en": "I couldn't find this information in the document.",
    "hinglish": "Yeh jaankari is document mein nahi mili.",
    "hi": "यह जानकारी इस दस्तावेज़ में नहीं मिली।",
}
DOCTOR = {
    "en": "Please confirm with your doctor.",
    "hinglish": "Dawai aur sehat ke baare mein doctor se zaroor poochiye.",
    "hi": "दवा और सेहत के बारे में डॉक्टर से ज़रूर पूछिए।",
}
UNSURE = {
    "en": "I didn't understand the question. You can ask about a number, amount, date, name, medicine or test, or say 'explain this document'.",
    "hinglish": "Main sawaal samajh nahi paaya. Aap koi number, amount, tareekh, naam, dawai ya test ke baare mein poochiye, ya boliye 'document samjhao'.",
    "hi": "मैं सवाल समझ नहीं पाया। आप कोई नंबर, राशि, तारीख, नाम, दवा या जाँच के बारे में पूछिए, या बोलिए 'दस्तावेज़ समझाओ'।",
}

# ===========================================================================
# Speech formatting
# ===========================================================================

MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
             "October", "November", "December"]
MONTHS_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर",
             "नवंबर", "दिसंबर"]
MON_ABBR = {m[:3].lower(): i for i, m in enumerate(MONTHS_EN)}

DATE_DMY = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})\b")
DATE_DMONY = re.compile(r"\b(\d{1,2})[ -]([A-Za-z]{3})[a-z]*[ -](\d{4})\b")
DATE_MY = re.compile(r"(?<![\d/.-])(\d{1,2})[/.-](\d{4})\b")
AMOUNT_RS = re.compile(r"(?:rs\.?|inr|₹)\s*(\d[\d,]*)(?:\.(\d{1,2}))?", re.I)
NUM_AMOUNT = re.compile(r"(?<![\d.])(\d{1,3}(?:,\d{2,3})+|\d+)(?:\.(\d{2}))?(?![\d,])")


def spell_digits(value: str) -> str:
    """'32450067891234' -> '3 2 4 5, 0 0 6 7, 8 9 1 2, 3 4'."""
    chars = [c for c in value if c.isalnum()]
    groups = ["".join(chars[i:i + 4]) for i in range(0, len(chars), 4)]
    return ", ".join(" ".join(g) for g in groups)


def rupees_word(lang):
    return L(lang, "rupees", "rupaye", "रुपये")


def speak_amount(value: str, lang: str) -> str:
    m = AMOUNT_RS.search(value) or NUM_AMOUNT.search(value)
    if not m:
        return value
    whole, paise = m.group(1), int(m.group(2) or 0)
    out = f"{whole} {rupees_word(lang)}"
    if paise:
        out += f" {L(lang, 'and', 'aur', 'और')} {paise} {L(lang, 'paise', 'paise', 'पैसे')}"
    return out


def speak_dates(value: str, lang: str) -> str:
    months = MONTHS_HI if lang == "hi" else MONTHS_EN

    def dmy(m):
        d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
        if len(y) == 2:
            y = "20" + y
        return f"{d} {months[mo - 1]} {y}" if 1 <= mo <= 12 and 1 <= d <= 31 else m.group(0)

    def dmony(m):
        mo = MON_ABBR.get(m.group(2).lower()[:3])
        return f"{int(m.group(1))} {months[mo]} {m.group(3)}" if mo is not None else m.group(0)

    def my(m):
        mo = int(m.group(1))
        return f"{months[mo - 1]} {m.group(2)}" if 1 <= mo <= 12 else m.group(0)

    value = DATE_DMY.sub(dmy, value)
    value = DATE_DMONY.sub(dmony, value)
    return DATE_MY.sub(my, value)


def speak_text(value: str, lang: str) -> str:
    value = AMOUNT_RS.sub(lambda m: speak_amount(m.group(0), lang), value)
    value = speak_dates(value, lang)
    # Long digit runs (IDs, phone numbers) are read in small groups.
    value = re.sub(r"\b\d(?:[\d ]{7,}\d)\b", lambda m: spell_digits(m.group(0)), value)
    return value


def to_speech(value: str, kind: str, lang: str) -> str:
    if kind == "digits":
        return spell_digits(value)
    if kind == "code":
        return " ".join(c for c in value if c.isalnum())
    if kind == "amount":
        return speak_amount(value, lang)
    return speak_text(value, lang)


def indian(n: float) -> str:
    """12345678.5 -> '1,23,45,678.50'."""
    whole, frac = f"{n:.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        head = re.sub(r"(\d)(?=(\d{2})+$)", r"\1,", head)
        whole = f"{head},{tail}"
    return f"{whole}.{frac}"


def to_number(s: str) -> float | None:
    try:
        return float(s.replace(",", "").replace("₹", "").strip())
    except ValueError:
        return None


# ===========================================================================
# Parsing
# ===========================================================================

@dataclass
class Line:
    text: str
    index: int
    page: int


@dataclass
class Field:
    label: str
    value: str
    line: Line


BLANK = re.compile(r"^[_\-.\s]*$")

# Labels that often share a line with others, used to split OCR text where spaces collapsed.
KNOWN_LABELS = [
    "age/sex", "age", "sex", "date", "bill date", "due date", "report date", "sample date", "ifsc code", "ifsc",
    "account type", "meter no", "current reading", "units consumed", "total credits", "total debits",
    "reg. no", "account type", "nominee", "branch",
]
SPLIT_KNOWN = re.compile(r"\s(?=(?:%s)\s*:)" % "|".join(re.escape(k) for k in sorted(set(KNOWN_LABELS), key=len, reverse=True)), re.I)


@dataclass
class Doc:
    text: str
    lines: list
    fields: list
    kind: str = "other"
    txns: list = dc_field(default_factory=list)
    balances: dict = dc_field(default_factory=dict)
    tests: list = dc_field(default_factory=list)
    meds: list = dc_field(default_factory=list)

    @property
    def pages(self):
        return max((l.page for l in self.lines), default=1)


def parse(text: str) -> Doc:
    lines: list[Line] = []
    for page_no, page in enumerate((text or "").split("\f"), start=1):
        for raw in page.splitlines():
            s = raw.strip()
            if s:
                lines.append(Line(s, len(lines), page_no))
    fields: list[Field] = []
    for ln in lines:
        for seg in re.split(r"\s{2,}|\t", re.sub(r"\s+:", " :", ln.text)):
            for piece in (SPLIT_KNOWN.split(seg) if seg.count(":") > 1 else [seg]):
                if ":" not in piece:
                    continue
                label, _, value = piece.partition(":")
                if re.match(r"^\s*\d{1,2}$", label) and re.match(r"^\d{2}", value):  # a time like 10:30
                    continue
                label = re.sub(r"^\s*\d+[.)]\s*", "", label).strip(" .-")
                if 0 < len(label) <= 50 and re.search(r"[A-Za-zऀ-ॿ]", label):
                    fields.append(Field(label, value.strip(), ln))
    doc = Doc(text or "", lines, fields)
    doc.kind = doc_type(text)
    doc.txns, doc.balances = parse_transactions(lines)
    doc.tests = parse_tests(lines) if doc.kind == "lab" else []
    doc.meds = parse_medicines(lines)
    return doc


KIND_WORDS = {
    "bank": ["account number", "statement", "ifsc", "balance", "debit", "credit", "neft", "upi", "withdrawal", "passbook"],
    "bill": ["electricity", "units consumed", "meter", "consumer", "amount payable", "reading", "kwh", "bill date", "arrears"],
    "insurance": ["policy", "premium", "sum assured", "nominee", "insurance", "maturity", "grace period"],
    "lab": ["reference range", "test name", "result", "haemoglobin", "hemoglobin", "mg/dl", "diagnostics", "laboratory", "report date", "g/dl"],
    "prescription": ["rx", "tab.", "diagnosis", "advice", "next visit", "reg. no", "mbbs", "cap.", "syp."],
    "medicine": ["batch", "mfg", "exp.", "expiry", "m.r.p", "mrp", "tablets ip", "store below", "each tablet", "uncoated tablet"],
    "form": ["application", "form", "____", "fill in", "documents to attach", "signature of applicant", "applicant"],
}


def doc_type(text: str) -> str:
    t = (text or "").lower()
    score = {k: sum(w in t for w in words) for k, words in KIND_WORDS.items()}
    if re.search(r"\b[0-2]-[0-2]-[0-2]\b", t):
        score["prescription"] += 2
    best = max(score, key=score.get)
    return best if score[best] >= 2 else "other"


# --- tables -----------------------------------------------------------------

DATE_START = re.compile(r"^(\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{1,2}[ -][A-Za-z]{3}[a-z]*[ -]\d{2,4})\s+(.*)$")
TABLE_AMT = re.compile(r"(?:(?:rs\.?|inr|₹)\s*)?(\d{1,3}(?:,\d{2,3})+(?:\.\d{2})?|\d+\.\d{2})(?:\s*(cr|dr)\b)?", re.I)


@dataclass
class Txn:
    date: str
    desc: str
    amount: str
    kind: str        # "cr" | "dr" | ""
    line: Line


OCR_DIGIT = str.maketrans({"O": "0", "o": "0", "Q": "0", "@": "0", "D": "0", "I": "1", "l": "1", "|": "1", "S": "5", "B": "8"})


def fix_ocr_date(text: str) -> str:
    """'@5-10-2026' -> '05-10-2026', '93-10-2026' -> '03-10-2026' (common OCR slips at the start of a table row)."""
    m = re.match(r"^([0-9OoQ@DIl|SB]{1,2})([/.-])([0-9OoQ@DIl|SB]{1,2})\2(\d{2,4})\b", text)
    if not m:
        return text
    d, sep, mo, y = m.group(1).translate(OCR_DIGIT), m.group(2), m.group(3).translate(OCR_DIGIT), m.group(4)
    if not (d.isdigit() and mo.isdigit()):
        return text
    if int(d) > 31 and len(d) == 2:
        d = "0" + d[1]
    return f"{d}{sep}{mo}{sep}{y}" + text[m.end():]


def parse_transactions(lines):
    txns, balances, prev = [], {}, None
    for ln in lines:
        ln = Line(fix_ocr_date(ln.text), ln.index, ln.page)
        m = DATE_START.match(ln.text)
        if not m:
            continue
        date, rest = m.group(1), m.group(2)
        amts = list(TABLE_AMT.finditer(rest))
        if not amts:
            continue
        desc = rest[:amts[0].start()].strip()
        desc = re.sub(r"\s+[A-Z]*\d[A-Z0-9/-]{4,}\s*$", "", desc)       # drop a trailing reference number
        desc = re.sub(r"\s{2,}", " ", desc).strip(" -/")
        desc = re.sub(r"\bWDL\b", "WITHDRAWAL", desc)
        desc = re.sub(r"\bBILLPAY\b", "BILL PAYMENT", desc)
        desc = re.sub(r"\b(NEFT|IMPS|RTGS)\s+CR\b", r"\1 CREDIT", desc)
        desc = re.sub(r"\b(NEFT|IMPS|RTGS)\s+DR\b", r"\1 DEBIT", desc)
        low = desc.lower()
        values = [to_number(a.group(1)) for a in amts]
        if "opening balance" in low or "b/f" in low or "brought forward" in low:
            balances["opening"] = (amts[-1].group(1), ln)
            prev = values[-1]
            continue
        if "closing balance" in low or "c/f" in low or "carried forward" in low:
            balances["closing"] = (amts[-1].group(1), ln)
            continue
        marker = (amts[0].group(2) or "").lower()
        amount = amts[0].group(1)
        kind = marker
        if len(values) >= 2 and prev is not None and values[-1] is not None:
            delta = round(values[-1] - prev, 2)
            if not kind:
                kind = "cr" if delta > 0 else "dr"
            # Cross-check against the running balance: if OCR misread the amount, trust the balances.
            if abs(abs(delta) - (values[0] or 0)) > 0.009 and abs(delta) > 0:
                amount = indian(abs(delta))
        if not kind:
            kind = "cr" if re.search(r"\b(cr|credit|deposit|salary|pension|refund|interest)\b", low) else "dr"
        if len(values) >= 2:
            prev = values[-1]
            balances["last"] = (amts[-1].group(1), ln)
        txns.append(Txn(date, desc, amount, kind, ln))
    return txns, balances


@dataclass
class Test:
    name: str
    result: str
    unit: str
    range: str
    flag: str        # "high" | "low" | "normal" | ""
    line: Line


TEST_ROW = re.compile(
    r"^(?P<name>[A-Za-z][A-Za-z0-9 ().,/-]*?[A-Za-z0-9)])\s+(?P<result>\d+(?:\.\d+)?)\s*(?P<unit>[A-Za-z%µ/^0-9.]*[A-Za-z%])?"
    r"\s*(?P<range>(?:[<>]=?\s*\d+(?:\.\d+)?)|(?:\d+(?:\.\d+)?\s*[-–]\s*\d+(?:\.\d+)?))?\s*(?P<flag>high|low|normal|h|l|n)?\s*$",
    re.I,
)


def parse_tests(lines):
    tests = []
    for ln in lines:
        if DATE_START.match(ln.text) or ":" in ln.text:
            continue
        m = TEST_ROW.match(re.sub(r"\s+", " ", ln.text))
        if not m or not (m.group("range") or m.group("unit")):
            continue
        name = re.sub(r"(?i)\bhba[il1|]c\b", "HbA1c", m.group("name").strip())
        if len(name) < 2 or name.lower() in ("test name", "test"):
            continue
        garbled = re.search(r"\s(\S+)\s+(g/dl|mg/dl|%|u/l|iu/l|uiu/ml|mmol/l|ng/ml|pg/ml|cells/cumm)\b", name, re.I)
        if garbled:  # OCR could not read the result value; never report a neighbouring number instead
            tests.append(Test(name[:garbled.start()].strip(), "", garbled.group(2), "", (m.group("flag") or "").lower().replace("h", "high").replace("l", "low") if len(m.group("flag") or "") == 1 else (m.group("flag") or "").lower(), ln))
            continue
        flag = (m.group("flag") or "").lower()
        flag = {"h": "high", "l": "low", "n": "normal"}.get(flag, flag)
        rng = (m.group("range") or "").strip()
        if not flag and rng:
            val = float(m.group("result"))
            nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", rng)]
            if rng.startswith("<"):
                flag = "high" if val >= nums[0] else "normal"
            elif rng.startswith(">"):
                flag = "low" if val <= nums[0] else "normal"
            elif len(nums) == 2:
                flag = "low" if val < nums[0] else "high" if val > nums[1] else "normal"
        tests.append(Test(name, m.group("result"), (m.group("unit") or "").strip(), rng, flag, ln))
    return tests


@dataclass
class Med:
    form: str
    name: str
    schedule: tuple | None      # (morning, afternoon, night)
    timing: str
    days: str
    line: Line


MED_START = re.compile(r"^\s*(?:\d+[.)]\s*)?(tab|tablet|cap|capsule|syp|syrup|inj|injection|oint|drops?)\b\.?\s*", re.I)
SCHEDULE = re.compile(r"\b([0-3](?:\.5|½)?)\s*-\s*([0-3](?:\.5|½)?)\s*-\s*([0-3](?:\.5|½)?)\b")
TIMINGS = [
    ("after food", "after food", "khane ke baad", "खाने के बाद"),
    ("after meals", "after food", "khane ke baad", "खाने के बाद"),
    ("before food", "before food", "khane se pehle", "खाने से पहले"),
    ("before meals", "before food", "khane se pehle", "खाने से पहले"),
    ("empty stomach", "on an empty stomach", "khaali pet", "खाली पेट"),
    ("before breakfast", "before breakfast", "naashte se pehle", "नाश्ते से पहले"),
    ("bedtime", "at bedtime", "sone se pehle", "सोने से पहले"),
    ("morning", "in the morning", "subah", "सुबह"),
    ("night", "at night", "raat ko", "रात को"),
]


def parse_medicines(lines):
    meds = []
    for ln in lines:
        m = MED_START.match(ln.text)
        sched = SCHEDULE.search(ln.text)
        if not m and not sched:
            continue
        if not m and not re.search(r"\b\d+\s?(mg|ml|mcg)\b", ln.text, re.I):
            continue
        body = ln.text[m.end():] if m else re.sub(r"^\s*\d+[.)]\s*", "", ln.text)
        cut = re.search(r"\s{2,}|\b[0-3](?:\.5|½)?\s*-\s*[0-3]|\bx\s*\d+|\bafter\b|\bbefore\b", body)
        name = (body[:cut.start()] if cut else body).strip(" -")
        low = ln.text.lower()
        timing = next((t for t in TIMINGS if t[0] in low), None)
        days = re.search(r"(?:x|for)\s*(\d+)\s*(day|days|week|weeks|month|months)", low)
        meds.append(Med(
            form=(m.group(1).lower() if m else "tab"),
            name=name,
            schedule=sched.groups() if sched else None,
            timing=timing,
            days=f"{days.group(1)} {days.group(2)}" if days else "",
            line=ln,
        ))
    return meds


def describe_med(med: Med, lang: str) -> str:
    parts = [med.name]
    if med.schedule:
        slots = [L(lang, "morning", "subah", "सुबह"), L(lang, "afternoon", "dopahar", "दोपहर"), L(lang, "night", "raat", "रात")]
        taken = [f"{slots[i]} {n}" for i, n in enumerate(med.schedule) if n not in ("0",)]
        if taken:
            liquid = med.form.startswith(("syp", "syr", "drop", "inj", "oint"))
            unit = L(lang, " dose", " khuraak", " खुराक") if liquid else L(lang, " tablet", " goli", " गोली")
            parts.append(join_list(taken, lang) + unit)
    if med.timing and not (med.schedule and med.timing[0] in ("morning", "night")):
        parts.append(L(lang, med.timing[1], med.timing[2], med.timing[3]))
    if med.days:
        n, unit = med.days.split()
        unit_l = {"day": ("days", "din", "दिन"), "week": ("weeks", "hafte", "हफ़्ते"), "month": ("months", "mahine", "महीने")}[unit.rstrip("s")]
        parts.append(L(lang, f"for {n} {unit_l[0]}", f"{n} {unit_l[1]} tak", f"{n} {unit_l[2]} तक"))
    return ", ".join(parts)


# --- generic value lookup ------------------------------------------------------

def extract(text: str, kind: str):
    text = text.strip()
    if not text or BLANK.match(text):
        return None
    if kind == "digits":
        m = re.search(r"\d[\d -]{4,}\d", text)
        return m.group(0).strip() if m else None
    if kind == "code":
        m = re.search(r"\b[A-Za-z]{4}[0Oo][A-Za-z0-9]{6}\b", text) or re.search(r"\b(?=[A-Za-z0-9-]*\d)[A-Za-z0-9-]{5,}\b", text)
        return m.group(0) if m else None
    if kind == "amount":
        m = AMOUNT_RS.search(text) or TABLE_AMT.search(text) or NUM_AMOUNT.search(text)
        return m.group(0).strip() if m else None
    first = re.split(r"\s{2,}", text)[0].strip(" :-")
    return first or None


def find_value(doc: Doc, labels: list, kind: str = "text"):
    """Look for a labelled value: fields first, then label words anywhere in a line, then the next line."""
    for wanted in labels:
        for f in doc.fields:
            if wanted in f.label.lower():
                v = extract(f.value, kind)
                if v:
                    return Field(f.label, v, f.line)
    for wanted in labels:
        for i, ln in enumerate(doc.lines):
            low = ln.text.lower()
            idx = low.find(wanted)
            if idx < 0 or (idx > 0 and low[idx - 1].isalnum()):
                continue
            rest = ln.text[idx + len(wanted):]
            rest = re.sub(r"^[\s:.\-–#]*(?:no\.?|number|code)?[\s:.\-–#]*", "", rest, flags=re.I)
            v = extract(rest, kind)
            if not v and not rest.strip() and len(ln.text.split()) <= 5 and i + 1 < len(doc.lines) \
                    and not DATE_START.match(doc.lines[i + 1].text):
                v = extract(doc.lines[i + 1].text, kind)
            if v:
                return Field(wanted, v, ln)
    return None


# ===========================================================================
# Intents
# ===========================================================================

@dataclass
class Intent:
    name: str
    words: list
    labels: list
    kind: str = "text"
    names: tuple = ("", "", "")
    only: tuple = ()          # document kinds this intent applies to (empty = all)


def I(name, words, labels=(), kind="text", names=("", "", ""), only=()):
    return Intent(name, list(words), list(labels), kind, names, tuple(only))


INTENTS = [
    I("ifsc", ["ifsc", "आईएफएससी", "आई एफ एस सी"], ["ifsc"], "code", ("IFSC code", "IFSC code", "आईएफएससी कोड")),
    I("pan", ["pan", "पैन"], ["pan"], "code", ("PAN number", "PAN number", "पैन नंबर")),
    I("aadhaar", ["aadhaar", "aadhar", "adhar", "आधार"], ["aadhaar", "aadhar"], "digits", ("Aadhaar number", "Aadhaar number", "आधार नंबर")),
    I("policy_number", ["policy number", "policy no", "policy", "पॉलिसी"], ["policy number", "policy no"], "digits",
      ("policy number", "Policy number", "पॉलिसी नंबर")),
    I("consumer_number", ["consumer", "upbhokta", "उपभोक्ता", "कंज्यूमर"], ["consumer no", "consumer number", "ca no"], "digits",
      ("consumer number", "Consumer number", "उपभोक्ता नंबर")),
    I("meter", ["meter number", "meter no", "मीटर नंबर"], ["meter no", "meter number"], "code", ("meter number", "Meter number", "मीटर नंबर")),
    I("batch", ["batch", "बैच"], ["batch no", "batch"], "code", ("batch number", "Batch number", "बैच नंबर")),
    I("account_number", ["account number", "account no", "a/c", "khata number", "khata sankhya", "account", "khata",
                         "खाता", "अकाउंट", "एकाउंट"], ["account number", "account no", "a/c no", "खाता संख्या"], "digits",
      ("account number", "Account number", "अकाउंट नंबर")),
    I("mobile", ["mobile", "phone", "contact", "helpline", "customer care", "complaint", "shikayat", "मोबाइल", "फ़ोन", "फोन",
                 "हेल्पलाइन", "शिकायत"], ["customer care", "helpline", "phone", "mobile", "contact", "toll free"], "digits",
      ("phone number", "Phone number", "फ़ोन नंबर")),
    I("premium", ["premium", "kist", "kisht", "प्रीमियम", "किस्त"], ["premium amount", "premium"], "amount",
      ("premium amount", "Premium", "प्रीमियम")),
    I("sum_assured", ["sum assured", "beema rashi", "bima rashi", "kitne ka beema", "cover", "बीमा राशि", "कितने का बीमा"],
      ["sum assured", "cover amount"], "amount", ("sum assured", "Beema rashi", "बीमा राशि")),
    I("nominee", ["nominee", "नॉमिनी", "नामांकित"], ["nominee"], "text", ("nominee", "Nominee", "नॉमिनी")),
    I("grace", ["grace", "chhoot", "chhut", "ग्रेस", "छूट"], ["grace period"], "text", ("grace period", "Grace period", "ग्रेस पीरियड")),
    I("opening_balance", ["opening", "shuru", "shuruaat", "शुरुआती", "ओपनिंग"], [], "special"),
    I("total_debit", ["kharch", "kharcha", "spent", "spend", "debit", "nikala", "nikasi", "withdraw", "gaya", "gaye",
                      "खर्च", "खर्चा", "निकासी", "निकाला", "डेबिट"], [], "special", only=("bank",)),
    I("total_credit", ["credit", "deposit", "aaya", "aaye", "aamdani", "received", "क्रेडिट", "आया", "आए"], [], "special",
      only=("bank",)),
    I("submit_where", ["jama karna", "jama karu", "jama kare", "kahan jama", "kahan dena", "kahan de", "submit",
                       "कहाँ जमा", "कहां जमा", "जमा करना", "जमा करें", "कहाँ देना", "कहां देना"], [], "special"),
    I("total_credit_jama", ["jama", "जमा"], [], "special", only=("bank",)),
    I("balance", ["balance", "baki", "baaki", "bacha", "shesh", "बैलेंस", "शेष", "बाकी", "बचा", "बचे"], [], "special"),
    I("units", ["unit", "units", "kitni bijli", "consumption", "यूनिट"], ["units consumed", "units", "consumption"], "text",
      ("units used", "Kul unit", "कुल यूनिट")),
    I("expiry", ["expiry", "expire", "exp", "khatam", "samapti", "valid", "एक्सपायरी", "समाप्ति", "खत्म", "ख़त्म"],
      ["exp. date", "expiry date", "exp date", "expiry", "valid till", "valid upto", "use before", "exp"], "text",
      ("expiry date", "Expiry date", "एक्सपायरी की तारीख")),
    I("mfg", ["manufactur", "mfg", "bani", "banane", "बनी", "निर्माण"], ["mfg. date", "mfg date", "manufacturing date", "mfd"], "text",
      ("manufacturing date", "Banane ki tareekh", "बनने की तारीख")),
    I("price", ["mrp", "m.r.p", "price", "keemat", "kimat", "daam", "kitne ki", "कीमत", "दाम"], ["m.r.p", "mrp", "price"], "amount",
      ("price (MRP)", "Keemat (MRP)", "कीमत (MRP)")),
    I("abnormal", ["normal", "abnormal", "high", "low", "zyada", "jyada", "kam", "gadbad", "theek", "problem", "sahi",
                   "सामान्य", "ज़्यादा", "ज्यादा", "कम", "गड़बड़", "ठीक", "नॉर्मल"], [], "special", only=("lab",)),
    I("dosage", ["dosage", "dose", "take", "kaise le", "kab le", "kitni baar", "kitni goli", "how to take", "how many times",
                 "khani", "khana hai", "खुराक", "कैसे ले", "कब ले", "कितनी बार", "डोज़", "डोज", "खानी"], ["dosage", "dose"], "special"),
    I("medicines", ["medicine", "medicines", "dawai", "dawa", "dawaiyan", "tablet", "goli", "दवा", "दवाई", "दवाइयां",
                    "दवाइयाँ", "गोली", "मेडिसिन"], [], "special"),
    I("diagnosis", ["diagnosis", "bimari", "beemari", "rog", "problem kya", "बीमारी", "रोग", "निदान"], ["diagnosis"], "text",
      ("diagnosis", "Bimari", "बीमारी")),
    I("advice", ["advice", "salah", "parhez", "precaution", "सलाह", "परहेज़", "परहेज"], ["advice"], "text", ("advice", "Salah", "सलाह")),
    I("next_visit", ["next visit", "agli", "visit", "follow", "dobara aana", "फिर कब", "अगली", "दोबारा आना"],
      ["next visit", "follow-up", "follow up", "review on", "review after"], "text", ("next visit", "Agli visit", "अगली विज़िट")),
    I("last_date", ["last date", "due date", "antim", "aakhri", "akhri", "deadline", "kab tak", "due", "अंतिम", "आखिरी",
                    "आख़िरी", "कब तक"], ["last date", "due date", "pay by", "submit by", "deadline"], "text",
      ("last date", "Aakhri tareekh", "आखिरी तारीख")),
    I("documents_required", ["documents", "document lagenge", "attach", "kagaz", "kaagaz", "papers", "दस्तावेज़ लगेंगे",
                             "कागज़", "कागज", "डॉक्यूमेंट लगेंगे"], [], "special", only=("form", "other")),
    I("fields", ["bharna", "bharni", "bharne", "fill", "details", "detail", "field", "भरना", "भरनी", "भरने", "डिटेल्स"],
      [], "special", only=("form", "other")),
    I("transactions", ["transaction", "len den", "len-den", "lenden", "kahan kharch", "kis par", "kis cheez", "statement batao",
                       "लेन-देन", "लेनदेन", "ट्रांजैक्शन"], [], "special", only=("bank",)),
    I("total_amount", ["total", "kul", "amount", "rashi", "raashi", "kitna paisa", "kitne paise", "bill", "dena", "pay",
                       "payable", "bharna", "कुल", "टोटल", "राशि", "अमाउंट", "कितना पैसा", "कितने पैसे", "बिल", "देना"],
      ["net amount payable", "net payable", "amount payable", "payable amount", "total amount", "net amount", "grand total",
       "amount due", "total due", "total payable", "bill amount", "payable", "total"], "amount", ("amount to pay", "Kul rakam", "कुल राशि")),
    I("period", ["period", "mahine", "month", "kis mahine", "avadhi", "अवधि", "महीने"],
      ["statement period", "billing period", "period"], "text", ("period", "Avadhi", "अवधि")),
    I("branch", ["branch", "shakha", "शाखा", "ब्रांच"], ["branch"], "text", ("branch", "Branch", "ब्रांच")),
    I("plan", ["plan", "yojana", "योजना", "प्लान"], ["plan"], "text", ("plan", "Plan", "प्लान")),
    I("doctor", ["doctor", "dr", "daktar", "डॉक्टर", "डाक्टर"], ["ref. by", "referred by", "doctor", "dr."], "text",
      ("doctor", "Doctor", "डॉक्टर")),
    I("age", ["age", "umar", "umr", "उम्र", "आयु"], ["age/sex", "age"], "text", ("age", "Umar", "उम्र")),
    I("address", ["address", "pata", "पता"], ["address"], "text", ("address", "Pata", "पता")),
    I("name", ["naam", "name", "kiska", "kiske", "नाम", "किसका", "किसके"],
      ["account name", "account holder", "policy holder", "consumer name", "patient name", "patient", "applicant name",
       "customer name", "name"], "text", ("name", "Naam", "नाम")),
    I("date", ["date", "tarikh", "tareekh", "din", "kab", "तारीख", "डेट", "दिनांक", "कब"], [], "special"),
    I("summary", ["samjhao", "samjha", "samjhaiye", "explain", "summary", "saransh", "kya likha", "kya hai ye", "ye kya hai",
                  "yeh kya hai", "about", "padh", "read", "batao isme", "kis baare", "समझाओ", "समझाइए", "सारांश", "क्या लिखा",
                  "क्या है", "पढ़", "किस बारे"], [], "special"),
]

INTENT_BY_NAME = {i.name: i for i in INTENTS}
WHERE_WORDS = ["kahan", "kaha", "where", "kidhar", "कहाँ", "कहां", "किधर"]

LAB_SYNONYMS = {
    "haemoglobin": ["haemoglobin", "hemoglobin", "hb", "khoon", "खून", "हीमोग्लोबिन"],
    "sugar": ["sugar", "glucose", "shugar", "शुगर", "शक्कर", "ग्लूकोज"],
    "hba1c": ["hba1c", "a1c", "teen mahine", "3 mahine"],
    "cholesterol": ["cholesterol", "कोलेस्ट्रॉल", "कोलेस्ट्रोल"],
    "tsh": ["tsh", "thyroid", "थायराइड", "थाइरॉइड"],
    "vitamin": ["vitamin", "विटामिन"],
    "creatinine": ["creatinine", "kidney", "किडनी"],
    "platelet": ["platelet", "प्लेटलेट"],
}


def _has(q: str, word: str) -> bool:
    if DEVANAGARI.search(word):
        return word in q
    pattern = r"(?<![a-z])" + re.escape(word) + (r"" if (len(word) >= 5 or " " in word) else r"(?![a-z])")
    return re.search(pattern, q) is not None


def find_intent(q: str, kind: str):
    for intent in INTENTS:
        if intent.only and kind not in intent.only:
            continue
        if any(_has(q, w) for w in intent.words):
            return intent
    return None


def location_text(line: Line, doc: Doc, lang: str) -> str:
    ratio = line.index / max(len(doc.lines) - 1, 1)
    pos = ("top", "upar wale hisse mein", "ऊपरी हिस्से में") if ratio < 0.34 else \
          ("middle", "beech wale hisse mein", "बीच वाले हिस्से में") if ratio < 0.67 else \
          ("bottom", "neeche wale hisse mein", "निचले हिस्से में")
    page = L(lang, f", on page {line.page}", f", page {line.page} par", f", पेज {line.page} पर") if doc.pages > 1 else ""
    return L(lang, f"It is written near the {pos[0]} of the document{page}.",
             f"Yeh document ke {pos[1]} likha hai{page}.",
             f"यह दस्तावेज़ के {pos[2]} लिखा है{page}।")


def join_list(items, lang):
    items = [i for i in items if i]
    if len(items) <= 1:
        return items[0] if items else ""
    return ", ".join(items[:-1]) + L(lang, " and ", " aur ", " और ") + items[-1]


def is_statement(name, value, lang):
    value = value.rstrip(" .।")
    return L(lang, f"The {name} is {value}.", f"{name} hai: {value}.", f"{name} है: {value}।")


# ===========================================================================
# Bank helpers
# ===========================================================================

def bank_totals(doc: Doc):
    """(debits, credits, computed?) as display strings."""
    d = find_value(doc, ["total debits", "total debit", "total withdrawals", "debits"], "amount")
    c = find_value(doc, ["total credits", "total credit", "total deposits", "credits"], "amount")
    computed = False
    if (not d or not c) and doc.txns:
        computed = True
        dsum = sum(to_number(t.amount) or 0 for t in doc.txns if t.kind == "dr")
        csum = sum(to_number(t.amount) or 0 for t in doc.txns if t.kind == "cr")
        d = d or Field("debits", indian(dsum), doc.txns[0].line)
        c = c or Field("credits", indian(csum), doc.txns[0].line)
    return d, c, computed


def balance_check(doc: Doc) -> str:
    """Does opening balance + credits - debits equal the closing balance? Stated as a fact for the AI,
    so it doesn't redo the arithmetic itself (and get it wrong)."""
    opening, closing = bank_balance(doc, "opening"), bank_balance(doc)
    if not (opening and closing and doc.txns):
        return ""
    o, c = to_number(opening.value), to_number(closing.value)
    amounts = [to_number(t.amount) for t in doc.txns]
    if o is None or c is None or any(a is None for a in amounts):
        return ""
    net = sum(a if t.kind == "cr" else -a for a, t in zip(amounts, doc.txns))
    diff = round(o + net - c, 2)
    if abs(diff) < 0.01:
        return ("Balance check: opening balance plus credits minus debits equals the closing balance. "
                "The statement adds up; nothing is missing or wrong in the totals.")
    return (f"Balance check: opening balance plus credits minus debits does NOT equal the closing balance "
            f"(difference {indian(abs(diff))}). Some entry may be missing or misread.")


def bank_balance(doc: Doc, which="closing"):
    if which == "opening":
        if "opening" in doc.balances:
            v, ln = doc.balances["opening"]
            return Field("opening balance", v, ln)
        return find_value(doc, ["opening balance"], "amount")
    for wanted in ("closing balance", "available balance", "clear balance", "balance as on"):
        for f in doc.fields:
            v = extract(f.value, "amount") if wanted in f.label.lower() else None
            if v:
                return Field(f.label, v, f.line)
    for key in ("closing", "last"):
        if key in doc.balances:
            v, ln = doc.balances[key]
            return Field("balance", v, ln)
    return find_value(doc, ["closing balance", "available balance", "balance"], "amount")


def rs(v: str) -> str:
    v = v.strip()
    return v if re.match(r"(?i)rs|inr|₹", v) else f"Rs {v}"


# ===========================================================================
# Summaries
# ===========================================================================

def title_of(doc: Doc) -> str:
    for ln in doc.lines[:3]:
        t = re.sub(r"\(sample\)", "", ln.text.split(":")[0], flags=re.I).strip(" -")
        if len(re.findall(r"[A-Za-z\u0900-\u097F]", t)) >= 3:
            return t.title() if t.isupper() else t
    return ""


def summarize(text: str, lang: str) -> dict:
    doc = parse(text)
    k = doc.kind
    get = lambda labels, kind="text": (find_value(doc, labels, kind) or Field("", "", None)).value
    name = get(INTENT_BY_NAME["name"].labels)
    org = title_of(doc)
    parts = []

    if k == "bank":
        period = get(["statement period", "period"])
        parts.append(L(lang, f"This is a bank statement from {org}" + (f" for {period}" if period else "") + ".",
                       f"Yeh {org} ka bank statement hai" + (f", {period} ka" if period else "") + ".",
                       f"यह {org} का बैंक स्टेटमेंट है" + (f", {period} का" if period else "") + "।"))
        if name:
            parts.append(L(lang, f"Account holder: {name}.", f"Khata {name} ke naam par hai.", f"खाता {name} के नाम पर है।"))
        d, c, _ = bank_totals(doc)
        if d and c:
            parts.append(L(lang, f"Total received {rs(c.value)}, total spent {rs(d.value)}.",
                           f"Kul jama {rs(c.value)}, kul kharch {rs(d.value)}.",
                           f"कुल जमा {rs(c.value)}, कुल खर्च {rs(d.value)}।"))
        bal = bank_balance(doc)
        if bal:
            parts.append(L(lang, f"Closing balance is {rs(bal.value)}.", f"Aakhri balance {rs(bal.value)} hai.",
                           f"आखिरी बैलेंस {rs(bal.value)} है।"))
        if doc.txns:
            parts.append(L(lang, f"There are {len(doc.txns)} transactions.", f"Isme {len(doc.txns)} len-den hain.",
                           f"इसमें {len(doc.txns)} लेन-देन हैं।"))
    elif k == "bill":
        amount = get(INTENT_BY_NAME["total_amount"].labels, "amount")
        due = get(["due date", "last date", "pay by"])
        units = get(["units consumed", "units"])
        parts.append(L(lang, f"This is a bill from {org}.", f"Yeh {org} ka bill hai.", f"यह {org} का बिल है।"))
        if amount:
            parts.append(L(lang, f"Amount to pay: {rs(amount)}", f"Kul {rs(amount)} dena hai", f"कुल {rs(amount)} देना है")
                         + (L(lang, f", by {due}.", f", {due} tak.", f", {due} तक।") if due else end(lang)))
        if units:
            parts.append(L(lang, f"{units} units were used.", f"{units} unit bijli use hui.", f"{units} यूनिट बिजली इस्तेमाल हुई।"))
    elif k == "insurance":
        prem, due = get(["premium amount", "premium"], "amount"), get(["due date"])
        policy = get(["policy number", "policy no"], "digits")
        parts.append(L(lang, f"This is a notice from {org}" + (f" for policy {policy}" if policy else "") + ".",
                       f"Yeh {org} ka notice hai" + (f", policy number {policy}" if policy else "") + ".",
                       f"यह {org} का नोटिस है" + (f", पॉलिसी नंबर {policy}" if policy else "") + "।"))
        if prem:
            parts.append(L(lang, f"Premium of {rs(prem)} is due" + (f" on {due}." if due else "."),
                           f"{rs(prem)} premium bharna hai" + (f", {due} tak." if due else "."),
                           f"{rs(prem)} प्रीमियम भरना है" + (f", {due} तक।" if due else "।")))
        grace = get(["grace period"])
        if grace:
            parts.append(L(lang, f"Grace period: {grace}.", f"Grace period: {grace}.", f"ग्रेस पीरियड: {grace}।"))
    elif k == "lab":
        parts.append(L(lang, f"This is a test report from {org}" + (f" for {name}" if name else "") + ".",
                       f"Yeh {org} ki test report hai" + (f", {name} ki" if name else "") + ".",
                       f"यह {org} की जाँच रिपोर्ट है" + (f", {name} की" if name else "") + "।"))
        if doc.tests:
            off = [t for t in doc.tests if t.flag in ("high", "low")]
            parts.append(L(lang, f"It has {len(doc.tests)} tests.", f"Isme {len(doc.tests)} test hain.", f"इसमें {len(doc.tests)} जाँचें हैं।"))
            if off:
                parts.append(L(lang, "Outside the normal range: ", "Normal range se alag: ", "सामान्य सीमा से अलग: ")
                             + join_list([f"{t.name} {flag_word(t.flag, lang)}" for t in off], lang) + end(lang))
            else:
                parts.append(L(lang, "All results are in the normal range.", "Sab results normal range mein hain.",
                               "सभी नतीजे सामान्य सीमा में हैं।"))
        parts.append(DOCTOR[lang])
    elif k == "prescription":
        doctor = get(["doctor"]) or next((l.text.split("  ")[0] for l in doc.lines if l.text.lower().startswith("dr")), "")
        parts.append(L(lang, "This is a prescription" + (f" from {doctor}" if doctor else "") + (f" for {name}" if name else "") + ".",
                       "Yeh dawai ka parcha hai" + (f", {doctor} ka" if doctor else "") + (f", {name} ke liye" if name else "") + ".",
                       "यह दवा का पर्चा है" + (f", {doctor} का" if doctor else "") + (f", {name} के लिए" if name else "") + "।"))
        if doc.meds:
            parts.append(L(lang, f"It has {len(doc.meds)} medicines: ", f"Isme {len(doc.meds)} dawaiyan hain: ",
                           f"इसमें {len(doc.meds)} दवाइयाँ हैं: ") + join_list([m.name for m in doc.meds], lang) + end(lang))
        visit = get(["next visit", "follow up", "review on"])
        if visit:
            parts.append(L(lang, f"Next visit: {visit}.", f"Agli visit {visit} ko hai.", f"अगली विज़िट {visit} को है।"))
        parts.append(DOCTOR[lang])
    elif k == "medicine":
        exp = get(INTENT_BY_NAME["expiry"].labels)
        parts.append(L(lang, f"This is a medicine label: {org}.", f"Yeh dawai ka label hai: {org}.", f"यह दवा का लेबल है: {org}।"))
        if exp:
            parts.append(L(lang, f"Expiry date: {exp}.", f"Expiry date {exp} hai.", f"एक्सपायरी की तारीख {exp} है।"))
        parts.append(DOCTOR[lang])
    elif k == "form":
        to_fill = form_fields(doc)
        docs = section_items(doc, ["document", "attach", "enclose"])
        last = get(["last date", "due date"])
        parts.append(L(lang, f"This is a form: {org}.", f"Yeh ek form hai: {org}.", f"यह एक फ़ॉर्म है: {org}।"))
        if to_fill:
            parts.append(L(lang, f"You need to fill {len(to_fill)} details.", f"Isme {len(to_fill)} details bharni hain.",
                           f"इसमें {len(to_fill)} जानकारियाँ भरनी हैं।"))
        if docs:
            parts.append(L(lang, f"{len(docs)} documents must be attached.", f"{len(docs)} documents lagane hain.",
                           f"{len(docs)} दस्तावेज़ लगाने हैं।"))
        if last:
            parts.append(L(lang, f"Last date: {last}.", f"Aakhri tareekh {last} hai.", f"आखिरी तारीख {last} है।"))
    else:
        first = [ln.text for ln in doc.lines[:3]]
        parts.append(L(lang, "The document begins: ", "Document ki shuruaat: ", "दस्तावेज़ की शुरुआत: ") + ". ".join(first) + end(lang))

    display = " ".join(parts)
    return {"type": k, "display": display, "speech": speak_text(display, lang)}


def flag_word(flag, lang):
    return {"high": L(lang, "high", "zyada", "ज़्यादा"), "low": L(lang, "low", "kam", "कम"),
            "normal": L(lang, "normal", "normal", "सामान्य")}.get(flag, "")


def form_fields(doc: Doc):
    out = []
    for f in doc.fields:
        v = f.value.strip()
        numbered = re.match(r"^\s*\d+[.)]", f.line.text)
        if (BLANK.match(v) and ("_" in v or numbered)) or (numbered and len(v) <= 2):
            out.append(f.label)
    if not out:
        out = [re.sub(r"^\s*\d+[.)]\s*", "", re.sub(r"_+", "", ln.text)).strip(" :") for ln in doc.lines if "___" in ln.text]
    return [o for o in out if o]


def section_items(doc: Doc, header_words):
    items, inside = [], False
    for ln in doc.lines:
        low = ln.text.lower()
        if any(w in low for w in header_words) and ln.text.rstrip().endswith(":"):
            inside = True
            continue
        if inside:
            if re.match(r"^[-•*]\s*|^\d+[.)]\s+", ln.text):
                items.append(re.sub(r"^[-•*]\s*|^\d+[.)]\s+", "", ln.text))
            elif items:
                break
    return items


# ===========================================================================
# Answering
# ===========================================================================

STOP = {"kya", "hai", "hain", "mera", "meri", "mere", "the", "what", "is", "in", "of", "me", "mein", "ka", "ki", "ke",
        "batao", "bolo", "document", "kitna", "kitni", "please", "tell", "my", "this", "yeh", "ye", "isme", "kahan",
        "where", "likha", "written", "tha", "thi", "hua", "how", "much", "was", "did", "क्या", "है", "मेरा", "मेरी", "में",
        "का", "की", "के", "कितना", "था"}


FOLLOW_PRONOUNS = ["uski", "uska", "uske", "iski", "iska", "iske", "unki", "unka", "its", "it", "that", "this one",
                   "उसकी", "उसका", "उसके", "इसकी", "इसका", "इसके", "उनकी"]
FOLLOW_STARTERS = ("aur ", "and ", "or ", "और ", "what about", "phir ", "toh ")


def answer(text: str, question: str, history: list | None = None) -> dict:
    """Answer a question; uses the previous question to resolve follow-ups like "aur uski date?"."""
    doc_cache = parse(text)
    r = _answer(text, question, doc_cache)
    prev = (history or [])[-1:]
    if not prev or not prev[0].get("q"):
        return r
    prev_q = str(prev[0]["q"])
    q = (question or "").lower().strip(" ?।.")
    pronoun = any(_has(q, w) for w in FOLLOW_PRONOUNS)
    words = len(q.split())
    short_follow = words <= 4 and q.startswith(FOLLOW_STARTERS)
    # A 1-2 word question the parser doesn't recognise ("amlodipine?") is probably a follow-up subject. A longer one
    # ("mausam kaisa hai", "Bharat ki rajdhani kya hai?") is a new question and is never glued to the previous one,
    # which used to answer it with the previous question's fact.
    bare_subject = words <= 2 and r["intent"] in (None, "search")
    vague = words <= 4 and (r["intent"] in ("date", "period", "last_date") or bare_subject)
    if (not r["found"] or r["intent"] in (None, "search")) and (short_follow or pronoun or bare_subject):
        # "aur amlodipine?" -> ask the same kind of question about the new subject
        prev_intent = find_intent(prev_q.lower(), doc_cache.kind)
        if prev_intent and prev_intent.name != "summary":
            again = _answer(text, f"{question} {prev_intent.words[0]}", doc_cache)
            if again["found"]:
                return again
    if pronoun or vague:
        # "aur uski date?" / "kab bheja?" -> carry the subject of the previous question
        merged = _answer(text, f"{prev_q} {question}", doc_cache)
        if merged["found"] and merged["intent"] not in (None, "summary"):
            return merged
    return r


def _answer(text: str, question: str, doc=None) -> dict:
    lang = detect_lang(question)
    doc = doc or parse(text)
    q = (question or "").lower()
    where = any(_has(q, w) for w in WHERE_WORDS)
    medical = doc.kind in ("prescription", "medicine", "lab")

    # --- "What does X mean?" -> a plain explanation, plus X's value from the document if it has one ---
    if any(_has(q, w) for w in MEANING_WORDS):
        best, best_len = None, 0
        for key, (aliases, _intent, *_texts) in TERMS.items():
            for a in aliases:
                if _has(q, a) and len(a) > best_len:
                    best, best_len = key, len(a)
        if best:
            aliases, intent_name, en_t, hinglish_t, hi_t = TERMS[best]
            explanation = L(lang, en_t, hinglish_t, hi_t)
            extra_d = extra_s = ""
            if intent_name and intent_name in INTENT_BY_NAME and INTENT_BY_NAME[intent_name].labels:
                it = INTENT_BY_NAME[intent_name]
                f = find_value(doc, it.labels, it.kind if it.kind != "special" else "text")
                if f:
                    shown = rs(f.value) if it.kind == "amount" else f.value
                    label = it.names[{"en": 0, "hinglish": 1, "hi": 2}[lang]]
                    extra_d = " " + L(lang, f"In this document, {label}: {shown}.", f"Is document mein {label}: {shown}.",
                                      f"इस दस्तावेज़ में {label}: {shown}।")
                    extra_s = " " + L(lang, f"In this document, {label}: ", f"Is document mein {label}: ", f"इस दस्तावेज़ में {label}: ") \
                        + to_speech(f.value, it.kind, lang) + end(lang)
            return {"answer": explanation + extra_d, "speech": speak_text(explanation, lang) + extra_s,
                    "lang": lang, "intent": "explain", "found": True}

    def result(display, speech=None, line=None, name=None, doctor=False):
        speech = speech if speech is not None else speak_text(display, lang)
        if line is not None and where:
            loc = location_text(line, doc, lang)
            display, speech = f"{display} {loc}", f"{speech} {loc}"
        if doctor:
            display, speech = f"{display} {DOCTOR[lang]}", f"{speech} {DOCTOR[lang]}"
        return {"answer": display, "speech": speech, "lang": lang, "intent": name, "found": True}

    def not_found(name=None):
        return {"answer": NOT_FOUND[lang], "speech": NOT_FOUND[lang], "lang": lang, "intent": name, "found": False}

    # --- Lab report: a question naming a test ("sugar kitni hai?") -----------------
    if doc.tests:
        hits = []
        for t in doc.tests:
            tl = t.name.lower()
            if any(w in q for w in re.findall(r"[a-z0-9]{3,}", tl) if w not in STOP):
                hits.append(t)
                continue
            for key, syns in LAB_SYNONYMS.items():
                if key in tl.replace(" ", "") or key in tl:
                    if any(_has(q, s) for s in syns):
                        hits.append(t)
                        break
        if hits:
            out_d, out_s = [], []
            for t in hits:
                if not t.result:
                    msg = L(lang, f"I couldn't read the {t.name} value clearly. Please scan the report again.",
                            f"{t.name} ki value saaf nahi padh paaya. Kripya report dobara scan kijiye.",
                            f"{t.name} की वैल्यू साफ़ नहीं पढ़ पाया। कृपया रिपोर्ट दोबारा स्कैन कीजिए।")
                    out_d.append(msg.rstrip(".।"))
                    out_s.append(msg.rstrip(".।"))
                    continue
                rng = L(lang, f", normal range {t.range}", f", normal range {t.range}", f", सामान्य सीमा {t.range}") if t.range else ""
                fl = {"high": L(lang, " — higher than normal", " — normal se zyada", " — सामान्य से ज़्यादा"),
                      "low": L(lang, " — lower than normal", " — normal se kam", " — सामान्य से कम"),
                      "normal": L(lang, " — normal", " — normal hai", " — सामान्य है")}.get(t.flag, "")
                out_d.append(f"{t.name}: {t.result} {t.unit}{rng}{fl}".replace("  ", " "))
                out_s.append(f"{t.name}: {t.result} {t.unit}{rng}{fl}".replace(" - ", L(lang, " to ", " se ", " से ")).replace("< ", L(lang, "below ", "kam ", "से कम ")).replace("<", L(lang, "below ", "kam ", "से कम ")))
            return result("; ".join(out_d) + end(lang), "; ".join(out_s) + end(lang), line=hits[0].line, name="lab_test", doctor=True)

    intent = find_intent(q, doc.kind)
    if intent and intent.name in ("premium", "total_amount", "sum_assured") and any(
            _has(q, w) for w in ("kab", "when", "kab tak", "tak", "कब", "date", "tareekh", "tarikh", "तारीख")):
        intent = INTENT_BY_NAME["last_date"]

    # --- Bank: a question naming a specific transaction ("electricity bill kitna tha?") ---
    if doc.txns and (intent is None or intent.name in ("total_amount", "total_debit", "total_credit", "total_credit_jama", "date",
                                                       "transactions", "last_date", "period")):
        intent_words = {w for i in INTENTS for w in i.words if " " not in w}
        words = [w for w in re.findall(r"[a-z]+", q) if len(w) >= 3 and w not in STOP and w not in intent_words]
        best, score = None, 0
        for t in doc.txns:
            s = sum(1 for w in words if w in t.desc.lower())
            if s > score:
                best, score = t, s
        if best:
            kind_word = {"cr": L(lang, "received", "jama hua", "जमा हुआ"), "dr": L(lang, "paid", "kharch hua", "खर्च हुआ")}.get(best.kind, "")
            display = f"{best.date}: {best.desc}, {rs(best.amount)}" + (f" ({kind_word})" if kind_word else "") + end(lang)
            speech = f"{speak_dates(best.date, lang)}: {best.desc.lower()}, {speak_amount(best.amount, lang)}" + (f", {kind_word}" if kind_word else "") + end(lang)
            return result(display, speech, line=best.line, name="transaction")

    if intent is None:
        words = [w for w in re.findall(r"[a-z]+|[ऀ-ॿ]+", q) if w not in STOP and len(w) >= 3]
        best, score = None, 0
        for ln in doc.lines:
            s = sum(1 for w in words if w in ln.text.lower())
            if s > score:
                best, score = ln, s
        if best:
            return result(L(lang, f"The document says: {best.text}.", f"Document mein likha hai: {best.text}.",
                            f"दस्तावेज़ में लिखा है: {best.text}।"), line=best, name="search")
        return {"answer": UNSURE[lang], "speech": UNSURE[lang], "lang": lang, "intent": None, "found": False}

    n = intent.name

    if n == "summary":
        s = summarize(text, lang)
        return {"answer": s["display"], "speech": s["speech"], "lang": lang, "intent": n, "found": True}

    if n in ("total_debit", "total_credit", "total_credit_jama"):
        d, c, computed = bank_totals(doc)
        f = d if n == "total_debit" else c
        if not f:
            return not_found(n)
        label = L(lang, "total spent", "Kul kharch", "कुल खर्च") if n == "total_debit" else L(lang, "total received", "Kul jama", "कुल जमा")
        note = L(lang, " (added up from the transactions)", " (len-den jod kar)", " (लेन-देन जोड़कर)") if computed else ""
        return result(is_statement(label, rs(f.value) + note, lang),
                      is_statement(label, speak_amount(f.value, lang) + note, lang), line=f.line, name=n)

    if n in ("balance", "opening_balance"):
        f = bank_balance(doc, "opening" if n == "opening_balance" else "closing")
        if not f:
            return not_found(n)
        label = L(lang, "closing balance", "Aakhri balance", "बचा हुआ बैलेंस") if n == "balance" else L(lang, "opening balance", "Shuruaati balance", "शुरुआती बैलेंस")
        return result(is_statement(label, rs(f.value), lang), is_statement(label, speak_amount(f.value, lang), lang), line=f.line, name=n)

    if n == "abnormal":
        if not doc.tests:
            return not_found(n)
        off = [t for t in doc.tests if t.flag in ("high", "low")]
        if not off:
            return result(L(lang, "All results are in the normal range.", "Sab results normal range mein hain.",
                            "सभी नतीजे सामान्य सीमा में हैं।"), name=n, doctor=True)
        items = [(f"{t.name} {t.result} {t.unit} ({flag_word(t.flag, lang)})" if t.result else f"{t.name} ({flag_word(t.flag, lang)})").replace("  ", " ") for t in off]
        return result(L(lang, "Outside the normal range: ", "Normal range se alag: ", "सामान्य सीमा से अलग: ") + join_list(items, lang) + end(lang),
                      name=n, doctor=True)

    if n in ("dosage", "medicines"):
        if doc.meds:
            if n == "medicines":
                names = [m.name for m in doc.meds]
                return result(L(lang, f"There are {len(names)} medicines: ", f"{len(names)} dawaiyan hain: ", f"{len(names)} दवाइयाँ हैं: ")
                              + join_list(names, lang) + end(lang), name=n, doctor=True)
            # Dosage: a specific medicine if the question names one
            named = [m for m in doc.meds if any(w in q for w in re.findall(r"[a-z]{4,}", m.name.lower()))]
            chosen = named or doc.meds
            return result(L(lang, "How to take: ", "Kaise leni hai: ", "कैसे लेनी है: ")
                          + "; ".join(describe_med(m, lang) for m in chosen) + end(lang), line=chosen[0].line, name=n, doctor=True)
        if doc.kind == "medicine":
            if n == "medicines":
                return result(L(lang, f"This medicine is {title_of(doc)}.", f"Yeh dawai hai: {title_of(doc)}.", f"यह दवा है: {title_of(doc)}।"),
                              line=doc.lines[0], name=n, doctor=True)
            f = find_value(doc, ["dosage", "dose", "directions"])
            if f:
                return result(is_statement(L(lang, "dosage", "Dosage", "खुराक"), f.value, lang), line=f.line, name=n, doctor=True)
        return not_found(n)

    if n == "fields":
        items = form_fields(doc)
        if not items:
            return not_found(n)
        return result(L(lang, f"You need to fill {len(items)} details: ", f"Aapko {len(items)} details bharni hain: ",
                        f"आपको {len(items)} जानकारियाँ भरनी हैं: ") + join_list(items, lang) + end(lang), name=n)

    if n == "documents_required":
        items = section_items(doc, ["document", "attach", "enclose"])
        if not items:
            return not_found(n)
        return result(L(lang, "Attach these documents: ", "Yeh documents lagane hain: ", "ये दस्तावेज़ लगाने हैं: ")
                      + join_list(items, lang) + end(lang), name=n)

    if n == "submit_where":
        hits = [ln for ln in doc.lines if re.search(r"submit|deposit the form|send the form|जमा करें", ln.text, re.I)]
        if not hits:
            return not_found(n)
        return result(L(lang, f"The document says: {hits[0].text}", f"Document mein likha hai: {hits[0].text}",
                        f"दस्तावेज़ में लिखा है: {hits[0].text}"), line=hits[0], name=n)

    if n == "transactions":
        if not doc.txns:
            return not_found(n)
        head = L(lang, f"There are {len(doc.txns)} transactions. ", f"{len(doc.txns)} len-den hain. ", f"{len(doc.txns)} लेन-देन हैं। ")
        disp = "; ".join(f"{t.date}: {t.desc}, {rs(t.amount)} {t.kind.upper()}" for t in doc.txns)
        sp = "; ".join(f"{speak_dates(t.date, lang)}: {t.desc.lower()}, {speak_amount(t.amount, lang)}" for t in doc.txns)
        return result(head + disp + end(lang), head + sp + end(lang), name=n)

    if n == "date":
        prefs = {"medicine": ["exp. date", "expiry date", "exp date"], "prescription": ["next visit", "date"],
                 "bank": ["statement period", "period"], "form": ["last date", "due date"],
                 "bill": ["due date", "bill date"], "insurance": ["due date"], "lab": ["report date", "sample date"]}
        f = find_value(doc, prefs.get(doc.kind, []) + ["date", "last date", "due date"])
        if not f:
            return not_found(n)
        return result(is_statement(f.label if lang != "en" else f.label.lower(), f.value, lang), line=f.line, name=n,
                      doctor=doc.kind == "medicine")

    if n == "total_amount" and doc.kind == "bank" and not find_value(doc, ["total amount", "amount payable"], "amount"):
        d, c, computed = bank_totals(doc)
        bal = bank_balance(doc)
        bits_d, bits_s = [], []
        for f, lbl in ((c, L(lang, "Total received", "Kul jama", "कुल जमा")), (d, L(lang, "Total spent", "Kul kharch", "कुल खर्च")),
                       (bal, L(lang, "Closing balance", "Aakhri balance", "आखिरी बैलेंस"))):
            if f:
                bits_d.append(f"{lbl}: {rs(f.value)}")
                bits_s.append(f"{lbl}: {speak_amount(f.value, lang)}")
        if not bits_d:
            return not_found(n)
        return result("; ".join(bits_d) + end(lang), "; ".join(bits_s) + end(lang), name=n)

    if not intent.labels:
        return not_found(n)
    f = find_value(doc, intent.labels, intent.kind if intent.kind != "special" else "text")
    if not f:
        return not_found(n)
    value = f.value
    if n == "ifsc":  # IFSC: 4 letters + '0' + 6 characters; OCR often reads that 0 as the letter O.
        value = re.sub(r"\b([A-Za-z]{4})[Oo]([A-Za-z0-9]{6})\b", r"\g<1>0\g<2>", value).upper()
    if n == "doctor" and not re.match(r"(?i)dr", value):
        value = "Dr. " + value
    shown = rs(value) if intent.kind == "amount" else value
    label = intent.names[{"en": 0, "hinglish": 1, "hi": 2}[lang]]
    return result(is_statement(label, shown, lang), is_statement(label, to_speech(value, intent.kind, lang), lang),
                  line=f.line, name=n, doctor=medical and n in ("expiry", "diagnosis", "advice"))


# ===========================================================================
# Facts for the AI model
# ===========================================================================

def facts(text: str, limit: int = 4000) -> str:
    """Compact, structured facts the parser found, given to the AI model with the raw text."""
    doc = parse(text)
    out = [f"Document type: {doc.kind}"]
    seen = set()
    for f in doc.fields:
        v = f.value.strip()
        if v and not BLANK.match(v) and (f.label, v) not in seen:
            seen.add((f.label, v))
            out.append(f"{f.label}: {v}")
    if doc.kind == "bank":
        d, c, computed = bank_totals(doc)
        bal = bank_balance(doc)
        if d:
            out.append(f"Total debits{' (computed)' if computed else ''}: {d.value}")
        if c:
            out.append(f"Total credits{' (computed)' if computed else ''}: {c.value}")
        if bal:
            out.append(f"Closing balance: {bal.value}")
        if doc.txns:
            out.append(f"Number of transactions: {len(doc.txns)}")
        check = balance_check(doc)
        if check:
            out.append(check)
        for t in doc.txns:
            out.append(f"Transaction: {t.date} | {t.desc} | {t.amount} | {'credit' if t.kind == 'cr' else 'debit'}")
    if doc.tests:
        flagged = [f"{t.name} {t.flag}" for t in doc.tests if t.flag in ("low", "high")]
        out.append(f"Number of tests: {len(doc.tests)}; within the normal range: {len(doc.tests) - len(flagged)}; "
                   f"outside the normal range: {len(flagged)}"
                   + (f" ({', '.join(flagged)})" if flagged else ""))
    for t in doc.tests:
        out.append(f"Test: {t.name} = {t.result or 'UNREADABLE'} {t.unit} | range {t.range or '-'} | {t.flag or '-'}")
    if doc.meds:
        out.append(f"Number of medicines: {len(doc.meds)}")
    for m in doc.meds:
        out.append(f"Medicine: {describe_med(m, 'en')}")
    if doc.kind == "form":
        fields_ = form_fields(doc)
        if fields_:
            out.append("Fields to fill: " + "; ".join(fields_))
        docs = section_items(doc, ["document", "attach", "enclose"])
        if docs:
            out.append("Documents to attach: " + "; ".join(docs))
    return "\n".join(out)[:limit]
