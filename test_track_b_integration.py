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

# 2b. Test LiteLLM Proxy unified CustomGuardrail apply_guardrail entrypoint
print("\n2b. Testing LiteLLM Proxy apply_guardrail() Entrypoint:")
proxy_inputs = {
    "texts": ["Customer Priya Sharma PAN ABCDE1234F phone +91 98201 45892"],
    "structured_messages": [{"role": "user", "content": "Verify Aadhaar 4832 7619 0054"}]
}
cleaned_proxy = asyncio.run(litellm_guardrail.apply_guardrail(inputs=proxy_inputs, request_data={}, input_type="request"))
assert "ABCDE1234F" not in cleaned_proxy["texts"][0] and "4832" not in cleaned_proxy["structured_messages"][0]["content"]
print("  Proxy cleaned text:", cleaned_proxy["texts"][0])
print("  ✓ LiteLLM Proxy apply_guardrail() verified successfully!")

# 3. Test Portkey Guardrail Hook & Webhook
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

# 3b. Test FastAPI /portkey-webhook endpoint logic
from serve_api import portkey_webhook
wh_res = portkey_webhook({
    "hookType": "beforeRequestHook",
    "request": {
        "json": {
            "messages": [{"role": "user", "content": "Customer Priya Sharma Aadhaar 4832 7619 0054"}]
        }
    }
})
assert wh_res["verdict"] is True
wh_msg = wh_res["transformedData"]["request"]["json"]["messages"][0]["content"]
assert "[NAME_MASKED]" in wh_msg and "[AADHAAR_MASKED]" in wh_msg
print("  Portkey Webhook Transformed:", wh_msg)
print("  ✓ Portkey BYOG Webhook (/portkey-webhook) verified successfully!")

print("\n" + "=" * 70)
print("TRACK B INTEGRATION VERIFICATION: 100% PASSED!")
print("=" * 70)
