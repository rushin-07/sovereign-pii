from sovereign_shield import SovereignShield

shield = SovereignShield()

test_cases = [
    {
        "name": "01. Standard English Banking",
        "text": "Customer Priya Sharma with Aadhaar 4832 7619 0054 and PAN ABCDE1234F submitted KYC.",
        "must_have": ["NAME", "AADHAAR", "PAN"]
    },
    {
        "name": "02. Hinglish Phone vs Aadhaar Collision",
        "text": "Bhai mera naam Sonu Verma hai, mera phone 9876543210 hai aur Aadhaar 9912 3456 7890 hai.",
        "must_have": ["NAME", "PHONE", "AADHAAR"]
    },
    {
        "name": "03. Devanagari Hindi",
        "text": "नमस्ते, मेरा नाम अमित कुमार है। मेरा पैन कार्ड BKPS4321R और पता सेक्टर 62 नोएडा है।",
        "must_have": ["NAME", "PAN", "ADDRESS"]
    },
    {
        "name": "04. Tamil Script",
        "text": "வாடிக்கையாளர் சுரேஷ் குமார் (Suresh Kumar) ஆதார் எண் 8765 4321 0987 சமர்ப்பித்துள்ளார்.",
        "must_have": ["NAME", "AADHAAR"]
    },
    {
        "name": "05. All Uppercase (Casing Resilience)",
        "text": "BORROWER MANOJ PATEL SUBMITTED AADHAAR 5432 1098 7654 FROM AHMEDABAD.",
        "must_have": ["NAME", "AADHAAR"]
    },
    {
        "name": "06. All Lowercase (Casing Resilience)",
        "text": "mera naam rahul verma hai aur mera aadhaar 1234 5678 9012 hai.",
        "must_have": ["NAME", "AADHAAR"]
    },
    {
        "name": "07. Negative Control (Zero PII - RBI News)",
        "text": "The Reserve Bank of India kept the repo rate unchanged at 6.5 percent following the Monetary Policy Committee meeting.",
        "must_have": [] # should be empty
    },
    {
        "name": "08. Ambiguous Corporate Names",
        "text": "Tata Consultancy Services and Infosys announced a joint venture in Bengaluru.",
        "must_have": [] # should NOT tag Tata or Infosys as NAME
    },
    {
        "name": "09. Special Characters & Emojis",
        "text": "Customer Priya Sharma🌸 submitted Aadhaar 4832 7619 0054📱 from Koramangala📍.",
        "must_have": ["NAME", "AADHAAR"]
    },
    {
        "name": "10. Conjunction Trimming ('and' artifact)",
        "text": "Guarantors Amit Shah and Priya Patel with PANs ABCDE1234F and FGHIJ5678K from Mumbai.",
        "must_have": ["NAME", "PAN"]
    },
    {
        "name": "11. UPI ID & IFSC Code",
        "text": "Please transfer the loan amount to rohan.sharma@okhdfcbank with IFSC HDFC0001234.",
        "must_have": ["UPI_ID", "IFSC"]
    },
    {
        "name": "12. Single Word Short Input",
        "text": "Aadhaar",
        "must_have": []
    },
    {
        "name": "13. Arbitrarily Long Input (>512 Tokens Chunking)",
        "text": "The quick brown fox jumps over the lazy dog. " * 80 + "Customer Vikram Malhotra Aadhaar 9999 8888 7777 submitted document.",
        "must_have": ["NAME", "AADHAAR"]
    }
]

print("=" * 70)
print("TESTING PRODUCTION HYBRID SHIELD (SOVEREIGNSHIELD)")
print("=" * 70)

all_passed = True
for tc in test_cases:
    entities = shield.detect(tc["text"])
    masked = shield.redact(tc["text"])
    labels = set(e["label"] for e in entities)
    
    passed = True
    for m in tc["must_have"]:
        if m not in labels:
            passed = False
            all_passed = False
            
    # For negative controls, check no names or numbers hallucinated
    if not tc["must_have"] and any(l in ["NAME", "AADHAAR", "PAN"] for l in labels):
        passed = False
        all_passed = False

    status_str = "✓ PASS" if passed else "❌ FAIL"
    print(f"\n{status_str} | {tc['name']}")
    for e in entities:
        print(f"       -> {e['label']:<12}: '{e['word']}' (src: {e.get('source', 'unknown')}, conf: {e.get('score')})")
    print(f"       Redacted: {masked[:90]}...")

print("\n" + "=" * 70)
print(f"OVERALL RESULT: {'100% ALL 13 TEST CASES PASSED!' if all_passed else 'SOME TESTS FAILED - NEED INVESTIGATION'}")
print("=" * 70)
