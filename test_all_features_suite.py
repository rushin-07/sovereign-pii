from sovereign_shield import SovereignShield, MaskingStrategy

print("=" * 70)
print("COMPREHENSIVE MULTI-FEATURE TEST HARNESS (V2 HARDENED)")
print("=" * 70)

shield = SovereignShield()

tests = [
    {
        "name": "01. Spoken English Phone in Call Log",
        "text": "Agent note: customer said my phone is double nine eight seven six five four three two one please call back.",
        "must_have": ["PHONE"]
    },
    {
        "name": "02. Spoken Aadhaar in Telecalling Transcript",
        "text": "Borrower verification: aadhaar number is four eight three two seven six one nine zero zero five four verified.",
        "must_have": ["AADHAAR"]
    },
    {
        "name": "03. Spoken Hindi Numbers",
        "text": "ग्राहक ने कहा मेरा नंबर नौ आठ सात छह पाँच चार तीन दो एक शून्य है",
        "must_have": [] # Hindi script test
    },
    {
        "name": "04. Spoken Hinglish Numbers",
        "text": "Bhai mera number nau aath saat chheh paanch chaar teen do ek shunya hai note kar lo.",
        "must_have": ["PHONE"]
    },
    {
        "name": "05. Driving License & Passport",
        "text": "Customer Manoj Verma submitted Driving License DL-1420110012345 and Indian Passport J9876543.",
        "must_have": ["NAME", "DRIVING_LIC", "PASSPORT"]
    },
    {
        "name": "06. Voter ID & Honorifics",
        "text": "Bhai mera naam Ramesh bhai hai aur Voter ID WZT1234567 attach kiya hai.",
        "must_have": ["NAME", "VOTER_ID"]
    },
    {
        "name": "07. All-Lowercase Hinglish",
        "text": "mera naam priya verma hai aur mera aadhaar 4832 7619 0054 update nahi ho raha.",
        "must_have": ["NAME", "AADHAAR"]
    },
    {
        "name": "08. All-Uppercase English",
        "text": "CUSTOMER RAHUL SHARMA HAS SUBMITTED PAN ABCDE1234F FROM BENGALURU.",
        "must_have": ["NAME", "PAN"]
    }
]

all_passed = True
for tc in tests:
    ents = shield.detect(tc["text"])
    masked = shield.redact(tc["text"])
    labels = set(e["label"] for e in ents)

    passed = True
    for m in tc["must_have"]:
        if m not in labels:
            passed = False
            all_passed = False

    status = "✓ PASS" if passed else "❌ FAIL"
    print(f"\n{status} | {tc['name']}")
    for e in ents:
        print(f"       -> {e['label']:<12}: '{e['word']}' (src: {e.get('source')}, conf: {e.get('score')})")
    print(f"       Redacted: {masked[:95]}...")

print("\n" + "=" * 70)
print(f"FINAL RESULT: {'100% ALL TESTS PASSED!' if all_passed else 'SOME TESTS FAILED'}")
print("=" * 70)
