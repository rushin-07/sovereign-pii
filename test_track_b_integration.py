import sys
import asyncio
from sovereign_pii import SovereignPIILiteLLMGuardrail, SovereignPIIPortkeyGuardrail, mask, detect

print("=" * 70)
print("TRACK B: LITELLM & PORTKEY INTEGRATION VERIFICATION")
print("=" * 70)

# 1. Test top-level 1-line functions
print("\n1. Testing Top-Level 1-Line Convenience Functions:")
sample = "Customer Priya Sharma with Aadhaar 4832 7619 0054 and PAN BKPSN4321R"
masked_1line = mask(sample, strategy="TAG")
print("  Original:", sample)
print("  Masked:  ", masked_1line)
assert "[NAME_MASKED]" in masked_1line and "[AADHAAR_MASKED]" in masked_1line, "1-line mask failed!"
print("  ✓ Top-level mask() verified successfully!")

# 2. Test LiteLLM Guardrail pre_call hook
print("\n2. Testing LiteLLM Pre-Call Guardrail Hook:")
litellm_guardrail = SovereignPIILiteLLMGuardrail(strategy="PARTIAL")

# Mock LiteLLM completion payload
mock_payload = {
    "model": "gpt-4o",
    "messages": [
        {"role": "system", "content": "You are an automated loan underwriting bot for an Indian NBFC."},
        {"role": "user", "content": "Applicant Ramesh Kumar with phone 9876543210 and Aadhaar 4832 7619 0054 submitted application."}
    ],
    "temperature": 0.7
}

print("  Input Payload to LiteLLM:")
print("   ", mock_payload["messages"][1]["content"])

sanitized_payload = litellm_guardrail.pre_call_hook(data=mock_payload)

print("  Sanitized Payload Forwarded to LLM:")
print("   ", sanitized_payload["messages"][1]["content"])

# Verify system message untouched and user message sanitized with PARTIAL masking
assert "automated loan underwriting bot" in sanitized_payload["messages"][0]["content"]
assert "XXXXXXXX0054" in sanitized_payload["messages"][1]["content"] or "4832" not in sanitized_payload["messages"][1]["content"]
print("  ✓ LiteLLM Pre-Call Guardrail successfully intercepted and sanitized user prompt!")

# 3. Test Portkey Guardrail Hook
print("\n3. Testing Portkey.ai Guardrail Hook:")
portkey_guardrail = SovereignPIIPortkeyGuardrail(strategy="HASH")
portkey_prompt = "Customer Manoj Verma submitted Driving License DL-1420110012345 from Koramangala."
clean_portkey = portkey_guardrail.process_input(portkey_prompt)
print("  Portkey Prompt Cleaned:", clean_portkey)
assert "[NAME_" in clean_portkey and "[DRIVING_LIC_" in clean_portkey
print("  ✓ Portkey.ai Guardrail hook (Input) verified successfully!")

# Test Portkey process_output (e.g. LLM generated response containing PII)
llm_reply = "Verification completed for Manoj Verma with DL-1420110012345."
clean_reply = portkey_guardrail.process_output(llm_reply)
print("  Portkey Output Cleaned:", clean_reply)
assert "[NAME_" in clean_reply and "[DRIVING_LIC_" in clean_reply
print("  ✓ Portkey.ai Guardrail hook (Output) verified successfully!")

print("\n" + "=" * 70)
print("TRACK B INTEGRATION VERIFICATION: 100% PASSED!")
print("=" * 70)
