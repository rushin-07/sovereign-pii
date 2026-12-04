import re

# Mapping of English and Hinglish spoken number words
WORD_TO_DIGIT = {
    # English
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "oh": "0",
    # Hindi / Hinglish phonetics
    "shunya": "0", "ek": "1", "do": "2", "teen": "3", "chaar": "4",
    "char": "4", "paanch": "5", "panch": "5", "chhah": "6", "chhe": "6",
    "chheh": "6", "saat": "7", "sat": "7", "aath": "8", "ath": "8",
    "nau": "9", "no": "9"
}

MULTIPLIERS = {
    "double": 2,
    "triple": 3
}

def parse_spoken_number_sequence(phrase: str) -> str:
    tokens = phrase.lower().split()
    digits = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in MULTIPLIERS and i + 1 < len(tokens):
            mult = MULTIPLIERS[tok]
            next_tok = tokens[i + 1]
            if next_tok in WORD_TO_DIGIT:
                digits.append(WORD_TO_DIGIT[next_tok] * mult)
                i += 2
                continue
        if tok in WORD_TO_DIGIT:
            digits.append(WORD_TO_DIGIT[tok])
        i += 1
    return "".join(digits)

test_phrases = [
    "mera phone number double nine eight seven six five four three two one hai",
    "aadhaar number four eight three two seven six one nine zero zero five four note karo",
    "mera number nau aath saat chheh paanch chaar teen do ek shunya hai"
]

for p in test_phrases:
    # Find contiguous sequences of spoken digit words
    # Tokenize and find sequences of length >= 10
    tokens = p.split()
    print("\nOriginal Phrase:", p)
    parsed = parse_spoken_number_sequence(p)
    print(f"Extracted Digits: {parsed} (Length: {len(parsed)})")
    if len(parsed) == 10:
        print("-> Identified as Spoken Indian Mobile Phone!")
    elif len(parsed) == 12:
        print("-> Identified as Spoken Aadhaar Number!")
