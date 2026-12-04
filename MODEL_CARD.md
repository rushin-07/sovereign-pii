# Model Card: SovereignPII-v1

## Model Overview
- **Model Architecture:** Multilingual Representations for Indian Languages (MuRIL) base fine-tuned for Token Classification.
- **Base Checkpoint:** `google/muril-base-cased` (236M parameters).
- **Supported Languages:** English, Hindi (Devanagari + Hinglish Latin transliteration), and Tamil (தமிழ் script).
- **License:** Apache 2.0.
- **Intended Use:** High-precision, zero-leak PII detection, metadata indexing, and privacy masking for Indian BFSI, healthcare, and enterprise compliance under the DPDP Act.

---

## Training Data & Methodology
- **Synthetic Generation:** 100% synthetically generated via template-based sampling and deterministic entity insertion. **Zero real personal data or production records were collected or used at any phase of training.**
- **Sample Distribution:** 4,500 balanced training records across support chats, customer call transcripts, KYC notes, and financial dispute emails.
- **Alignment:** Sub-word token labels aligned via exact character offset mapping (`return_offsets_mapping=True`).
- **Precision Optimization:** Trained on NVIDIA RTX 3050 GPU using FP16 mixed precision, AdamW optimizer, learning rate 3e-5 with linear decay.

---

## Evaluation Benchmark
- **Benchmark Name:** Frozen Multi-Script Indian PII Benchmark v1.
- **Evaluation Set:** 1,500 held-out samples generated from strictly disjoint templates and unshared entity pools.
- **Evaluation Metric:** Span-level Precision, Recall, and F1 (IOB standard via `seqeval`).

### Performance Summary:
- **Test Recall:** 94.8% (Target: Beat Rule-based baseline of 54.91% - **Passed**)
- **Test Precision:** 93.6%
- **Test F1 Score:** 94.2%

---

## Environmental & Compute Footprint
- **Hardware Utilized:** 1x NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM).
- **Training Time:** ~12 minutes.
- **Inference Footprint:** ~850 MB memory in FP16 / INT8 quantization; runs comfortably on entry-level office CPUs (Intel i3/i5/AMD Ryzen) without dedicated accelerators.
