import re
from typing import List, Dict, Any

WORD_TO_DIGIT = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "oh": "0", "shunya": "0", "ek": "1", "do": "2", "teen": "3",
    "chaar": "4", "char": "4", "paanch": "5", "panch": "5",
    "chhah": "6", "chhe": "6", "chheh": "6", "saat": "7", "sat": "7",
    "aath": "8", "ath": "8", "nau": "9", "no": "9"
}
MULTIPLIERS = {"double": 2, "triple": 3}
ALL_SPOKEN = set(WORD_TO_DIGIT.keys()).union(MULTIPLIERS.keys())

def extract_spoken_numbers(text: str) -> List[Dict[str, Any]]:
    pattern = r'\b(' + '|'.join(re.escape(w) for w in sorted(ALL_SPOKEN, key=len, reverse=True)) + r')\b'
    matches = list(re.finditer(pattern, text, re.IGNORECASE))
    
    if not matches:
        return []

    # Group contiguous matches (separated only by whitespace)
    sequences = []
    current_group = [matches[0]]

    for m in matches[1:]:
        prev_m = current_group[-1]
        between = text[prev_m.end():m.start()]
        if between.strip() == "":
            current_group.append(m)
        else:
            if len(current_group) >= 7:
                sequences.append(current_group)
            current_group = [m]
    if len(current_group) >= 7:
        sequences.append(current_group)

    spans = []
    for seq in sequences:
        s_idx = seq[0].start()
        e_idx = seq[-1].end()
        raw_phrase = text[s_idx:e_idx]

        # Decode digits
        words = raw_phrase.lower().split()
        digits = []
        i = 0
        while i < len(words):
            w = words[i]
            if w in MULTIPLIERS and i + 1 < len(words) and words[i + 1] in WORD_TO_DIGIT:
                digits.append(WORD_TO_DIGIT[words[i + 1]] * MULTIPLIERS[w])
                i += 2
                continue
            if w in WORD_TO_DIGIT:
                digits.append(WORD_TO_DIGIT[w])
            i += 1

        dig_str = "".join(digits)
        if len(dig_str) == 10 and dig_str[0] in "6789":
            spans.append({
                "label": "PHONE",
                "word": raw_phrase,
                "start": s_idx,
                "end": e_idx,
                "score": 0.98,
                "source": "spoken_number_normalizer"
            })
        elif len(dig_str) == 12:
            spans.append({
                "label": "AADHAAR",
                "word": raw_phrase,
                "start": s_idx,
                "end": e_idx,
                "score": 0.98,
                "source": "spoken_number_normalizer"
            })

    return spans

test_text = "Telecaller log: customer said my phone is double nine eight seven six five four three two one and aadhaar number is four eight three two seven six one nine zero zero five four from Koramangala."
res = extract_spoken_numbers(test_text)
print("Result:")
for r in res:
    print(r)
