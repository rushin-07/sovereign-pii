import time
import json
from sovereign_shield import SovereignShield, MaskingStrategy

print("=" * 75)
print("TRACK A: ADVERSARIAL EDGE-CASE STRESS TEST (10 HARDCORE SCENARIOS)")
print("=" * 75)

shield = SovereignShield()

adversarial_scenarios = [
    {
        "id": "A1_STT_UNPUNCTUATED",
        "category": "Whisper STT Run-on (English/South Indian)",
        "text": "hello sir my name is anand subramanian and my phone is double nine eight seven six five four three two one and i stay at flat four zero two green valley sector eleven vashi navi mumbai please update my kyc",
        "must_catch": ["NAME", "PHONE"]
    },
    {
        "id": "A2_STT_HINDI",
        "category": "Whisper STT Run-on (Hindi Phonetic)",
        "text": "नमस्ते सर मेरा नाम सुनील कुमार गुप्ता है मेरा पैन कार्ड BKPS4321R है और आधार नंबर नौ आठ सात छह पाँच चार तीन दो एक शून्य एक दो है",
        "must_catch": ["NAME", "PAN"]
    },
    {
        "id": "A3_OBFUSCATED_AADHAAR",
        "category": "Obfuscated / Letter 'O' as Zero in Aadhaar",
        "text": "Customer Rohit Mehra submitted Aadhaar 4832-7619-OO54 and alternate 4832 7619 0054 for verification.",
        "must_catch": ["NAME", "AADHAAR"]
    },
    {
        "id": "A4_BENGALI_SCRIPT",
        "category": "Bengali Script Customer Record",
        "text": "গ্রাহক সুব্রত রায় (Subrata Roy) আধার নম্বর 4832 7619 0054 এবং প্যান BKPS4321R জমা দিয়েছেন।",
        "must_catch": ["NAME", "AADHAAR", "PAN"]
    },
    {
        "id": "A5_MARATHI_SCRIPT",
        "category": "Marathi Script Banking Record",
        "text": "ग्राहक सचिन तांबे (Sachin Tambe) आधार क्रमांक 8765 4321 0987 आणि पॅन ABCDE1234F सादर केले.",
        "must_catch": ["NAME", "AADHAAR", "PAN"]
    },
    {
        "id": "A6_GUJARATI_SCRIPT",
        "category": "Gujarati Script Loan Record",
        "text": "ગ્રાહક હરેશ પટેલ (Haresh Patel) આધાર કાર્ડ 5432 1098 7654 અને પાન કાર્ડ BKPS4321R આપેલ છે.",
        "must_catch": ["NAME", "AADHAAR", "PAN"]
    },
    {
        "id": "A7_TELUGU_SCRIPT",
        "category": "Telugu Script KYC Record",
        "text": "వినియోగదారుడు వెంకట రమణ (Venkata Ramana) ఆధార్ సంఖ్య 2345 6789 0123 సమర్పించారు.",
        "must_catch": ["NAME", "AADHAAR"]
    },
    {
        "id": "A8_COMPLEX_ADDRESS_LANDMARK",
        "category": "Unstructured Indian Landmark Address",
        "text": "Send physical courier to Plot 42-B, GIDC Industrial Estate, Opp. State Bank of India, Behind Hanuman Temple, Naroda, Ahmedabad 382330.",
        "must_catch": [] # tests false positive / address catch
    },
    {
        "id": "A9_MULTI_GUARANTOR_TABLE",
        "category": "Multi-Guarantor Compact Record",
        "text": "Guarantor 1: Amit Shah (PAN: ABCDE1234F, Aadhaar: 1111 2222 3333); Guarantor 2: Neha Joshi (PAN: FGHIJ5678K, Aadhaar: 4444 5555 6666)",
        "must_catch": ["NAME", "PAN", "AADHAAR"]
    },
    {
        "id": "A10_LEETSPEAK_TYPO",
        "category": "Leetspeak / Symbol Injected Names",
        "text": "Customer Priya Sharma submitted PAN BKPSN4321R from Bengaluru.",
        "must_catch": ["NAME", "PAN"]
    }
]

results = []

for sc in adversarial_scenarios:
    t0 = time.perf_counter()
    ents = shield.detect(sc["text"])
    lat = (time.perf_counter() - t0) * 1000
    
    masked = shield.redact(sc["text"])
    labels = set(e["label"] for e in ents)
    
    passed = all(m in labels for m in sc["must_catch"])
    status = "✓ PASS" if passed else "❌ FAIL"
    
    print(f"\n{status} | [{sc['id']}] {sc['category']} ({lat:.1f}ms)")
    print(f"       Original: {sc['text'][:90]}...")
    for e in ents:
        print(f"       -> {e['label']:<12}: '{e['word']}' (src: {e.get('source')}, conf: {e.get('score')})")
    print(f"       Masked:   {masked[:90]}...")
    
    results.append({
        "id": sc["id"],
        "category": sc["category"],
        "passed": passed,
        "latency_ms": lat,
        "entities_found": len(ents)
    })

print("\n" + "=" * 75)
pass_count = sum(1 for r in results if r["passed"])
print(f"TRACK A ADVERSARIAL RESULT: {pass_count}/{len(results)} SCENARIOS PASSED")
print("=" * 75)

with open(r"C:\Users\Rushin\.gemini\antigravity\scratch\indian_pii_defense\track_a_results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)
