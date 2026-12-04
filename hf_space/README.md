---
title: SovereignPII Indic v2
emoji: 🛡️
colorFrom: green
colorTo: indigo
sdk: gradio
sdk_version: 6.32.0
app_file: app.py
pinned: false
license: apache-2.0
short_description: Air-Gapped Indian PII Defense & AI Token Gateway (DPDP 2027)
---

# 🛡️ SovereignPII Indic v2

An open-weight, air-gapped PII detection and redaction engine built for **India's Digital Personal Data Protection (DPDP) Act**. Scrubs customer PII locally before prompts reach OpenAI, Anthropic, or external APIs via **LiteLLM** and **Portkey.ai**.

## 📊 Key Verified Highlights
- **Hybrid Defense:** Combines **MuRIL** multilingual token classification with deterministic **Verhoeff Aadhaar checksum**, PAN, Indian mobile (`+91`/5-5 split), UPI VPAs, Email, IFSC, Voter ID, Passport, and 36-state Driving License extractors.
- **Speech & Regional Coverage:** Normalizes spoken Hinglish/English Whisper transcripts and handles English, Hindi, Bengali, Marathi, Gujarati, Telugu, Tamil, and Kannada scripts.
- **CPU Speed & Memory:** **9.02 docs/sec** (**112.47 ms** median p50 latency on pure CPU, zero memory leak over 1,000 docs).
- **Zero Cloud Egress:** Runs 100% inside your own VPC or laptop at **~₹0.005 / 1k docs** (99.98% cheaper than cloud LLM guardrails).

## 🚀 Author
**Rushin Kamani** — Apache 2.0 License
