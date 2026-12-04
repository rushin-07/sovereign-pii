"""
7-Language Synthetic Generator for the Stretch Milestone.
Languages: English, Hindi, Tamil, Telugu, Marathi, Bengali, Gujarati.
"""

import json
import random
import os
import string
from pathlib import Path

random.seed(42)

# Generators
def gen_aadhaar():
    d = "".join([str(random.randint(0, 9)) for _ in range(12)])
    return f"{d[:4]} {d[4:8]} {d[8:]}"

def gen_pan():
    return "".join(random.choices(string.ascii_uppercase, k=3)) + "P" + random.choice(string.ascii_uppercase) + "".join(random.choices(string.digits, k=4)) + random.choice(string.ascii_uppercase)

def gen_phone():
    return "+91 " + random.choice(["6","7","8","9"]) + "".join(random.choices(string.digits, k=9))

def gen_upi():
    return f"{random.choice(['user', 'kumar', 'sharma', 'patel', 'reddy'])}{random.randint(10,99)}@{random.choice(['okhdfcbank', 'paytm', 'ybl'])}"

def gen_ifsc():
    return f"{random.choice(['SBIN','HDFC','ICIC','BARB'])}0" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

def gen_bank_acc():
    return "".join(random.choices(string.digits, k=14))

# Pools
POOLS = {
    "en": {
        "names": ["Rahul Sharma", "Priya Patel", "Arjun Reddy", "Kavita Rao"],
        "addrs": ["Flat 402, Shanti Niketan, Andheri East, Mumbai 400069", "12/A Green Glen Layout, Bellandur, Bengaluru 560103"]
    },
    "hi": {
        "names": ["राहुल शर्मा", "प्रिया पटेल", "अमित कुमार", "स्नेहा वर्मा"],
        "addrs": ["फ्लैट ४०२, शांति निकेतन, अंधेरी पूर्व, मुंबई ४०००६९", "मकान नंबर १४, सिविल लाइन्स, जयपुर ३०२००६"]
    },
    "ta": {
        "names": ["கார்த்திக் சுப்ரமணியன்", "சுரேஷ் மேனன்", "தீபா நாயர்"],
        "addrs": ["வீட்டு எண் 14, அண்ணா நகர் மேற்கு, சென்னை 600040", "45 காந்தி சாலை, கோயம்புத்தூர் 641002"]
    },
    "te": {
        "names": ["వెంకటేష్ రావు", "సురేష్ వర్మ", "అనురాధ రెడ్డి", "శ్రీనివాస్ నాయుడు"],
        "addrs": ["ఇంటి నం. 4-50, బంజారా హిల్స్, హైదరాబాద్ 500034", "గాంధీ రోడ్, విజయవాడ 520002"]
    },
    "mr": {
        "names": ["अजिंक्य जोशी", "सोनम पाटील", "सचिन कुलकर्णी", "प्रणाली जाधव"],
        "addrs": ["प्लॉट ४५, कोथरूड, पुणे ४११०३८", "शिवाजी पार्क, दादर पश्चिम, मुंबई ४०००२८"]
    },
    "bn": {
        "names": ["অভিরূপ ব্যানার্জী", "দেবলীনা চ্যাটার্জী", "সৌমিক সেন", "মৌসুমী বোস"],
        "addrs": ["৫৬/২ পার্ক স্ট্রিট, কলকাতা ৭০০০১৬", "সল্টলেক সেক্টর ৫, বিধাননগর ৭০০০৯১"]
    },
    "gu": {
        "names": ["હાર્દિક પટેલ", "ધ્રુવી શાહ", "જીજ્ઞેશ મહેતા", "ભાવિકા ત્રિવેદી"],
        "addrs": ["પ્લોટ ૮૮, અલકાપુરી, વડોદરા ૩૯૦૦૦૭", "આશ્રમ રોડ, નવરંગપુરા, અમદાવાદ ૩૮૦૦૦૯"]
    }
}

# 1 Template per language
TEMPLATES = {
    "en": "Customer {NAME} with PAN {PAN} submitted Aadhaar {AADHAAR}. Mobile: {PHONE}, Bank Account: {BANK_ACC}.",
    "hi": "ग्राहक {NAME} का पैन {PAN} और आधार संख्या {AADHAAR} है। मोबाइल: {PHONE}, बैंक खाता: {BANK_ACC}।",
    "ta": "வாடிக்கையாளர் {NAME} அவர்களின் பான் {PAN} மற்றும் ஆதார் {AADHAAR}. தொடர்பு: {PHONE}, வங்கி கணக்கு: {BANK_ACC}.",
    "te": "వినియోగదారుడు {NAME} వారి పాన్ {PAN} మరియు ఆధార్ {AADHAAR}. ఫోన్: {PHONE}, బ్యాంక్ ఖాతా: {BANK_ACC}.",
    "mr": "ग्राहक {NAME} यांचा पॅन {PAN} आणि आधार क्रमांक {AADHAAR} आहे. संपर्क: {PHONE}, बँक खाते: {BANK_ACC}.",
    "bn": "গ্রাহক {NAME} এর প্যান {PAN} এবং আধার সংখ্যা {AADHAAR}। মোবাইল: {PHONE}, ব্যাংক অ্যাকাউন্ট: {BANK_ACC}।",
    "gu": "ગ્રાહક {NAME} નો પાન {PAN} અને આધાર નંબર {AADHAAR} છે. મોબાઈલ: {PHONE}, બેંક ખાતું: {BANK_ACC}."
}

def render_sample(lang):
    tpl = TEMPLATES[lang]
    pool = POOLS[lang]
    vals = {
        "NAME": random.choice(pool["names"]),
        "PAN": gen_pan(),
        "AADHAAR": gen_aadhaar(),
        "PHONE": gen_phone(),
        "BANK_ACC": gen_bank_acc()
    }
    import re
    matches = list(re.finditer(r"\{([A-Z_]+)\}", tpl))
    final_text = ""
    spans = []
    last_idx = 0
    for m in matches:
        ph = m.group(1)
        val = vals[ph]
        final_text += tpl[last_idx:m.start()]
        s = len(final_text)
        e = s + len(val)
        final_text += val
        spans.append({"start": s, "end": e, "label": ph, "text": val})
        last_idx = m.end()
    final_text += tpl[last_idx:]
    return {"text": final_text, "spans": spans, "language": lang}

def generate_7lang():
    train_data = []
    test_data = []
    for lang in ["en", "hi", "ta", "te", "mr", "bn", "gu"]:
        for _ in range(500):
            train_data.append(render_sample(lang))
        for _ in range(100):
            test_data.append(render_sample(lang))

    random.shuffle(train_data)
    random.shuffle(test_data)
    
    Path("data").mkdir(exist_ok=True)
    with open("data/train_7lang.jsonl", "w", encoding="utf-8") as f:
        for r in train_data:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open("data/benchmark_7lang.jsonl", "w", encoding="utf-8") as f:
        for r in test_data:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            
    print(f"[OK] Generated 7-language dataset: {len(train_data)} train, {len(test_data)} test across 7 languages.")

if __name__ == "__main__":
    generate_7lang()
