"""
Pre-Launch Edge-Case, Thread-Safety, & Regression Verification Suite.
Validates all fixes discovered during the public-launch audit.
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

import sovereign_pii
from sovereign_pii import (
    SovereignShield,
    MaskingStrategy,
    SovereignPIILiteLLMGuardrail,
    SovereignPIIPortkeyGuardrail,
)

print("=" * 75)
print("PRE-LAUNCH REGRESSION & EDGE-CASE AUDIT SUITE")
print("=" * 75)

shield = SovereignShield()

# 1. False-positive resistance on tech/order/timestamp strings
fp_cases = [
    ("Lowercase 10-char tech string", "video1080p stream and batch2026a build ready"),
    ("Order # digits", "Order #5432109876 failed due to timeout"),
    ("Unspaced 12-digit timestamp/invoice", "Invoice ref 202612041234 and tracking 445566778899 confirmed"),
    ("Technical empty string", "   \n\t "),
    ("5-digit order number (not BANK_ACC)", "Swiggy order #98214 failed"),
    ("Clean DevOps technical query", "Database sharding across Kubernetes clusters and Docker containers"),
]
for label, txt in fp_cases:
    ents = shield.detect(txt)
    assert len(ents) == 0, f"False positive in {label}: {ents}"
    print(f"  [PASS] Zero false positives -> {label}")

# 2b. Passport Z-series with explicit context
assert shield.detect("Passport number Z1234567")[0]["label"] == "PASSPORT"
print("  [PASS] Strong-context Passport Z-series detected")

# 2. Valid Aadhaar edge cases (valid Verhoeff unspaced + spaced + context unspaced + invalid unspaced rejected)
assert shield.detect("367598346016")[0]["label"] == "AADHAAR", "Valid Verhoeff unspaced Aadhaar failed"
assert shield.detect("367598346015") == [], "Unspaced invalid-Verhoeff without context should not trigger"
assert shield.detect("4832 7619 0054")[0]["label"] == "AADHAAR", "Grouped Aadhaar failed"
assert shield.detect("aadhaar 483276190054")[0]["label"] == "AADHAAR", "Context unspaced Aadhaar failed"
print("  [PASS] Aadhaar Verhoeff / grouped / context checks")

# 3. Spoken numbers with Whisper commas & hyphens
stt_commas = "mera phone double nine, eight seven, six five, four three, two one hai"
stt_res = shield.mask(stt_commas)
assert "[PHONE_MASKED]" in stt_res, f"Comma-separated spoken numbers missed: {stt_res}"
print(f"  [PASS] Whisper comma spoken digits -> {stt_res}")

# 4. Mid-address conjunction safety ('Plot 4 and 5...')
addr_txt = "Send to Plot 4 and 5, Sector 9, Navi Mumbai 400703"
addr_res = shield.mask(addr_txt)
assert "Sector 9" not in addr_res, f"Address truncated at 'and': {addr_res}"
print(f"  [PASS] Mid-address 'and' preserved intact -> {addr_res}")

# 5. Long document with DUPLICATE 60-word paragraphs (verifies exact sliding window offsets)
dup_para = (
    "Standard banking compliance disclaimer applying across all domestic Indian accounts under DPDP Act guidelines and RBI circular notifications. "
    * 4
)
long_dup_doc = dup_para + " Second half customer Priya Sharma Aadhaar 4832 7619 0054 PAN ABCDE1234F."
long_masked = shield.mask(long_dup_doc)
assert "Priya Sharma" not in long_masked and "4832 7619 0054" not in long_masked and "ABCDE1234F" not in long_masked
assert long_masked.startswith(dup_para), f"Duplicate first half was corrupted: {long_masked[:120]}"
print("  [PASS] Sliding-window exact offset preservation on duplicate long text")

# 6. Whitespace-free >600 char dense JSON blob (must NOT overflow 512 tokens)
dense_json = '{"meta":"' + ('x' * 500) + '","pan":"ABCDE1234F","phone":"+919820145892","upi":"rohit@okicici","email":"rohit@gmail.com"}'
dense_masked = shield.mask(dense_json)
assert "[PAN_MASKED]" in dense_masked and "[PHONE_MASKED]" in dense_masked and "[UPI_ID_MASKED]" in dense_masked and "[EMAIL_MASKED]" in dense_masked
print("  [PASS] Dense >600 char whitespace-free JSON processed without 512-token crash")

# 7. Stateless per-call overrides (zero mutation of shared Shield instance)
orig_strat = shield.strategy
orig_allow = set(shield.allow_list)
orig_enabled = shield.enabled_entities
res_custom = shield.mask(
    "Infosys employee Priya Sharma PAN ABCDE1234F Aadhaar 4832 7619 0054",
    strategy="PARTIAL",
    enabled_entities=["PAN"],
    allow_list=["Infosys"]
)
assert "[PAN_MASKED]" not in res_custom and "XXXX234F" in res_custom and "4832 7619 0054" in res_custom
assert shield.strategy == orig_strat and shield.allow_list == orig_allow and shield.enabled_entities == orig_enabled
assert shield.detect("Priya Sharma PAN ABCDE1234F", enabled_entities=[]) == []
print("  [PASS] Stateless concurrency safety & empty enabled_entities=[] behavior")

# 8. Lowercase PAN with 'pan' context vs lowercase noise
assert shield.detect("mera pan abcpb1234f hai")[0]["label"] == "PAN"
print("  [PASS] Lowercase context-verified PAN detected")

# 9. LiteLLM multimodal & Portkey checks
llm_guard = SovereignPIILiteLLMGuardrail(strategy="TAG")
mm_payload = {
    "messages": [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Verify customer Priya Sharma PAN ABCDE1234F and email priya@tcs.com"},
                {"type": "image_url", "image_url": {"url": "https://example.com/kyc.png"}}
            ]
        }
    ]
}
cleaned_mm = llm_guard.pre_call_hook(data=mm_payload)
clean_text_part = cleaned_mm["messages"][0]["content"][0]["text"]
assert "[NAME_MASKED]" in clean_text_part and "[PAN_MASKED]" in clean_text_part and "[EMAIL_MASKED]" in clean_text_part
print(f"  [PASS] LiteLLM multimodal content sanitized -> {clean_text_part}")

# 10. Top-level 1-line kwargs forwarding
one_liner = sovereign_pii.mask(
    "Infosys Priya Sharma PAN ABCDE1234F",
    strategy="HASH",
    allow_list=["Infosys"],
    enabled_entities=["PAN", "NAME"]
)
assert "Infosys" in one_liner and "[NAME_" in one_liner and "[PAN_" in one_liner
print(f"  [PASS] Top-level sovereign_pii.mask kwargs -> {one_liner}")

print("\nALL 10 PRE-LAUNCH REGRESSION CHECKS PASSED!")
