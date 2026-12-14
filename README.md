# SovereignPII v2: Air-Gapped Indian PII Defense & AI Token Gateway

[![PyPI version](https://img.shields.io/pypi/v/sovereign-pii.svg?color=10b981)](https://pypi.org/project/sovereign-pii/)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rushin-07/sovereign-pii/blob/main/demo.ipynb)
[![Hugging Face Weights](https://img.shields.io/badge/%F0%9F%A4%97%20Weights-rushin07%2Fsovereign--pii--indic--v1-yellow.svg)](https://huggingface.co/rushin07/sovereign-pii-indic-v1)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![DPDP Ready](https://img.shields.io/badge/Compliance-DPDP%202027-green.svg)](https://www.meity.gov.in)
[![Air-Gapped](https://img.shields.io/badge/Egress-0%20Bytes%20Local-emerald.svg)](https://github.com/rushin-07/sovereign-pii)

**SovereignPII** is an open-weight, hybrid (Deterministic + MuRIL Neural) PII detection and redaction gateway engineered for Indian fintech, healthcare, BPO, and enterprise AI workloads under **India's DPDP Act**.

It runs **100% locally inside your VPC, gateway proxy, or CPU container** with zero external network calls—scrubbing customer identities **before** prompts ever reach OpenAI, Anthropic, Gemini, or external APIs via **LiteLLM** and **Portkey.ai**.

<p align="center">
  <img src="assets/ui_preview.png" alt="SovereignPII v2 Catching Spoken Hinglish Aadhaar and Phone Numbers Offline" width="100%"/>
</p>

> **Try it in 30 seconds for free:** Click **[Open in Colab](https://colab.research.google.com/github/rushin-07/sovereign-pii/blob/main/demo.ipynb)** above, or install with `pip install sovereign-pii`.

---

## Why Existing Guardrails Fail in India

* **Microsoft Presidio / Regex-Only Tools:** Struggle on unpunctuated Hinglish chat logs, honorifics (`Bhai`, `Ben`, `Garu`, `Anna`), spoken Whisper transcripts (`"double nine eight seven..."`), informal landmark addresses (`"Opp. Chai tapri near metro pillar 45"`), and native Indic scripts.
* **Cloud DLP APIs / LLM Guardrails:** Transmit raw Indian citizen PII across borders before redaction and cost ~₹25.50+ per 1,000 documents.

---

## Quick Start (1-Line Redaction)

```bash
pip install sovereign-pii
```

```python
import sovereign_pii

clean = sovereign_pii.mask(
    "Mera naam Rahul Sharma hai, Aadhaar 4832 7619 0054 aur PAN ABCDE1234F."
)
print(clean)
# Mera naam [NAME_MASKED] hai, Aadhaar [AADHAAR_MASKED] aur PAN [PAN_MASKED].
```

---

## AI Gateway Guardrail Integrations

### 1. LiteLLM (Proxy `config.yaml` & Python SDK)
Supports both LiteLLM Proxy `CustomGuardrail` (`apply_guardrail`) and Python SDK callbacks (`pre_call_hook` / `async_pre_call_hook`):

```yaml
# config.yaml (LiteLLM Proxy)
guardrails:
  - guardrail_name: "sovereign-indian-pii"
    litellm_params:
      guardrail: sovereign_pii.litellm_guardrail.SovereignPIILiteLLMGuardrail
      mode: "pre_call"
      default_on: true
```

```python
import litellm
from sovereign_pii import SovereignPIILiteLLMGuardrail

guardrail = SovereignPIILiteLLMGuardrail(strategy="TAG")
litellm.callbacks = [guardrail]
```

### 2. Portkey.ai (Python SDK & BYOG Webhook)
Keep conversation coherence with deterministic `HASH` pseudonymization (`[NAME_a1b2]`), sanitize LLM replies on exit, or point Portkey's Webhook Guardrail to `python serve_api.py` (`POST /portkey-webhook`):

```python
from sovereign_pii import SovereignPIIPortkeyGuardrail

guard = SovereignPIIPortkeyGuardrail(strategy="HASH")
clean_prompt = guard.process_input("Customer Manoj Verma submitted DL-1420110012345.")
clean_reply = guard.process_output(llm_response)
```

---

## Core Capabilities

### Supported Indian Entities & Validators
| Entity | Method | Coverage & Edge-Case Guards |
|---|---|---|
| `AADHAAR` | Verhoeff Checksum + Context + Spoken STT | 12-digit UID (`2-9` start), hyphen/space grouped, `'O'` obfuscation, skips unspaced random timestamps |
| `PAN` | Pattern + Case/Entity Guard | Uppercase 10-char PAN + context-checked lowercase (`PCHABGJLFT` 4th char guard against lowercase words) |
| `PHONE` | Deterministic + Spoken STT | `+91` / `0` prefix, 10 digits (`6-9`), 5-5 spacing (`+91 98201 45892`), Hindi & English spoken numbers |
| `UPI_ID` | Strict Indian VPA List | 20+ Indian bank handles (`@okhdfcbank`, `@paytm`, `@ybl`, `@icici`, `@sbi`, `@oksbi`, etc.) |
| `EMAIL` | Deterministic Domain Regex | Separates `.com` / `.in` / `.org` emails from UPI VPAs |
| `DRIVING_LIC` | 36-State / UT Registry | State/UT code validation + RTO/year/digit structure |
| `VOTER_ID` | EPIC Pattern | 3 letters + 7 digits (blocks pure-digit false positives on order IDs) |
| `PASSPORT` | Prefix + Context Window | Indian passport format validated with proximity cues |
| `IFSC` | RBI Format | 4 letters + `0` + 6 alphanumeric characters |
| `NAME` | MuRIL + Hinglish Cues | Hindi, Hinglish, Bengali, Marathi, Gujarati, Telugu, Tamil, Kannada & bilingual parentheticals |
| `ADDRESS` | MuRIL + Boundary Snap | Multi-line Indian landmark addresses, sliding-window support for arbitrarily long documents |

### 4 Masking Strategies & Developer Controls
* **`TAG`:** `[NAME_MASKED]`, `[AADHAAR_MASKED]`
* **`PARTIAL`:** `XXXXXXXX0054`, `XXXXXX3210` (retains last N verification characters)
* **`HASH`:** `[NAME_9f3a]` (case-insensitive deterministic 4-char pseudonym for multi-turn LLM reasoning)
* **`GENERIC`:** `[REDACTED]`
* **Stateless Per-Call Controls:** Pass `allow_list=[...]` and `enabled_entities=[...]` per request safely in multi-threaded gateways.

---

## Verified Benchmarks

### Track A: Adversarial Suite (`run_track_a_adversarial.py`) — **10/10 Passed**
Verified across unpunctuated Whisper English/Hindi STT transcripts, spoken Hindi numerals, `'O'`-obfuscated Aadhaar, native **Bengali**, **Marathi**, **Gujarati**, **Telugu** records, landmark addresses, compact multi-guarantor tables, and symbol/leetspeak inputs.

### Track C: High-Volume CPU Stress Benchmark (`run_track_c_benchmark.py`)
Measured across **1,000 Indian enterprise documents** (174,998 characters / 2,928 entities redacted) on **pure CPU**:
* **Throughput:** `9.02 docs/sec` (`226.7 words/sec`)
* **Median Latency (p50):** `112.47 ms` (`61.48 ms` min, `141.10 ms` p95, `156.75 ms` p99)
* **Memory Stability:** `-0.89 MB` RSS drift across 1,000 documents (**Zero Memory Leaks Verified**)
* **Cost Advantage:** `₹0.005 / 1k docs` local CPU vs `₹25.50 / 1k docs` Cloud LLM guardrail (**99.98% reduction**)

---

## Run the Local Web Playground

```bash
cd hf_space
pip install -r requirements.txt
python app.py
```

---

## License & Compliance Notice

Licensed under **Apache License 2.0** by **Rushin Kamani** (`rushinkamani26@gmail.com`).  
Distributed strictly `"AS IS"` without warranties or liability. Under Section 8 of the Digital Personal Data Protection (DPDP) Act 2023, compliance obligations rest solely upon the deploying Data Fiduciary.
