import re
from sovereign_shield import SovereignShield, MaskingStrategy

print("=" * 70)
print("ADVANCED ADVERSARIAL & FLEXIBILITY STRESS TEST SUITE")
print("=" * 70)

shield = SovereignShield()

# ==============================================================================
# TEST SUITE A: NEW IDENTIFIER DETECTIONS (VOTER ID, PASSPORT, DRIVING LICENSE)
# ==============================================================================
print("\n" + "─" * 40)
print("TEST SUITE A: EXPANDED INDIAN IDENTIFIERS")
print("─" * 40)

suite_a = [
    {
        "name": "Voter ID (EPIC)",
        "text": "Citizen Ramesh Kumar submitted Voter ID WZT1234567 for municipal verification.",
        "expect": ["NAME", "VOTER_ID"]
    },
    {
        "name": "Indian Passport (with travel context)",
        "text": "Passenger Sunita Patel with Indian Passport J9876543 cleared immigration at Delhi airport.",
        "expect": ["NAME", "PASSPORT"]
    },
    {
        "name": "Driving License (State DL format)",
        "text": "Driver Manoj Verma submitted Driving License DL-1420110012345 for commercial onboarding.",
        "expect": ["NAME", "DRIVING_LIC"]
    },
    {
        "name": "Indian Honorifics (Bhai / Ji / Ben)",
        "text": "Bhai mera naam Ramesh bhai hai aur Sharma ji ka account number check karna hai.",
        "expect": ["NAME"]
    }
]

for tc in suite_a:
    ents = shield.detect(tc["text"])
    labels = set(e["label"] for e in ents)
    passed = all(exp in labels for exp in tc["expect"])
    status = "✓ PASS" if passed else "❌ FAIL"
    print(f"\n{status} | {tc['name']}")
    for e in ents:
        print(f"       -> {e['label']:<12}: '{e['word']}' (src: {e.get('source')})")
    print(f"       Redacted: {shield.redact(tc['text'])}")

# ==============================================================================
# TEST SUITE B: DEVELOPER FLEXIBILITY - MASKING STRATEGIES
# ==============================================================================
print("\n" + "─" * 40)
print("TEST SUITE B: MASKING STRATEGIES (TAG, PARTIAL, HASH)")
print("─" * 40)

sample = "Customer Priya Sharma with Aadhaar 4832 7619 0054 and phone 9876543210. Contact Priya Sharma again tomorrow."

print("\nOriginal Text:")
print(f"  {sample}")

# 1. TAG Strategy
shield.strategy = MaskingStrategy.TAG
print("\n1. Strategy.TAG (Standard Privacy Replacement):")
print(f"  {shield.redact(sample)}")

# 2. PARTIAL Strategy (For Verification - Keep Last 4)
shield.strategy = MaskingStrategy.PARTIAL
shield.partial_keep_chars = 4
print("\n2. Strategy.PARTIAL (Keep Last 4 Digits for Fintech Support):")
print(f"  {shield.redact(sample)}")

# 3. HASH Strategy (Consistent Pseudonymization for LLM Reasoning)
shield.strategy = MaskingStrategy.HASH
hash_out = shield.redact(sample)
print("\n3. Strategy.HASH (Deterministic Pseudonym across Mentions):")
print(f"  {hash_out}")
# Verify both mentions of Priya Sharma have identical hash
hashes = [m.group(0) for m in re.finditer(r'\[NAME_[a-f0-9]{4}\]', hash_out)]
if len(hashes) == 2 and hashes[0] == hashes[1]:
    print(f"  ✓ Verified: Both mentions of 'Priya Sharma' resolved to identical hash: {hashes[0]}")
else:
    print(f"  ❌ Hash consistency failed: {hashes}")

# ==============================================================================
# TEST SUITE C: DEVELOPER ALLOWLIST & ENTITY FILTERING
# ==============================================================================
print("\n" + "─" * 40)
print("TEST SUITE C: WHITELISTING & SELECTIVE ENTITY FILTERING")
print("─" * 40)

custom_sample = "Employee Vikram Malhotra at Infosys Bengaluru with PAN ABCDE1234F and Internal ID EMP99123."

# Test C1: Allowlist ("Bengaluru" and "Infosys" protected from masking)
allow_shield = SovereignShield(allow_list=["Infosys", "Bengaluru"])
c1_out = allow_shield.redact(custom_sample)
print("\n1. Allowlist Test (Whitelist 'Infosys' and 'Bengaluru'):")
print(f"  {c1_out}")
if "Infosys" in c1_out and "Bengaluru" in c1_out:
    print("  ✓ PASS: Whitelisted company and city remained unmasked!")
else:
    print("  ❌ FAIL: Whitelisted tokens were mistakenly redacted.")

# Test C2: Selective Entity Filtering (Developer only wants to mask PAN and Aadhaar, keep names)
filter_shield = SovereignShield(enabled_entities={"PAN", "AADHAAR"})
c2_out = filter_shield.redact(custom_sample)
print("\n2. Selective Filtering Test (Mask ONLY PAN/Aadhaar, Keep Names):")
print(f"  {c2_out}")
if "Vikram Malhotra" in c2_out and "[PAN_MASKED]" in c2_out:
    print("  ✓ PASS: Name preserved, PAN redacted!")
else:
    print("  ❌ FAIL: Entity filtering did not work as expected.")

# Test C3: Custom Regex Integration (Company-specific Employee IDs)
custom_regex_shield = SovereignShield(custom_patterns={"EMPLOYEE_ID": r"EMP\d{5}"})
c3_out = custom_regex_shield.redact(custom_sample)
print("\n3. Custom Pattern Test (Company-Specific EMP ID):")
print(f"  {c3_out}")
if "[EMPLOYEE_ID_MASKED]" in c3_out:
    print("  ✓ PASS: Custom company regex successfully integrated into pipeline!")
else:
    print("  ❌ FAIL: Custom pattern was not caught.")

print("\n" + "=" * 70)
print("ADVANCED TEST SUITE COMPLETE")
print("=" * 70)
