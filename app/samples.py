"""Built-in sample documents with FAKE data, laid out like real Indian documents.

They let anyone try the app without uploading personal documents. Layouts follow
what real documents look like (tables, several fields on one line, 1-0-1 dosage
notation, reference ranges), so they also exercise the same parsing used for real
uploads. All names, numbers and organisations are invented; none is a real
company, bank, insurer, hospital or government office.
"""

SAMPLES = {
    "bank": {
        "title": "Bank statement",
        "title_hi": "बैंक स्टेटमेंट",
        "text": """BHARAT JAN BANK (SAMPLE)
Statement of Account
Account Name   : MRS SUNITA DEVI
Address        : 14, Shanti Nagar, Indore, Madhya Pradesh 452001
Account Number : 32450067891234          Account Type : Savings
Branch         : Indore Main Branch      IFSC Code : BJBK0001234
Nominee        : RAMESH KUMAR
Period         : 01-10-2026 to 31-10-2026

Txn Date    Description                      Ref No.     Debit      Credit     Balance
01-10-2026  OPENING BALANCE                                                    18,250.00
03-10-2026  NEFT CR PENSION DEPT             N2761234               12,000.00  30,250.00
05-10-2026  BILLPAY ELECTRICITY BILL         BP998120    1,450.00              28,800.00
10-10-2026  ATM WDL VIJAY NAGAR INDORE       A7765120    5,000.00              23,800.00
15-10-2026  UPI KIRANA STORE GROCERY         UPI551201   2,300.00              21,500.00
18-10-2026  IMPS CR RAMESH KUMAR             IMP881245              3,000.00   24,500.00
22-10-2026  UPI MOBILE RECHARGE              UPI778190     299.00              24,201.00
27-10-2026  UPI SHREE MEDICAL STORE          UPI991077   1,451.00              22,750.00
31-10-2026  CLOSING BALANCE                                                    22,750.00

Total Debits : 10,500.00    Total Credits : 15,000.00
Customer Care : 1800 000 1234
This is a computer generated statement and does not need a signature.
""",
    },
    "electricity": {
        "title": "Electricity bill",
        "title_hi": "बिजली का बिल",
        "text": """MADHYA KSHETRA VIDYUT VITRAN (SAMPLE)
Electricity Bill - November 2026
Consumer Name : SUNITA DEVI
Consumer No : 1123456789          Meter No : MK7781234
Address : 14, Shanti Nagar, Indore 452001
Bill Date : 05-11-2026            Due Date : 20-11-2026
Billing Period : 01-10-2026 to 31-10-2026
Previous Reading : 4,512    Current Reading : 4,698    Units Consumed : 186
Energy Charges              1,120.00
Fixed Charges                 150.00
Electricity Duty               98.00
Arrears                         0.00
Net Amount Payable          Rs 1,368.00
Amount After Due Date       Rs 1,418.00
Pay online or at any bill collection centre. Helpline : 1800 000 2345
""",
    },
    "insurance": {
        "title": "Insurance premium notice",
        "title_hi": "बीमा प्रीमियम नोटिस",
        "text": """SURAKSHA LIFE INSURANCE (SAMPLE)
Premium Due Notice
Policy Holder : SUNITA DEVI
Policy Number : 509812347
Plan : Jeevan Suraksha Endowment Plan
Sum Assured : Rs 2,00,000
Premium Amount : Rs 6,240.00
Premium Mode : Yearly
Due Date : 15-12-2026
Grace Period : 30 days (till 14-01-2027)
Nominee : RAMESH KUMAR (Son)
Please pay before the end of the grace period to keep your policy active.
Customer Care : 1800 000 3456
""",
    },
    "prescription": {
        "title": "Doctor's prescription",
        "title_hi": "डॉक्टर का पर्चा",
        "text": """SEHAT CLINIC (SAMPLE)
Dr. Anil Verma, MBBS, MD (Medicine)     Reg. No : MP-12345
Patient : Sunita Devi     Age : 58 Y     Date : 02-11-2026
Diagnosis : Type 2 Diabetes, High Blood Pressure
Rx
1. Tab. Metformin 500 mg        1-0-1    after food          x 30 days
2. Tab. Amlodipine 5 mg         1-0-0    morning             x 30 days
3. Tab. Pantoprazole 40 mg      1-0-0    before breakfast    x 15 days
Advice : Walk for 30 minutes daily. Reduce salt and sugar.
Next Visit : 02-12-2026
Clinic Phone : 0731 000 5678
""",
    },
    "medicine": {
        "title": "Medicine strip label",
        "title_hi": "दवा की पट्टी",
        "text": """METFORMIN HYDROCHLORIDE TABLETS IP 500 mg
SWASTHMET-500 (SAMPLE)
Each uncoated tablet contains : Metformin Hydrochloride IP 500 mg
Dosage : As directed by the physician.
Batch No. : MF2026A17
Mfg. Date : 06/2026
Exp. Date : 05/2028
M.R.P. : Rs 42.50 for strip of 10 tablets (incl. of all taxes)
Store below 25 degrees Celsius. Protect from light and moisture.
Keep out of reach of children.
""",
    },
    "lab": {
        "title": "Blood test report",
        "title_hi": "खून की जाँच रिपोर्ट",
        "text": """CARE DIAGNOSTICS (SAMPLE)
Laboratory Test Report
Patient Name : Sunita Devi     Age/Sex : 58 Y / F
Ref. By : Dr. Anil Verma
Sample Date : 25-11-2026       Report Date : 26-11-2026

Test Name              Result    Unit      Reference Range
Haemoglobin            11.2      g/dL      12.0 - 15.0      Low
Fasting Blood Sugar    132       mg/dL     70 - 100         High
HbA1c                  6.9       %         4.0 - 5.6        High
Total Cholesterol      182       mg/dL     < 200            Normal
TSH                    2.4       uIU/mL    0.4 - 4.0        Normal

Please consult your doctor to understand these results.
""",
    },
    "form": {
        "title": "Pension application form",
        "title_hi": "पेंशन आवेदन फ़ॉर्म",
        "text": """APPLICATION FORM FOR OLD AGE PENSION (SAMPLE)
Fill in the following details:
1. Full Name : ____________
2. Date of Birth : ____________
3. Aadhaar Number : ____________
4. Full Address : ____________
5. Bank Account Number and IFSC : ____________
6. Mobile Number : ____________
7. Annual Family Income : ____________

Documents to attach:
- Age proof
- Income certificate
- Passport size photo
- Copy of bank passbook

Last Date : 31-12-2026
Submit the form at your Block Office.
""",
    },
}

for _id, _s in SAMPLES.items():
    _s["id"] = _id


def list_samples():
    return [{"id": s["id"], "title": s["title"], "title_hi": s["title_hi"]} for s in SAMPLES.values()]
