"""
Synthetic Indian PII Data Generator for Milestone 2 & Milestone 3.
Generates multi-entity PII across 3 v1 languages:
- English
- Hindi (Devanagari + Hinglish)
- Tamil (தமிழ்)

Entities:
- AADHAAR, PAN, PHONE, UPI_ID, IFSC, BANK_ACC, VOTER_ID, PASSPORT, DRIVING_LIC, NAME, ADDRESS, DOB

Outputs JSONL format with exact character spans:
{"text": str, "spans": [{"start": int, "end": int, "label": str}, ...], "language": str, "text_type": str}
"""

import json
import random
import os
import string
from pathlib import Path

# Random seed for reproducibility
random.seed(42)

# --- Entity Value Generators ---

def gen_aadhaar():
    # 12 digits, often formatted as 4-4-4
    digits = "".join([str(random.randint(0, 9)) for _ in range(12)])
    fmt = random.choice(["space", "hyphen", "raw"])
    if fmt == "space":
        return f"{digits[:4]} {digits[4:8]} {digits[8:]}"
    elif fmt == "hyphen":
        return f"{digits[:4]}-{digits[4:8]}-{digits[8:]}"
    return digits

def gen_pan():
    # 5 uppercase letters, 4 digits, 1 uppercase letter
    letters1 = "".join(random.choices(string.ascii_uppercase, k=3))
    # 4th letter is entity status (P=individual, C=company, H=HUF, F=firm)
    status = random.choice(["P", "C", "F", "H"])
    surname_initial = random.choice(string.ascii_uppercase)
    digits = "".join(random.choices(string.digits, k=4))
    check = random.choice(string.ascii_uppercase)
    return f"{letters1}{status}{surname_initial}{digits}{check}"

def gen_phone():
    # 10 digits starting with 6, 7, 8, or 9
    first = random.choice(["6", "7", "8", "9"])
    rest = "".join(random.choices(string.digits, k=9))
    num = first + rest
    fmt = random.choice(["plain", "+91", "space", "hyphen"])
    if fmt == "+91":
        return f"+91 {num}"
    elif fmt == "space":
        return f"{num[:5]} {num[5:]}"
    elif fmt == "hyphen":
        return f"{num[:5]}-{num[5:]}"
    return num

def gen_upi():
    handles = ["okhdfcbank", "okaxis", "oksbi", "paytm", "ybl", "ibl", "apl", "axl"]
    user = random.choice(["rahul", "priya", "amit", "sneha", "vikram", "ananya", "rohit", "karthik", "suresh"])
    num = random.randint(10, 999)
    handle = random.choice(handles)
    return f"{user}{num}@{handle}"

def gen_ifsc():
    banks = ["SBIN", "HDFC", "ICIC", "PUNB", "BARB", "KKBK", "UTIB", "UBIN"]
    bank = random.choice(banks)
    branch = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"{bank}0{branch}"

def gen_bank_acc():
    length = random.choice([11, 12, 14, 16])
    return "".join(random.choices(string.digits, k=length))

def gen_voter_id():
    letters = "".join(random.choices(string.ascii_uppercase, k=3))
    digits = "".join(random.choices(string.digits, k=7))
    return f"{letters}{digits}"

def gen_passport():
    letter = random.choice(string.ascii_uppercase)
    digits = "".join(random.choices(string.digits, k=7))
    return f"{letter}{digits}"

def gen_driving_lic():
    states = ["MH", "DL", "KA", "TN", "TS", "GJ", "UP", "WB"]
    state = random.choice(states)
    rto = f"{random.randint(1, 99):02d}"
    year = random.randint(2005, 2024)
    digits = f"{random.randint(1, 9999999):07d}"
    return f"{state}{rto} {year}{digits}"

def gen_dob():
    day = random.randint(1, 28)
    month = random.randint(1, 12)
    year = random.randint(1965, 2005)
    fmt = random.choice(["slash", "hyphen", "text"])
    if fmt == "slash":
        return f"{day:02d}/{month:02d}/{year}"
    elif fmt == "hyphen":
        return f"{day:02d}-{month:02d}-{year}"
    else:
        months_en = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        return f"{day} {months_en[month-1]} {year}"

# --- Language-Specific Name and Address Pools ---

NAMES_EN = [
    "Rahul Sharma", "Priya Patel", "Amit Kumar", "Sneha Iyer", "Vikram Singh",
    "Ananya Deshmukh", "Rohit Verma", "Karthik Subramanian", "Suresh Menon",
    "Deepa Nair", "Arjun Reddy", "Kavita Rao", "Manish Joshi", "Pooja Gupta",
    "Aditya Kulkarni", "Meera Pillai", "Gaurav Malhotra", "Neha Agarwal",
    "Siddharth Sen", "Sunita Mukherjee", "Manoj Tiwari", "Swati Bhattacharya"
]

ADDRESSES_EN = [
    "Flat 402, Shanti Niketan, Andheri East, Mumbai 400069",
    "12/A Green Glen Layout, Bellandur, Bengaluru 560103",
    "Plot 88, Sector 15, Vashi, Navi Mumbai 400703",
    "45 MG Road, Near Metro Station, Gurugram 122002",
    "Flat 3B, Lakeview Apartments, Banjara Hills, Hyderabad 500034",
    "House No. 14, Anna Nagar West, Chennai 600040",
    "56/2 Park Street, Kolkata 700016",
    "78 Alkapuri, RC Dutt Road, Vadodara 390007"
]

NAMES_HI = [
    "राहुल शर्मा", "प्रिया पटेल", "अमित कुमार", "स्नेहा वर्मा", "विक्रम सिंह",
    "अनन्या देशमुख", "रोहित गुप्ता", "मनोज तिवारी", "कविता यादव", "अजय श्रीवास्तव",
    "पूजा मिश्रा", "गौरव चतुर्वेदी", "सुनीता चौहान", "संदीप पांडे", "नेहा दुबे"
]

ADDRESSES_HI = [
    "फ्लैट ४०२, शांति निकेतन, अंधेरी पूर्व, मुंबई ४०००६९",
    "मकान नंबर १४, सिविल लाइन्स, जयपुर ३०२००६",
    "प्लॉट ८८, सेक्टर १२, द्वारका, नई दिल्ली ११००७५",
    "२३ मालवीय नगर, हजरतगंज, लखनऊ २२६००१",
    "५६/२ तिलक मार्ग, इंदौर ४५२००१"
]

NAMES_TA = [
    "கார்த்திக் சுப்ரமணியன்", "சுரேஷ் மேனன்", "தீபா நாயர்", "மீரா பிள்ளை",
    "அர்ஜுன் ரெட்டி", "கவிதா ராவ்", "பிரபு நடராஜன்", "லக்ஷ்மி நாராயணன்",
    "விஜய் சங்கர்", "அனுஷா ராமநாதன்", "செந்தில் குமார்", "ரேவதி ஸ்ரீனிவாசன்"
]

ADDRESSES_TA = [
    "வீட்டு எண் 14, அண்ணா நகர் மேற்கு, சென்னை 600040",
    "45 காந்தி சாலை, ஆர்.எஸ். புரம், கோயம்புத்தூர் 641002",
    "12 நேதாஜி தெரு, தல்லாகுளம், மதுரை 625002",
    "78 பெரியார் நகர், ஈரோடு 638001"
]

NAMES_HINGLISH = [
    "Rahul Sharma", "Priya Verma", "Amit Kumar", "Neha Singh", "Vicky Malhotra",
    "Aman Gupta", "Pooja Mishra", "Rohan Mehta", "Simran Kaur"
]

ADDRESSES_HINGLISH = [
    "Sector 14 near metro station, Noida 201301",
    "Opposite City Mall, Linking Road, Bandra West, Mumbai 400050",
    "Near Sai Temple, Kothrud, Pune 411038"
]


# --- TEMPLATES FOR TRAINING ---
TRAIN_TEMPLATES_EN = [
    # Support Chat
    ("Hello, this is {NAME}. My loan account needs KYC update. My Aadhaar is {AADHAAR} and PAN is {PAN}. Phone: {PHONE}.", "support_chat"),
    ("Hi team, please change my UPI ID to {UPI_ID} linked to bank account {BANK_ACC} at {IFSC}.", "support_chat"),
    ("Customer {NAME} requested address update to {ADDRESS}. Registered mobile is {PHONE}.", "support_chat"),
    ("Verification failed for voter ID {VOTER_ID} and driving license {DRIVING_LIC}. Customer dob is {DOB}.", "support_chat"),
    
    # KYC Notes
    ("KYC Document Verified: Name: {NAME}, DOB: {DOB}, PAN: {PAN}, Aadhaar Number: {AADHAAR}. Address verified as {ADDRESS}.", "kyc_note"),
    ("Beneficiary Account Addition: Account {BANK_ACC}, IFSC: {IFSC}, UPI: {UPI_ID}, Holder: {NAME}.", "kyc_note"),
    ("Risk Profile Check: Passport {PASSPORT}, Driving Lic: {DRIVING_LIC}, Contact: {PHONE}.", "kyc_note"),
    
    # Email
    ("Dear Support, I am writing to submit my KYC documents. Name: {NAME}, DOB: {DOB}, PAN: {PAN}, Phone: {PHONE}. Current Address: {ADDRESS}. Regards.", "email"),
    ("Subject: Account Verification Required\nDear Officer, My registered Aadhaar is {AADHAAR} and bank account is {BANK_ACC} with IFSC {IFSC}. Please assist, {NAME}.", "email"),
    
    # Call Transcript
    ("Agent: Can you confirm your full name and date of birth?\nCaller: Yes, I am {NAME}, born on {DOB}.\nAgent: Thank you. And your registered phone number?\nCaller: It is {PHONE}.", "call_transcript"),
    ("Agent: Please provide your PAN and Aadhaar.\nCaller: My PAN is {PAN} and my Aadhaar card number is {AADHAAR}.\nAgent: Address?\nCaller: {ADDRESS}.", "call_transcript")
]

TRAIN_TEMPLATES_HI = [
    ("नमस्ते, मेरा नाम {NAME} है। मुझे केवाईसी अपडेट कराना है। मेरा आधार नंबर {AADHAAR} और पैन {PAN} है। मोबाइल: {PHONE}।", "support_chat"),
    ("कृपया मेरे बैंक खाते {BANK_ACC} जिसका IFSC {IFSC} है, उससे जुड़ा UPI ID {UPI_ID} अपडेट करें। नाम: {NAME}।", "support_chat"),
    ("केवाईसी सत्यापन नोट: ग्राहक का नाम {NAME}, जन्म तिथि {DOB}, पैन {PAN}, पता: {ADDRESS}। मोबाइल नंबर {PHONE}।", "kyc_note"),
    ("ग्राहक {NAME} का वोटर आईडी {VOTER_ID} और ड्राइविंग लाइसेंस {DRIVING_LIC} सत्यापित किया गया।", "kyc_note"),
    ("आदरणीय बैंक प्रबंधक, मैं अपने दस्तावेज़ भेज रहा हूँ। नाम: {NAME}, जन्म तिथि: {DOB}, आधार संख्या: {AADHAAR}, फ़ोन: {PHONE}। धन्यवाद।", "email"),
    ("एजेंट: क्या आप अपना नाम और जन्म तिथि बता सकते हैं?\nग्राहक: जी, मेरा नाम {NAME} है और जन्म तारीख {DOB} है।\nएजेंट: आपका आधार?\nग्राहक: {AADHAAR}।", "call_transcript")
]

TRAIN_TEMPLATES_TA = [
    ("வணக்கம், என் பெயர் {NAME}. எனது ஆதார் எண் {AADHAAR} மற்றும் பான் {PAN}. தொலைபேசி: {PHONE}.", "support_chat"),
    ("வங்கி கணக்கு எண் {BANK_ACC}, IFSC குறியீடு {IFSC}, UPI முகவரி {UPI_ID}. கணக்கு வைத்திருப்பவர் {NAME}.", "support_chat"),
    ("KYC சரிபார்ப்பு குறிப்பு: பெயர்: {NAME}, பிறந்த தேதி: {DOB}, பான் எண்: {PAN}, முகவரி: {ADDRESS}.", "kyc_note"),
    ("வாக்காளர் அடையாள அட்டை {VOTER_ID} மற்றும் ஓட்டுநர் உரிமம் {DRIVING_LIC}. தொடர்பு எண்: {PHONE}.", "kyc_note"),
    ("மதிப்பிற்குரிய மேலாளர், எனது KYC ஆவணங்களை இணைத்துள்ளேன். பெயர்: {NAME}, ஆதார் எண்: {AADHAAR}, தொலைபேசி: {PHONE}.", "email")
]

TRAIN_TEMPLATES_HINGLISH = [
    ("Bhai mera KYC pending hai. Name {NAME}, Aadhaar card {AADHAAR} aur PAN number {PAN} hai. Phone {PHONE}.", "support_chat"),
    ("Mera UPI ID {UPI_ID} bank account {BANK_ACC} se link nahi ho raha. IFSC {IFSC} hai.", "support_chat"),
    ("Agent: Sir apna DOB aur address bata do.\nCaller: Ha mera DOB {DOB} hai aur address {ADDRESS} hai.\nAgent: Phone number?\nCaller: {PHONE}.", "call_transcript")
]

# --- DISJOINT TEMPLATES FOR FROZEN BENCHMARK (MILESTONE 3) ---
# Crucial: These templates MUST NOT overlap with training templates!
BENCHMARK_TEMPLATES_EN = [
    ("URGENT: Transaction dispute reported by {NAME}. Transaction reversed to account {BANK_ACC} (IFSC: {IFSC}). Contact client at {PHONE}.", "support_chat"),
    ("Audit Notice: Discrepancy observed between Passport {PASSPORT} and Voter ID {VOTER_ID} for employee {NAME}, born {DOB}.", "kyc_note"),
    ("Loan Disbursement Note: Borrower {NAME}, residing at {ADDRESS}, PAN {PAN}, Aadhaar {AADHAAR}. Verified over mobile {PHONE}.", "loan_application"),
    ("Hi Support, my UPI {UPI_ID} was debited twice. My registered phone number is {PHONE}. User: {NAME}.", "support_chat"),
    ("Official Declaration:\nI, {NAME}, residing at {ADDRESS}, holding Driving License {DRIVING_LIC} and PAN {PAN}, confirm the above details.", "email")
]

BENCHMARK_TEMPLATES_HI = [
    ("ऋण आवेदन नोट: आवेदक {NAME}, पता {ADDRESS}, पैन संख्या {PAN}, आधार {AADHAAR}। सत्यापित फ़ोन: {PHONE}।", "loan_application"),
    ("शिकायत दर्ज: {NAME} के खाते {BANK_ACC} से IFSC {IFSC} पर अनधिकृत लेनदेन हुआ। मोबाइल: {PHONE}।", "support_chat"),
    ("पासपोर्ट सत्यापन: पासपोर्ट संख्या {PASSPORT}, जन्म तिथि {DOB}, नाम {NAME}। ड्राइविंग लाइसेंस: {DRIVING_LIC}।", "kyc_note"),
    ("महोदय, मेरा UPI {UPI_ID} काम नहीं कर रहा है। मेरा आधार कार्ड {AADHAAR} है और नाम {NAME} है।", "support_chat")
]

BENCHMARK_TEMPLATES_TA = [
    ("கடன் விண்ணப்ப குறிப்பு: விண்ணப்பதாரர் {NAME}, முகவரி {ADDRESS}, பான் {PAN}, ஆதார் {AADHAAR}. தொலைபேசி: {PHONE}.", "loan_application"),
    ("புகார் பதிவு: {NAME} அவர்களின் வங்கி கணக்கு {BANK_ACC}, IFSC {IFSC} இலிருந்து தவறான பரிவர்த்தனை. அலைபேசி: {PHONE}.", "support_chat"),
    ("கடவுச்சீட்டு சரிபார்ப்பு: பாஸ்போர்ட் {PASSPORT}, பிறந்த தேதி {DOB}, பெயர் {NAME}, ஓட்டுநர் உரிமம் {DRIVING_LIC}.", "kyc_note")
]


def render_template(template_str, text_type, lang):
    """Fills a template with randomly generated entities and computes exact character spans."""
    # Select pools based on language
    if lang == "hi":
        names_pool = NAMES_HI
        addr_pool = ADDRESSES_HI
    elif lang == "ta":
        names_pool = NAMES_TA
        addr_pool = ADDRESSES_TA
    elif lang == "hinglish":
        names_pool = NAMES_HINGLISH
        addr_pool = ADDRESSES_HINGLISH
    else:
        names_pool = NAMES_EN
        addr_pool = ADDRESSES_EN

    # Values mapping
    entity_generators = {
        "AADHAAR": gen_aadhaar(),
        "PAN": gen_pan(),
        "PHONE": gen_phone(),
        "UPI_ID": gen_upi(),
        "IFSC": gen_ifsc(),
        "BANK_ACC": gen_bank_acc(),
        "VOTER_ID": gen_voter_id(),
        "PASSPORT": gen_passport(),
        "DRIVING_LIC": gen_driving_lic(),
        "NAME": random.choice(names_pool),
        "ADDRESS": random.choice(addr_pool),
        "DOB": gen_dob(),
    }

    # Find placeholders and sort by appearance order
    # Placeholders look like {NAME}, {AADHAAR}, etc.
    import re
    matches = list(re.finditer(r"\{([A-Z_]+)\}", template_str))
    
    # Build the final text and compute spans
    final_text = ""
    spans = []
    last_idx = 0

    for match in matches:
        placeholder = match.group(1)
        val = entity_generators[placeholder]
        
        # Append literal text before placeholder
        final_text += template_str[last_idx:match.start()]
        
        # Span calculation
        start_char = len(final_text)
        end_char = start_char + len(val)
        final_text += val
        
        spans.append({
            "start": start_char,
            "end": end_char,
            "label": placeholder,
            "text": val
        })
        last_idx = match.end()

    # Append trailing literal text
    final_text += template_str[last_idx:]

    return {
        "text": final_text,
        "spans": spans,
        "language": lang,
        "text_type": text_type
    }


def generate_dataset(num_samples_per_lang=1500, out_dir="data"):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    train_file = Path(out_dir) / "train_v1.jsonl"
    bench_file = Path(out_dir) / "benchmark_v1.jsonl"

    print(f"Generating Training Dataset ({num_samples_per_lang} samples/language)...")
    train_data = []

    # English
    for _ in range(num_samples_per_lang):
        tpl, ttype = random.choice(TRAIN_TEMPLATES_EN)
        train_data.append(render_template(tpl, ttype, "en"))

    # Hindi
    for _ in range(num_samples_per_lang // 2):
        tpl, ttype = random.choice(TRAIN_TEMPLATES_HI)
        train_data.append(render_template(tpl, ttype, "hi"))
    # Hinglish
    for _ in range(num_samples_per_lang // 2):
        tpl, ttype = random.choice(TRAIN_TEMPLATES_HINGLISH)
        train_data.append(render_template(tpl, ttype, "hinglish"))

    # Tamil
    for _ in range(num_samples_per_lang):
        tpl, ttype = random.choice(TRAIN_TEMPLATES_TA)
        train_data.append(render_template(tpl, ttype, "ta"))

    random.shuffle(train_data)
    with open(train_file, "w", encoding="utf-8") as f:
        for row in train_data:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"[OK] Training set saved to {train_file} (Total: {len(train_data)} records)")

    # --- Benchmark Generation (Disjoint) ---
    print(f"Generating Frozen Benchmark Dataset (500 samples/language)...")
    bench_data = []
    
    # 500 English
    for _ in range(500):
        tpl, ttype = random.choice(BENCHMARK_TEMPLATES_EN)
        bench_data.append(render_template(tpl, ttype, "en"))
    
    # 500 Hindi
    for _ in range(500):
        tpl, ttype = random.choice(BENCHMARK_TEMPLATES_HI)
        bench_data.append(render_template(tpl, ttype, "hi"))
        
    # 500 Tamil
    for _ in range(500):
        tpl, ttype = random.choice(BENCHMARK_TEMPLATES_TA)
        bench_data.append(render_template(tpl, ttype, "ta"))

    random.shuffle(bench_data)
    with open(bench_file, "w", encoding="utf-8") as f:
        for row in bench_data:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"[OK] Frozen Benchmark saved to {bench_file} (Total: {len(bench_data)} records)")

    # Quick validation of spans
    sample = train_data[0]
    print("\n--- SAMPLE GENERATED ENTRY ---")
    print(f"Language:  {sample['language']} ({sample['text_type']})")
    print(f"Spans count: {len(sample['spans'])}")

if __name__ == "__main__":
    generate_dataset()
