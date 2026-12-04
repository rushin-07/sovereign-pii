import os
import re
import time
import hashlib
from enum import Enum
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional, Set, Iterable
import torch
from transformers import AutoTokenizer, AutoModelForTokenClassification, pipeline

DEFAULT_HF_REPO = "rushinkamani/sovereign-pii-indic-v1"


class MaskingStrategy(str, Enum):
    TAG = "TAG"                    # e.g., [NAME_MASKED], [AADHAAR_MASKED]
    PARTIAL = "PARTIAL"            # e.g., XXXXXXXX0054, XXXXXX3210 (keeps last N chars for verification)
    HASH = "HASH"                  # e.g., [NAME_a1b2], [NAME_a1b2] (consistent pseudonymization for LLMs)
    GENERIC = "GENERIC"            # e.g., [REDACTED]


class SovereignShield:
    """
    Production-Grade Hybrid Indian PII Defense Engine (v2 - Hardened).

    Features:
    1. Deterministic Multi-Entity Detection:
       - Aadhaar (12 digits with Verhoeff Checksum)
       - PAN (Permanent Account Number with casing & context validation)
       - Indian Mobile Phone (+91 / 0, 10 digits starting 6-9, supports 5-5 split)
       - UPI IDs (@okhdfcbank, @paytm, @ybl, @icici, @sbi, etc.)
       - Email Addresses (RFC-like local@domain.tld)
       - IFSC Codes (RBI format)
       - Voter ID / EPIC (3 letters + 7 digits)
       - Indian Passport (1 letter + 7 digits with context)
       - Driving License (36 Indian state codes + RTO + year + digits)
    2. Neural Multilingual Token Classification (MuRIL base fine-tuned):
       - Contextual Indian Names (North, South, East, West naming conventions)
       - Regional Scripts (Devanagari, Bengali, Gujarati, Telugu, Tamil, Kannada)
       - Informal / Phonetic Addresses ("Gali no 4", "Koramangala", "Near Mandir")
    3. Spoken Number Normalizer (Whisper/STT English & Hinglish dictated digits)
    4. Indian Honorifics & Slang Boundary Handling (Bhai, Ben, Ji, Garu, Anna, Saab)
    5. Casing-Resilient & Thread-Safe Sliding-Window Processing
    6. Developer Flexibility:
       - Strategies: TAG, PARTIAL, HASH, GENERIC
       - Stateless per-call Allowlist / Enabled Entities filtering
       - Custom regex extensions
    """

    # Verhoeff algorithm multiplication and permutation tables
    _VERHOEFF_D = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
        [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
        [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
        [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
        [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
        [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
        [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
        [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
        [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
    ]
    _VERHOEFF_P = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
        [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
        [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
        [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
        [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
        [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
        [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
    ]

    # Valid Indian State/UT codes for Driving Licenses
    _INDIAN_STATES = {
        "AP", "AR", "AS", "BR", "CG", "CH", "DD", "DL", "DN", "GA", "GJ", "HR",
        "HP", "JH", "JK", "KA", "KL", "LA", "LD", "MH", "ML", "MN", "MP", "MZ",
        "NL", "OD", "PB", "PY", "RJ", "SK", "TN", "TR", "TS", "UK", "UP", "WB"
    }

    # Official Income Tax PAN 4th-character entity codes
    _PAN_ENTITY_CODES = set("PCHABGJLFT")

    # Technical / DevOps single tokens commonly misclassified by multilingual NER as names
    _TECH_NON_NAMES = {
        "kubernetes", "docker", "pytorch", "tensorflow", "postgres", "postgresql",
        "redis", "nginx", "kafka", "fastapi", "gradio", "litellm", "portkey",
        "openai", "anthropic", "huggingface", "langchain", "graphql", "mongodb",
        "elasticsearch", "terraform", "ansible", "linux", "ubuntu", "react"
    }

    # Spoken number dictionaries for speech-to-text / call transcripts
    _WORD_TO_DIGIT = {
        "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
        "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
        "oh": "0", "shunya": "0", "ek": "1", "do": "2", "teen": "3",
        "chaar": "4", "char": "4", "paanch": "5", "panch": "5",
        "chhah": "6", "chhe": "6", "chheh": "6", "saat": "7", "sat": "7",
        "aath": "8", "ath": "8", "nau": "9", "no": "9"
    }
    _MULTIPLIERS = {"double": 2, "triple": 3}
    _ALL_SPOKEN = set(_WORD_TO_DIGIT.keys()).union(_MULTIPLIERS.keys())

    @staticmethod
    def resolve_model_path(model_path: Optional[str] = None) -> str:
        """Resolves weights path portably: explicit path -> env var -> local folder -> HF Hub."""
        if model_path:
            return model_path

        env_path = os.environ.get("SOVEREIGN_PII_MODEL_PATH")
        if env_path:
            return env_path

        module_dir = Path(__file__).resolve().parent
        cwd = Path.cwd()
        local_candidates = [
            module_dir / "model",
            module_dir.parent / "indian_pii_muril_model",
            module_dir.parent / "model",
            cwd / "indian_pii_muril_model",
            cwd / "model",
        ]
        for candidate in local_candidates:
            if candidate.is_dir() and (candidate / "config.json").exists():
                return str(candidate)

        return DEFAULT_HF_REPO

    def __init__(
        self,
        model_path: Optional[str] = None,
        min_confidence: float = 0.60,
        strategy: MaskingStrategy = MaskingStrategy.TAG,
        enabled_entities: Optional[Iterable[str]] = None,
        allow_list: Optional[Iterable[str]] = None,
        custom_patterns: Optional[Dict[str, str]] = None,
        partial_keep_chars: int = 4,
        device: Optional[str] = None
    ):
        resolved_path = self.resolve_model_path(model_path)

        self.model_path = resolved_path
        self.min_confidence = min_confidence
        self.strategy = self._normalize_strategy(strategy)
        self.enabled_entities = set(enabled_entities) if enabled_entities else None
        self.allow_list = set(w.strip().lower() for w in allow_list if w and w.strip()) if allow_list else set()
        self.custom_patterns = custom_patterns or {}
        self.partial_keep_chars = partial_keep_chars

        if device is not None:
            if str(device).lower() in ("cpu", "-1"):
                self.device = -1
            elif str(device).lower() in ("cuda", "gpu", "0"):
                self.device = 0
            else:
                self.device = device
        else:
            self.device = 0 if torch.cuda.is_available() else -1

        print(f"[SovereignShield v2] Loading from {resolved_path} (Device: {'GPU' if self.device == 0 else 'CPU'})...")
        self.tokenizer = AutoTokenizer.from_pretrained(resolved_path)
        self.model = AutoModelForTokenClassification.from_pretrained(resolved_path)
        self.pipe = pipeline(
            "ner",
            model=self.model,
            tokenizer=self.tokenizer,
            aggregation_strategy="simple",
            device=self.device
        )
        print("[SovereignShield v2] Engine initialized.")

    @staticmethod
    def _normalize_strategy(strategy: Optional[Any]) -> MaskingStrategy:
        if isinstance(strategy, MaskingStrategy):
            return strategy
        if isinstance(strategy, str):
            try:
                return MaskingStrategy(strategy.strip().upper())
            except ValueError:
                return MaskingStrategy.TAG
        return MaskingStrategy.TAG

    @classmethod
    def validate_verhoeff(cls, number_str: str) -> bool:
        """Validates 12-digit Aadhaar number using the official Verhoeff checksum algorithm."""
        clean = re.sub(r'\D', '', number_str)
        if len(clean) != 12:
            return False
        c = 0
        reversed_digits = [int(d) for d in clean[::-1]]
        for i, digit in enumerate(reversed_digits):
            c = cls._VERHOEFF_D[c][cls._VERHOEFF_P[i % 8][digit]]
        return c == 0

    def _extract_deterministic(self, text: str) -> List[Dict[str, Any]]:
        """High-precision regex extraction for all structured Indian identifiers."""
        spans = []

        # 1. Indian Mobile Phones (+91 / 0 optional, 10 digits starting with 6-9, supports 5-5 split)
        for m in re.finditer(r'(?<![\dA-Za-z])(?:(?:\+?91|0)[\-\s]?)?[6-9]\d{4}[\-\s]?\d{5}(?!\d)', text):
            spans.append({
                "label": "PHONE",
                "word": m.group(0),
                "start": m.start(),
                "end": m.end(),
                "score": 1.0,
                "source": "deterministic"
            })

        # 2. Aadhaar Numbers (12 digits starting 2-9; unspaced invalid-checksum numbers require Aadhaar context)
        aadhaar_ctx_re = re.compile(r'(?:aadhaar|aadhar|uidai|\buid\b|आधार|આધાર|আধার|ఆధార్|ஆதார்|ಆಧಾರ್)', re.IGNORECASE)
        for m in re.finditer(r'(?<![\d+A-Za-z])[2-9]\d{3}[\s\-]?\d{4}[\s\-]?\d{4}(?!\d)', text):
            raw_val = m.group(0)
            num_clean = re.sub(r'\D', '', raw_val)
            if len(num_clean) != 12:
                continue
            is_valid_verhoeff = self.validate_verhoeff(num_clean)
            has_grouping = bool(re.search(r'[\s\-]', raw_val))
            context_slice = text[max(0, m.start() - 50):min(len(text), m.end() + 50)]
            has_context = bool(aadhaar_ctx_re.search(context_slice))
            if is_valid_verhoeff or has_grouping or has_context:
                spans.append({
                    "label": "AADHAAR",
                    "word": raw_val,
                    "start": m.start(),
                    "end": m.end(),
                    "score": 0.99 if is_valid_verhoeff else 0.95,
                    "source": "deterministic"
                })

        # 3. PAN (Permanent Account Number - uppercase or lowercase with PAN context)
        pan_ctx_re = re.compile(r'(?:\bpan\b|पैन|প্যান|पॅन|પાન|పాన్)', re.IGNORECASE)
        for m in re.finditer(r'(?<![A-Z0-9])[A-Z]{5}[0-9]{4}[A-Z]{1}(?![A-Z0-9])', text, re.IGNORECASE):
            val = m.group(0)
            if val.isupper():
                spans.append({
                    "label": "PAN",
                    "word": val,
                    "start": m.start(),
                    "end": m.end(),
                    "score": 1.0,
                    "source": "deterministic"
                })
            else:
                ctx = text[max(0, m.start() - 40):min(len(text), m.end() + 40)]
                if val[3].upper() in self._PAN_ENTITY_CODES and pan_ctx_re.search(ctx):
                    spans.append({
                        "label": "PAN",
                        "word": val,
                        "start": m.start(),
                        "end": m.end(),
                        "score": 0.96,
                        "source": "deterministic"
                    })

        # 4. Voter ID / EPIC (3 letters + 7 digits; uppercase or Voter/EPIC context)
        voter_ctx_re = re.compile(r'(?:\bvoter\b|\bepic\b)', re.IGNORECASE)
        for m in re.finditer(r'(?<![A-Z0-9])[A-Z]{3}[0-9]{7}(?![A-Z0-9])', text, re.IGNORECASE):
            val = m.group(0)
            ctx = text[max(0, m.start() - 40):min(len(text), m.end() + 40)]
            if val[:3].isupper() or voter_ctx_re.search(ctx):
                spans.append({
                    "label": "VOTER_ID",
                    "word": val,
                    "start": m.start(),
                    "end": m.end(),
                    "score": 0.98,
                    "source": "deterministic"
                })

        # 5. Indian Passport (1 letter + 7 digits with context)
        for m in re.finditer(r'(?<![A-Z0-9])([A-Za-z])[1-9][0-9]{6}(?![A-Z0-9])', text):
            lead_char = m.group(1).upper()
            pre_context = text[max(0, m.start() - 25):m.start()].lower()
            post_context = text[m.end():min(len(text), m.end() + 25)].lower()
            ctx_combined = pre_context + " " + post_context
            is_strong_ctx = "passport" in ctx_combined
            is_weak_ctx = any(k in ctx_combined for k in ["pass", "travel", "visa", "citizen"])
            if is_strong_ctx or (is_weak_ctx and lead_char not in ("Q", "X", "Z")):
                spans.append({
                    "label": "PASSPORT",
                    "word": m.group(0),
                    "start": m.start(),
                    "end": m.end(),
                    "score": 0.98,
                    "source": "deterministic"
                })

        # 6. Driving License (State code + RTO + year + numbers)
        for m in re.finditer(r'(?<![A-Z0-9])([A-Z]{2})[\-\s]?[0-9]{2}[\-\s]?[0-9]{4}[\-\s]?[0-9]{7}(?![A-Z0-9])', text, re.IGNORECASE):
            st_code = m.group(1).upper()
            if st_code in self._INDIAN_STATES:
                spans.append({
                    "label": "DRIVING_LIC",
                    "word": m.group(0),
                    "start": m.start(),
                    "end": m.end(),
                    "score": 0.99,
                    "source": "deterministic"
                })

        # 7. IFSC Codes (4 letters, 0, 6 alphanumeric)
        for m in re.finditer(r'(?<![A-Z0-9])[A-Z]{4}0[A-Z0-9]{6}(?![A-Z0-9])', text, re.IGNORECASE):
            spans.append({
                "label": "IFSC",
                "word": m.group(0),
                "start": m.start(),
                "end": m.end(),
                "score": 1.0,
                "source": "deterministic"
            })

        # 8. UPI ID (strict Indian VPA handle@bank with no spaces)
        upi_pattern = (
            r'(?<![a-zA-Z0-9.\-_])[a-zA-Z0-9.\-_]{2,64}@'
            r'(okhdfcbank|okaxis|okicici|oksbi|paytm|upi|ybl|ibl|axl|ptaxis|ptyes|federal|kotak|apl|postbank|icici|sbi|hdfcbank|axisbank|slice|jupiteraxis)'
            r'(?![a-zA-Z0-9.\-_])'
        )
        upi_ranges = []
        for m in re.finditer(upi_pattern, text, re.IGNORECASE):
            upi_ranges.append((m.start(), m.end()))
            spans.append({
                "label": "UPI_ID",
                "word": m.group(0),
                "start": m.start(),
                "end": m.end(),
                "score": 1.0,
                "source": "deterministic"
            })

        # 8b. Email Addresses (domain.tld, non-overlapping with UPI VPAs)
        for m in re.finditer(r'(?<![a-zA-Z0-9._%+\-])[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}(?![a-zA-Z0-9.\-_])', text):
            if not any(max(m.start(), u_s) < min(m.end(), u_e) for u_s, u_e in upi_ranges):
                spans.append({
                    "label": "EMAIL",
                    "word": m.group(0),
                    "start": m.start(),
                    "end": m.end(),
                    "score": 1.0,
                    "source": "deterministic"
                })

        # 9. Conversational Indian Name Cues in Hinglish/English (with honorifics)
        name_patterns = [
            r'\b(?:mera|apna|hamara)\s+naam\s+([a-zA-Z]{2,20}(?:\s+[a-zA-Z]{2,20}){1,3}(?:\s+(?:bhai|ben|ji|anna|garu|saab))?)',
            r'\b(?:my\s+name\s+is|name\s+is)\s+([a-zA-Z]{2,20}(?:\s+[a-zA-Z]{2,20}){1,3})',
            r'\b(?:shri|smt|mr\.?|mrs\.?|ms\.?|dr\.?)\s+([a-zA-Z]{2,20}(?:\s+[a-zA-Z]{2,20}){1,3})'
        ]
        stop_words = {
            "hai", "hum", "aur", "ko", "mera", "my", "and", "or", "is",
            "from", "with", "the", "a", "i", "am", "please", "aadhaar",
            "pan", "phone", "mobile", "number", "bank", "account", "nahi",
            "submitted", "for", "on", "at", "in"
        }
        for pat in name_patterns:
            for m in re.finditer(pat, text, re.IGNORECASE):
                word = m.group(1).strip()
                tokens = []
                for t in word.split():
                    if t.lower() in stop_words:
                        break
                    tokens.append(t)
                if tokens:
                    clean_word = " ".join(tokens)
                    s_idx = m.start(1)
                    e_idx = s_idx + len(clean_word)
                    spans.append({
                        "label": "NAME",
                        "word": clean_word,
                        "start": s_idx,
                        "end": e_idx,
                        "score": 0.98,
                        "source": "conversational_cue"
                    })

        # 10. Developer Custom Patterns
        for custom_label, custom_regex in self.custom_patterns.items():
            for m in re.finditer(custom_regex, text):
                if m.end() > m.start():
                    spans.append({
                        "label": custom_label,
                        "word": m.group(0),
                        "start": m.start(),
                        "end": m.end(),
                        "score": 1.0,
                        "source": "custom_regex"
                    })

        return spans

    def _extract_spoken_numbers(self, text: str) -> List[Dict[str, Any]]:
        """Extracts spoken number sequences (e.g. 'double nine eight seven...') from speech-to-text transcripts."""
        pattern = r'\b(' + '|'.join(re.escape(w) for w in sorted(self._ALL_SPOKEN, key=len, reverse=True)) + r')\b'
        matches = list(re.finditer(pattern, text, re.IGNORECASE))
        if not matches:
            return []

        sequences = []
        current_group = [matches[0]]

        for m in matches[1:]:
            prev_m = current_group[-1]
            between = text[prev_m.end():m.start()]
            # Allow Whisper punctuation (commas, hyphens, periods) between spoken digits
            if between.strip(" ,.-") == "":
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

            words = re.findall(r'[a-z]+', raw_phrase.lower())
            digits = []
            i = 0
            while i < len(words):
                w = words[i]
                if w in self._MULTIPLIERS and i + 1 < len(words) and words[i + 1] in self._WORD_TO_DIGIT:
                    digits.append(self._WORD_TO_DIGIT[words[i + 1]] * self._MULTIPLIERS[w])
                    i += 2
                    continue
                if w in self._WORD_TO_DIGIT:
                    digits.append(self._WORD_TO_DIGIT[w])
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

    def _trim_boundary_artifacts(self, text: str, start: int, end: int, label: str) -> Tuple[int, int, str]:
        """Snaps to word boundaries, trims conjunctions and whitespace from model entity spans."""
        while start > 0 and text[start - 1].isalnum():
            start -= 1
        while end < len(text) and text[end].isalnum():
            end += 1

        snippet = text[start:end]

        # Handle unbalanced opening '(' inside NAME spans (e.g., bilingual transliterations)
        if snippet.count("(") > snippet.count(")"):
            open_idx = snippet.rfind("(")
            close_idx = text.find(")", end, min(len(text), end + 40))
            if (
                label == "NAME"
                and close_idx != -1
                and not re.search(r'[\d:;\n]', text[start + open_idx:close_idx])
            ):
                end = close_idx + 1
                snippet = text[start:end]
            else:
                snippet = snippet[:open_idx]
                end = start + len(snippet)

        # Trim trailing conjunctions only at the end of the span (preserves mid-address words)
        m_suffix = re.search(r'(?:\s+(?:and|or|hai|ka|ki|ke|se|is|my|aur|ko))+$', snippet, re.IGNORECASE)
        if m_suffix:
            snippet = snippet[:m_suffix.start()]
            end = start + len(snippet)

        # Trim punctuation and spaces (preserve balanced closing ')' at end of snippet)
        while snippet and (
            snippet[-1] in " ,.-/([]{}\'\"🌸📱📍:;"
            or (snippet[-1] == ")" and snippet.count(")") > snippet.count("("))
        ):
            snippet = snippet[:-1]
            end -= 1
        while snippet and snippet[0] in " ,.-/()[]{}'\"🌸📱📍:;":
            snippet = snippet[1:]
            start += 1

        return start, end, snippet

    @staticmethod
    def _build_chunks(text: str, max_chars: int = 340, stride_chars: int = 240) -> List[Tuple[str, int]]:
        """Creates exact-offset overlapping chunks bounded safely under BERT/MuRIL's 512-token limit."""
        if len(text) <= max_chars:
            return [(text, 0)]

        word_matches = list(re.finditer(r'\S+', text))
        # Handle whitespace-free blobs (e.g. dense JSON/CSV) via safe character sliding windows
        if not word_matches or max((m.end() - m.start() for m in word_matches), default=0) > max_chars:
            chunks = []
            pos = 0
            while pos < len(text):
                end = min(len(text), pos + max_chars)
                chunks.append((text[pos:end], pos))
                if end == len(text):
                    break
                pos += stride_chars
            return chunks

        chunks = []
        n_words = len(word_matches)
        idx = 0
        while idx < n_words:
            c_start = word_matches[idx].start()
            end_idx = idx
            while end_idx + 1 < n_words and (word_matches[end_idx + 1].end() - c_start) <= max_chars:
                end_idx += 1
            c_end = word_matches[end_idx].end()
            chunks.append((text[c_start:c_end], c_start))

            if end_idx >= n_words - 1:
                break

            # Advance next chunk past ~70% of current window for overlap without infinite loop
            target_offset = c_start + stride_chars
            next_idx = idx + 1
            while next_idx < end_idx and word_matches[next_idx].start() < target_offset:
                next_idx += 1
            idx = next_idx

        return chunks

    def detect(
        self,
        text: str,
        enabled_entities: Optional[Iterable[str]] = None,
        allow_list: Optional[Iterable[str]] = None
    ) -> List[Dict[str, Any]]:
        """Thread-safe detection pipeline combining deterministic rules and neural predictions."""
        if not text or not text.strip():
            return []

        active_enabled = set(enabled_entities) if enabled_entities is not None else self.enabled_entities
        active_allow = (
            set(w.strip().lower() for w in allow_list if w and w.strip())
            if allow_list is not None
            else self.allow_list
        )

        # 1. Deterministic Extraction (Structured Formats + Spoken Speech Numbers)
        deterministic_spans = self._extract_deterministic(text) + self._extract_spoken_numbers(text)
        occupied_ranges = [(s["start"], s["end"]) for s in deterministic_spans]

        def range_overlap(s1: int, e1: int, s2: int, e2: int) -> bool:
            return max(s1, s2) < min(e1, e2)

        # 2. Neural Token Classification via Exact-Offset Sliding Window
        chunks = self._build_chunks(text)
        neural_spans = []

        for c_text, c_offset in chunks:
            raw_ents = list(self.pipe(c_text))

            # Casing Resilience for all-lower or all-upper text
            if c_text.islower() or c_text.isupper():
                title_cased = c_text.title()
                if len(title_cased) == len(c_text):
                    raw_ents.extend(self.pipe(title_cased))

            for ent in raw_ents:
                score = float(ent["score"])
                if score < self.min_confidence:
                    continue

                lbl = ent["entity_group"]
                if lbl.startswith("B-") or lbl.startswith("I-"):
                    lbl = lbl[2:]

                g_start = c_offset + ent["start"]
                g_end = c_offset + ent["end"]

                g_start, g_end, clean_word = self._trim_boundary_artifacts(text, g_start, g_end, lbl)
                if not clean_word or len(clean_word) < 2:
                    continue

                # Structural sanity guards for neural predictions
                if lbl == "UPI_ID":
                    if " " in clean_word or "@" not in clean_word:
                        continue
                    if re.search(r'\.(com|in|org|net|edu|gov|io|co|co\.in)$', clean_word, re.IGNORECASE):
                        lbl = "EMAIL"
                elif lbl == "VOTER_ID" and not re.match(r'^[A-Za-z]{2,3}[0-9]{6,8}$', clean_word):
                    continue
                elif lbl == "PAN" and not (len(re.sub(r'\W', '', clean_word)) >= 9 and re.search(r'[A-Za-z]', clean_word) and re.search(r'\d', clean_word)):
                    continue
                elif lbl == "IFSC" and not (len(re.sub(r'\W', '', clean_word)) >= 10 and re.search(r'[A-Za-z]', clean_word) and re.search(r'\d', clean_word)):
                    continue
                elif lbl in ("PASSPORT", "DRIVING_LIC") and not (re.search(r'[A-Za-z]', clean_word) and re.search(r'\d', clean_word)):
                    continue
                elif lbl == "PHONE" and not re.search(r'[A-Za-z]', clean_word):
                    d = re.sub(r'\D', '', clean_word)
                    is_indian_mobile = (
                        (len(d) == 10 and d[0] in "6789")
                        or (len(d) == 12 and d.startswith("91") and d[2] in "6789")
                        or (len(d) == 11 and d.startswith("0") and d[1] in "6789")
                    )
                    if not is_indian_mobile:
                        continue
                elif lbl == "AADHAAR":
                    mapped = clean_word.replace("O", "0").replace("o", "0")
                    d = re.sub(r'\D', '', mapped)
                    if len(d) != 12:
                        continue
                    has_ctx = bool(re.search(
                        r'(?:aadhaar|aadhar|uidai|\buid\b|आधार|આધાર|আধার|ఆధార్|ஆதார்|ಆಧಾರ್)',
                        text[max(0, g_start - 50):min(len(text), g_end + 50)],
                        re.IGNORECASE
                    ))
                    if not (self.validate_verhoeff(d) or re.search(r'[\s\-]', clean_word) or has_ctx):
                        continue
                elif lbl == "BANK_ACC":
                    if re.search(r'[A-Za-z]', clean_word):
                        continue
                    d = re.sub(r'\D', '', clean_word)
                    if not (9 <= len(d) <= 18):
                        continue
                elif lbl == "NAME" and clean_word.lower() in self._TECH_NON_NAMES:
                    continue

                # Whitelist / Allowlist check
                words_in_span = [w.strip(" ,.-/()[]{}'\"").lower() for w in clean_word.split()]
                if any(w in active_allow for w in words_in_span) or clean_word.lower() in active_allow:
                    continue

                # Preserve deterministic hits over overlapping neural predictions
                if not any(range_overlap(g_start, g_end, o_s, o_e) for o_s, o_e in occupied_ranges):
                    neural_spans.append({
                        "label": lbl,
                        "word": clean_word,
                        "start": g_start,
                        "end": g_end,
                        "score": round(score, 4),
                        "source": "neural"
                    })

        # 3. Merge & Deduplicate (prefer longest span, or deterministic if equal)
        all_spans = deterministic_spans + neural_spans

        if active_enabled is not None:
            all_spans = [s for s in all_spans if s["label"] in active_enabled]

        if active_allow:
            all_spans = [
                s for s in all_spans
                if s["word"].lower() not in active_allow
                and not any(w.strip(" ,.-/()[]{}'\"").lower() in active_allow for w in s["word"].split())
            ]

        all_spans.sort(key=lambda x: (x["start"], -x["end"], 0 if x.get("source") != "neural" else 1))

        final_spans = []
        for s in all_spans:
            if not any(range_overlap(s["start"], s["end"], f["start"], f["end"]) for f in final_spans):
                final_spans.append(s)

        final_spans.sort(key=lambda x: x["start"])
        return final_spans

    def _format_replacement(self, ent: Dict[str, Any], strategy: MaskingStrategy) -> str:
        """Formats the masked placeholder based on the active masking strategy."""
        lbl = ent["label"]
        word = ent["word"]

        if strategy == MaskingStrategy.TAG:
            return f"[{lbl}_MASKED]"
        elif strategy == MaskingStrategy.GENERIC:
            return "[REDACTED]"
        elif strategy == MaskingStrategy.HASH:
            h = hashlib.sha256(word.strip().lower().encode("utf-8")).hexdigest()[:4]
            return f"[{lbl}_{h}]"
        elif strategy == MaskingStrategy.PARTIAL:
            clean_digits = re.sub(r'[\s\-]', '', word)
            k = self.partial_keep_chars
            if len(clean_digits) > k:
                return f"{'X' * (len(clean_digits) - k)}{clean_digits[-k:]}"
            return f"[{lbl}_MASKED]"

        return f"[{lbl}_MASKED]"

    def redact_entities(
        self,
        text: str,
        entities: List[Dict[str, Any]],
        strategy: Optional[Any] = None
    ) -> str:
        """Applies masking strategy to pre-detected entities from back to front without re-running inference."""
        if not text:
            return text
        active_strategy = self._normalize_strategy(strategy) if strategy is not None else self.strategy
        masked = text
        for ent in sorted(entities, key=lambda x: x["start"], reverse=True):
            placeholder = self._format_replacement(ent, active_strategy)
            masked = masked[:ent["start"]] + placeholder + masked[ent["end"]:]
        return masked

    def redact(
        self,
        text: str,
        strategy: Optional[Any] = None,
        enabled_entities: Optional[Iterable[str]] = None,
        allow_list: Optional[Iterable[str]] = None
    ) -> str:
        """Thread-safe redaction of sensitive PII from back to front preserving indices."""
        if not text:
            return text
        entities = self.detect(text, enabled_entities=enabled_entities, allow_list=allow_list)
        return self.redact_entities(text, entities, strategy=strategy)

    def redact_content(self, content: Any) -> Any:
        """Redacts strings or OpenAI/Anthropic multimodal message content lists in place safely (non-mutating copy)."""
        if isinstance(content, str):
            return self.redact(content)
        if isinstance(content, list):
            sanitized_parts = []
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str):
                    new_part = part.copy()
                    new_part["text"] = self.redact(part["text"])
                    sanitized_parts.append(new_part)
                else:
                    sanitized_parts.append(part)
            return sanitized_parts
        return content

    def mask(
        self,
        text: str,
        strategy: Optional[Any] = None,
        enabled_entities: Optional[Iterable[str]] = None,
        allow_list: Optional[Iterable[str]] = None
    ) -> str:
        """Convenience alias for redact()."""
        return self.redact(text, strategy=strategy, enabled_entities=enabled_entities, allow_list=allow_list)
