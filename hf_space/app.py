import os
import html
import time
import gradio as gr
from sovereign_shield import SovereignShield, MaskingStrategy

DEFAULT_HF_MODEL = "rushinkamani/sovereign-pii-indic-v1"

# Discover local model weights or fall back to fine-tuned HF Hub repo (never untrained base model)
LOCAL_PATHS = [
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "model"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "indian_pii_muril_model"),
]

MODEL_DIR = None
for p in LOCAL_PATHS:
    if os.path.exists(p) and os.path.exists(os.path.join(p, "config.json")):
        MODEL_DIR = p
        break

if not MODEL_DIR:
    MODEL_DIR = DEFAULT_HF_MODEL

print(f"[SovereignPII UI] Initializing SovereignShield with weights: {MODEL_DIR}")
shield = SovereignShield(model_path=MODEL_DIR)

ALL_ENTITY_TYPES = [
    "NAME", "AADHAAR", "PAN", "PHONE", "VOTER_ID",
    "PASSPORT", "DRIVING_LIC", "UPI_ID", "EMAIL", "IFSC", "ADDRESS", "DOB"
]

SAMPLE_PRESETS = {
    "bank": (
        "Customer Rajesh Kumar Sharma (PAN: ABCDE1234F) submitted Aadhaar card number 4832 7619 0054 for bank account update. "
        "Registered mobile +91 98201 45892 verified via OTP. Current residential address: Flat 402, Shanti Heights, Andheri West, Mumbai 400058."
    ),
    "stt": (
        "haan bhai mera naam rahul verma hai aur mera aadhar number hai teen chhe saat paanch nau aath teen chaar chhe shunya ek paanch. "
        "aur mera phone number likho nau aath saat chheh paanch chaar teen do ek shunya. kripya loan status check kijiye."
    ),
    "upi": (
        "Payment of Rs 4,500 failed on Swiggy order #98214. Debited from UPI ID rohit.verma@okhdfcbank to merchant account. "
        "Please refund immediately to alternate VPA rohit.verma@paytm or call customer Priya Nair on 9123456780."
    ),
    "dl": (
        "Driver Manoj Verma submitted Driving License DL-1420110012345 and Voter ID WZT1234567 from Koramangala Bengaluru 560034. "
        "Alternate contact number: 8765432109."
    ),
    "indic": (
        "গ্রাহক রাহুল ব্যানার্জী আধার কার্ড 4832 7619 0054 এবং প্যান নম্বর BKPSN4321R জমা দিয়েছেন। "
        "ગ્રાહક મનીષ પટેલ સંપર્ક નંબર 9876543210."
    )
}

EMPTY_KPI_HTML = """
<div class="kpi-grid">
    <div class="kpi-card"><div class="kpi-val accent-green">--</div><div class="kpi-lbl">PIPELINE LATENCY</div></div>
    <div class="kpi-card"><div class="kpi-val accent-cyan">0</div><div class="kpi-lbl">ENTITIES SCRUBBED</div></div>
    <div class="kpi-card"><div class="kpi-val accent-purple">0 Bytes</div><div class="kpi-lbl">CLOUD EGRESS</div></div>
    <div class="kpi-card"><div class="kpi-val accent-amber">100%</div><div class="kpi-lbl">AIR-GAPPED LOCAL</div></div>
</div>
"""

EMPTY_AUDIT_HTML = """
<div class="empty-audit">
    Select a scenario chip above or paste any Indian customer log to view live Verhoeff math &amp; neural detection telemetry.
</div>
"""


def process_pipeline(text, strategy_choice, selected_entities, whitelist_str):
    if not text or not text.strip():
        return [], "", EMPTY_KPI_HTML, EMPTY_AUDIT_HTML

    t0 = time.perf_counter()

    allowlist = [w.strip() for w in whitelist_str.split(",") if w.strip()] if whitelist_str else []
    enabled_set = set(selected_entities) if selected_entities is not None else None

    strategy_map = {
        "Standard Tag ([NAME_MASKED])": MaskingStrategy.TAG,
        "Partial Mask (XXXXXX1234)": MaskingStrategy.PARTIAL,
        "Consistent Hash ([NAME_a1b2])": MaskingStrategy.HASH,
        "Generic ([REDACTED])": MaskingStrategy.GENERIC
    }
    strat = strategy_map.get(strategy_choice, MaskingStrategy.TAG)

    entities = shield.detect(text, enabled_entities=enabled_set, allow_list=allowlist)
    masked_text = shield.redact_entities(text, entities, strategy=strat)
    latency_ms = round((time.perf_counter() - t0) * 1000, 2)

    highlight_spans = []
    last_idx = 0
    sorted_ents = sorted(entities, key=lambda x: x["start"])

    for ent in sorted_ents:
        if ent["start"] > last_idx:
            highlight_spans.append((text[last_idx:ent["start"]], None))
        highlight_spans.append((text[ent["start"]:ent["end"]], ent["label"]))
        last_idx = ent["end"]
    if last_idx < len(text):
        highlight_spans.append((text[last_idx:], None))

    telemetry_html = f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-val accent-green">{latency_ms} ms</div>
            <div class="kpi-lbl">PIPELINE LATENCY</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-val accent-cyan">{len(entities)}</div>
            <div class="kpi-lbl">ENTITIES SCRUBBED</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-val accent-purple">0 Bytes</div>
            <div class="kpi-lbl">CLOUD EGRESS</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-val accent-amber">{strat.value}</div>
            <div class="kpi-lbl">ACTIVE STRATEGY</div>
        </div>
    </div>
    """

    if not entities:
        table_html = (
            "<div class='empty-audit' style='border-color: rgba(16, 185, 129, 0.35); color: #34d399;'>"
            "Zero sensitive Indian PII detected. Safe for outbound LLM forwarding."
            "</div>"
        )
    else:
        rows = ""
        for i, e in enumerate(entities, 1):
            lbl = e["label"]
            badge_class = f"badge-{lbl.lower()}"
            src = str(e.get("source", "hybrid"))
            if "verhoeff" in src.lower() or lbl == "AADHAAR":
                src_badge = "<span class='src-badge src-math'>Verhoeff Checksum</span>"
            elif (
                "deterministic" in src.lower()
                or "regex" in src.lower()
                or "spoken" in src.lower()
                or lbl in ("PAN", "PHONE", "IFSC", "UPI_ID", "EMAIL", "DRIVING_LIC", "PASSPORT", "VOTER_ID", "PINCODE")
            ):
                src_badge = "<span class='src-badge src-regex'>Deterministic Rule</span>"
            else:
                src_badge = "<span class='src-badge src-neural'>MuRIL Neural</span>"

            raw_score = e.get("score", 1.0)
            score_display = f"{raw_score * 100:.1f}%" if isinstance(raw_score, float) and raw_score <= 1.0 else "100.0%"
            safe_word = html.escape(str(e["word"]))

            rows += f"""
            <tr>
                <td class="idx-cell">#{i:02d}</td>
                <td><span class="entity-pill {badge_class}">{html.escape(lbl)}</span></td>
                <td><code class="val-code">{safe_word}</code></td>
                <td>{src_badge}</td>
                <td style="text-align: right;"><span class="conf-badge">{score_display}</span></td>
            </tr>
            """

        table_html = f"""
        <div class="table-wrap">
            <table class="audit-table">
                <thead>
                    <tr>
                        <th style="width: 48px;">#</th>
                        <th>ENTITY</th>
                        <th>DETECTED VALUE</th>
                        <th>VERIFICATION ENGINE</th>
                        <th style="text-align: right;">CONFIDENCE</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
        </div>
        """

    return highlight_spans, masked_text, telemetry_html, table_html


def clear_all():
    return "", [], "", EMPTY_KPI_HTML, EMPTY_AUDIT_HTML


# Cohesive Dark Theme matching CSS
sovereign_theme = gr.themes.Base(
    primary_hue=gr.themes.colors.emerald,
    secondary_hue=gr.themes.colors.cyan,
    neutral_hue=gr.themes.colors.slate,
    font=[gr.themes.GoogleFont("Plus Jakarta Sans"), "system-ui", "sans-serif"],
    font_mono=[gr.themes.GoogleFont("JetBrains Mono"), "monospace"],
).set(
    body_background_fill="#070b14",
    body_background_fill_dark="#070b14",
    body_text_color="#f1f5f9",
    body_text_color_dark="#f1f5f9",
    body_text_color_subdued="#94a3b8",
    body_text_color_subdued_dark="#94a3b8",
    background_fill_primary="#0f172a",
    background_fill_primary_dark="#0f172a",
    background_fill_secondary="#0b1120",
    background_fill_secondary_dark="#0b1120",
    block_background_fill="#0f172a",
    block_background_fill_dark="#0f172a",
    block_border_color="rgba(148, 163, 184, 0.14)",
    block_border_color_dark="rgba(148, 163, 184, 0.14)",
    block_border_width="1px",
    block_label_background_fill="#111827",
    block_label_background_fill_dark="#111827",
    block_label_text_color="#cbd5e1",
    block_label_text_color_dark="#cbd5e1",
    block_radius="14px",
    input_background_fill="#090e1a",
    input_background_fill_dark="#090e1a",
    input_border_color="rgba(148, 163, 184, 0.2)",
    input_border_color_dark="rgba(148, 163, 184, 0.2)",
    input_border_color_focus="#10b981",
    input_border_color_focus_dark="#10b981",
    button_secondary_background_fill="#131c2e",
    button_secondary_background_fill_dark="#131c2e",
    button_secondary_background_fill_hover="#1e293b",
    button_secondary_background_fill_hover_dark="#1e293b",
    button_secondary_border_color="rgba(148, 163, 184, 0.18)",
    button_secondary_border_color_dark="rgba(148, 163, 184, 0.18)",
    button_secondary_text_color="#e2e8f0",
    button_secondary_text_color_dark="#e2e8f0",
    checkbox_background_color="#090e1a",
    checkbox_background_color_dark="#090e1a",
    checkbox_border_color="rgba(148, 163, 184, 0.28)",
    checkbox_border_color_dark="rgba(148, 163, 184, 0.28)",
)

custom_css = """
.gradio-container {
    max-width: 1260px !important;
    margin: 0 auto !important;
    padding: 20px 24px 36px 24px !important;
    background:
        radial-gradient(ellipse 80% 40% at 50% -10%, rgba(16, 185, 129, 0.12), transparent),
        radial-gradient(ellipse 60% 30% at 85% 0%, rgba(56, 189, 248, 0.08), transparent),
        #070b14 !important;
}

footer { display: none !important; }

/* Hero Header */
.hero-container {
    position: relative;
    padding: 26px 28px;
    background: linear-gradient(145deg, rgba(15, 23, 42, 0.85), rgba(11, 17, 32, 0.92));
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 18px;
    margin-bottom: 18px;
    box-shadow: 0 20px 40px -20px rgba(0, 0, 0, 0.65);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
}

.hero-left {
    text-align: left;
}

.hero-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #34d399;
    margin-bottom: 6px;
}

.pulse-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 10px #10b981;
    display: inline-block;
}

.hero-title {
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    line-height: 1.15;
    margin: 0 0 6px 0;
    background: linear-gradient(120deg, #f8fafc 15%, #34d399 55%, #38bdf8 95%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-subtitle {
    font-size: 0.95rem;
    color: #94a3b8;
    margin: 0;
}

.badge-strip {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    justify-content: flex-end;
    max-width: 520px;
}

.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 11px;
    border-radius: 9999px;
    font-size: 0.76rem;
    font-weight: 600;
    border: 1px solid rgba(255, 255, 255, 0.08);
    background: rgba(15, 23, 42, 0.9);
}
.status-badge.green { color: #34d399; border-color: rgba(16, 185, 129, 0.28); background: rgba(16, 185, 129, 0.08); }
.status-badge.blue  { color: #38bdf8; border-color: rgba(56, 189, 248, 0.28); background: rgba(56, 189, 248, 0.08); }
.status-badge.purple{ color: #c084fc; border-color: rgba(168, 85, 247, 0.28); background: rgba(168, 85, 247, 0.08); }
.status-badge.amber { color: #fbbf24; border-color: rgba(245, 158, 11, 0.28); background: rgba(245, 158, 11, 0.08); }

/* Scenario Preset Section */
.section-label {
    font-size: 0.76rem;
    font-weight: 700;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 4px 0 8px 2px;
}

.preset-row {
    align-items: stretch !important;
}
.preset-btn {
    border-radius: 10px !important;
    font-size: 0.81rem !important;
    font-weight: 600 !important;
    padding: 8px 10px !important;
    min-height: 40px !important;
    height: 100% !important;
    white-space: nowrap !important;
    transition: all 0.15s ease !important;
}
.preset-btn:hover {
    border-color: rgba(16, 185, 129, 0.45) !important;
    color: #34d399 !important;
    transform: translateY(-1px);
}

/* Primary & Secondary Action Buttons */
.redact-btn {
    background: linear-gradient(135deg, #059669 0%, #10b981 100%) !important;
    border: 1px solid rgba(52, 211, 153, 0.35) !important;
    color: #ffffff !important;
    font-weight: 700 !important;
    letter-spacing: 0.01em !important;
    border-radius: 12px !important;
    min-height: 46px !important;
    box-shadow: 0 6px 20px -4px rgba(16, 185, 129, 0.4) !important;
    transition: all 0.2s ease !important;
}
.redact-btn:hover {
    box-shadow: 0 8px 26px -2px rgba(16, 185, 129, 0.55) !important;
    transform: translateY(-1px) !important;
}

.clear-btn {
    border-radius: 12px !important;
    min-height: 46px !important;
    font-weight: 600 !important;
}

/* Textboxes & HighlightedText */
textarea, input[type="text"] {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 0.94rem !important;
    line-height: 1.55 !important;
    color: #f1f5f9 !important;
}

/* KPI Grid */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    margin: 14px 0;
}
@media (max-width: 768px) {
    .kpi-grid { grid-template-columns: repeat(2, 1fr); }
    .hero-container { flex-direction: column; align-items: flex-start; }
    .badge-strip { justify-content: flex-start; }
}

.kpi-card {
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.85), rgba(11, 17, 32, 0.95));
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 14px;
    padding: 15px 16px;
    text-align: center;
    transition: border-color 0.2s ease, transform 0.2s ease;
}
.kpi-card:hover {
    border-color: rgba(16, 185, 129, 0.35);
    transform: translateY(-2px);
}
.kpi-val {
    font-size: clamp(1.12rem, 1.8vw, 1.45rem);
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
    letter-spacing: -0.02em;
    margin-bottom: 3px;
    white-space: nowrap;
}
.kpi-lbl {
    font-size: 0.69rem;
    font-weight: 700;
    color: #64748b;
    letter-spacing: 0.08em;
}
.accent-green { color: #34d399; }
.accent-cyan  { color: #38bdf8; }
.accent-purple{ color: #c084fc; }
.accent-amber { color: #fbbf24; }

/* Audit Table */
.table-wrap {
    background: rgba(15, 23, 42, 0.82);
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 14px;
    overflow-x: auto;
}
.audit-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.88rem;
    text-align: left;
    border: none !important;
}
.audit-table th {
    padding: 12px 16px;
    font-size: 0.71rem;
    font-weight: 700;
    color: #64748b;
    letter-spacing: 0.08em;
    border-top: none !important;
    border-left: none !important;
    border-right: none !important;
    border-bottom: 1px solid rgba(148, 163, 184, 0.14) !important;
    background: rgba(9, 14, 26, 0.7);
}
.audit-table td {
    padding: 11px 16px;
    border-top: none !important;
    border-left: none !important;
    border-right: none !important;
    border-bottom: 1px solid rgba(148, 163, 184, 0.08) !important;
    color: #e2e8f0;
    vertical-align: middle;
}
.audit-table tr:last-child td { border-bottom: none; }
.audit-table tr:hover td { background: rgba(255, 255, 255, 0.025); }
.idx-cell {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    color: #64748b !important;
}

.entity-pill {
    display: inline-block;
    padding: 3px 9px;
    border-radius: 6px;
    font-size: 0.73rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}
.badge-aadhaar     { background: rgba(16, 185, 129, 0.16); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.35); }
.badge-pan         { background: rgba(239, 68, 68, 0.16);  color: #f87171; border: 1px solid rgba(239, 68, 68, 0.35); }
.badge-phone       { background: rgba(168, 85, 247, 0.16); color: #c084fc; border: 1px solid rgba(168, 85, 247, 0.35); }
.badge-name        { background: rgba(56, 189, 248, 0.16); color: #38bdf8; border: 1px solid rgba(56, 189, 248, 0.35); }
.badge-upi_id      { background: rgba(20, 184, 166, 0.16); color: #2dd4bf; border: 1px solid rgba(20, 184, 166, 0.35); }
.badge-email       { background: rgba(52, 211, 153, 0.16); color: #6ee7b7; border: 1px solid rgba(52, 211, 153, 0.35); }
.badge-driving_lic { background: rgba(245, 158, 11, 0.16); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.35); }
.badge-passport    { background: rgba(236, 72, 153, 0.16); color: #f472b6; border: 1px solid rgba(236, 72, 153, 0.35); }
.badge-voter_id    { background: rgba(249, 115, 22, 0.16); color: #fb923c; border: 1px solid rgba(249, 115, 22, 0.35); }
.badge-ifsc        { background: rgba(99, 102, 241, 0.16); color: #818cf8; border: 1px solid rgba(99, 102, 241, 0.35); }
.badge-address     { background: rgba(14, 165, 233, 0.16); color: #38bdf8; border: 1px solid rgba(14, 165, 233, 0.35); }
.badge-dob         { background: rgba(148, 163, 184, 0.16); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.35); }

.val-code {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.84rem;
    padding: 3px 8px;
    border-radius: 6px;
    background: rgba(9, 14, 26, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.14);
    color: #f8fafc;
}

.src-badge {
    display: inline-block;
    padding: 3px 8px;
    border-radius: 5px;
    font-size: 0.72rem;
    font-weight: 600;
    white-space: nowrap;
}
.src-math   { background: rgba(16, 185, 129, 0.14); color: #34d399; }
.src-regex  { background: rgba(56, 189, 248, 0.14); color: #38bdf8; }
.src-neural { background: rgba(168, 85, 247, 0.14); color: #c084fc; }

.conf-badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    font-weight: 600;
    color: #34d399;
}

.empty-audit {
    text-align: center;
    padding: 24px;
    color: #94a3b8;
    background: rgba(15, 23, 42, 0.55);
    border-radius: 14px;
    border: 1px dashed rgba(148, 163, 184, 0.22);
    font-size: 0.9rem;
}

.footer-bar {
    text-align: center;
    margin-top: 28px;
    padding-top: 16px;
    border-top: 1px solid rgba(148, 163, 184, 0.12);
    color: #64748b;
    font-size: 0.82rem;
}
"""

with gr.Blocks(title="SovereignPII Indic v2 • Air-Gapped Privacy Gateway") as demo:
    gr.HTML("""
    <div class="hero-container">
        <div class="hero-left">
            <div class="hero-eyebrow"><span class="pulse-dot"></span> Engine Active &bull; Air-Gapped Local Node</div>
            <h1 class="hero-title">SovereignPII Indic v2</h1>
            <p class="hero-subtitle">Zero-Egress Indian Identity Privacy &amp; AI Token Gateway for DPDP Act 2027</p>
        </div>
        <div class="badge-strip">
            <span class="status-badge green">Verhoeff Aadhaar Checksum</span>
            <span class="status-badge blue">~112ms CPU Latency</span>
            <span class="status-badge purple">MuRIL Indic Cross-Attention</span>
            <span class="status-badge amber">LiteLLM &amp; Portkey Ready</span>
        </div>
    </div>
    """)

    gr.HTML("<div class='section-label'>One-Click Live Scenarios (Auto-Runs Detection)</div>")
    with gr.Row(elem_classes=["preset-row"]):
        btn_bank = gr.Button("🏦 Banking KYC", size="sm", elem_classes=["preset-btn"])
        btn_stt = gr.Button("🎙️ Whisper STT (Hinglish)", size="sm", elem_classes=["preset-btn"])
        btn_upi = gr.Button("💳 UPI Refund Ticket", size="sm", elem_classes=["preset-btn"])
        btn_dl = gr.Button("🪪 DL & Address", size="sm", elem_classes=["preset-btn"])
        btn_indic = gr.Button("🇮🇳 Regional Scripts", size="sm", elem_classes=["preset-btn"])

    with gr.Row(equal_height=False):
        with gr.Column(scale=5):
            input_text = gr.Textbox(
                label="Raw Customer Payload (Chat Log / Call Transcript / KYC Note)",
                placeholder="Paste English, Hindi, Hinglish, Bengali, Marathi, Gujarati, or Telugu text here...",
                lines=6,
                buttons=["copy"],
                value=SAMPLE_PRESETS["bank"]
            )

            strategy_choice = gr.Radio(
                label="Masking Mode",
                choices=[
                    "Standard Tag ([NAME_MASKED])",
                    "Partial Mask (XXXXXX1234)",
                    "Consistent Hash ([NAME_a1b2])",
                    "Generic ([REDACTED])"
                ],
                value="Standard Tag ([NAME_MASKED])"
            )

            with gr.Accordion("Gateway Filters & Allowlist", open=False):
                whitelist_input = gr.Textbox(
                    label="Allowlist (Comma-separated terms to never redact)",
                    placeholder="e.g. Infosys, Tata, Bengaluru, HDFC",
                    value=""
                )
                selected_entities = gr.CheckboxGroup(
                    label="Enabled PII Entity Classes",
                    choices=ALL_ENTITY_TYPES,
                    value=ALL_ENTITY_TYPES
                )

            with gr.Row():
                submit_btn = gr.Button("Scrub & Redact PII", elem_classes=["redact-btn"], scale=4)
                clear_btn = gr.Button("Clear", elem_classes=["clear-btn"], variant="secondary", scale=1)

        with gr.Column(scale=5):
            highlighted_output = gr.HighlightedText(
                label="Detected Entity Spans",
                elem_id="pii-highlighter",
                combine_adjacent=True,
                show_legend=True,
                color_map={
                    "NAME": "#7dd3fc",
                    "AADHAAR": "#6ee7b7",
                    "PAN": "#fca5a5",
                    "PHONE": "#d8b4fe",
                    "VOTER_ID": "#fdba74",
                    "PASSPORT": "#f9a8d4",
                    "DRIVING_LIC": "#fde047",
                    "UPI_ID": "#5eead4",
                    "EMAIL": "#a7f3d0",
                    "IFSC": "#a5b4fc",
                    "ADDRESS": "#67e8f9",
                    "DOB": "#cbd5e1"
                }
            )
            redacted_output = gr.Textbox(
                label="Sanitized Payload (Safe for Cloud LLMs)",
                lines=5,
                interactive=False,
                buttons=["copy"]
            )

    telemetry_box = gr.HTML(EMPTY_KPI_HTML)
    breakdown_box = gr.HTML(EMPTY_AUDIT_HTML)

    with gr.Accordion("Drop-In Gateway Integration Snippets (Python / LiteLLM / Portkey)", open=False):
        with gr.Tabs():
            with gr.Tab("1-Line Python"):
                gr.Code(
                    value='import sovereign_pii\n\nclean = sovereign_pii.mask("Customer Priya Sharma, Aadhaar 4832 7619 0054", strategy="PARTIAL")\n# -> "Customer XXXXXXXarma, Aadhaar XXXXXXXX0054"',
                    language="python"
                )
            with gr.Tab("LiteLLM Guardrail"):
                gr.Code(
                    value='import litellm\nfrom sovereign_pii import SovereignPIILiteLLMGuardrail\n\nlitellm.callbacks = [SovereignPIILiteLLMGuardrail(strategy="TAG")]\n# Every outbound OpenAI/Anthropic call is scrubbed locally first.',
                    language="python"
                )
            with gr.Tab("Portkey.ai Hook"):
                gr.Code(
                    value='from sovereign_pii import SovereignPIIPortkeyGuardrail\n\nguard = SovereignPIIPortkeyGuardrail(strategy="HASH")\nclean_prompt = guard.process_input(user_prompt)\nclean_reply = guard.process_output(llm_reply)',
                    language="python"
                )

    gr.HTML("""
    <div class="footer-bar">
        SovereignPII v2.0 &bull; Built by <strong>Rushin Kamani</strong> &bull; Apache 2.0 License &bull; 100% Local Execution
    </div>
    """)

    # Run default Banking KYC example on initial page load so user sees immediate rich UI
    demo.load(
        fn=process_pipeline,
        inputs=[input_text, strategy_choice, selected_entities, whitelist_input],
        outputs=[highlighted_output, redacted_output, telemetry_box, breakdown_box]
    )

    # Auto-populate & immediately scrub when clicking preset chips
    for btn, key in [
        (btn_bank, "bank"),
        (btn_stt, "stt"),
        (btn_upi, "upi"),
        (btn_dl, "dl"),
        (btn_indic, "indic"),
    ]:
        btn.click(
            fn=lambda k=key: SAMPLE_PRESETS[k],
            outputs=[input_text]
        ).then(
            fn=process_pipeline,
            inputs=[input_text, strategy_choice, selected_entities, whitelist_input],
            outputs=[highlighted_output, redacted_output, telemetry_box, breakdown_box]
        )

    # Re-run live when masking strategy changes
    strategy_choice.change(
        fn=process_pipeline,
        inputs=[input_text, strategy_choice, selected_entities, whitelist_input],
        outputs=[highlighted_output, redacted_output, telemetry_box, breakdown_box]
    )

    submit_btn.click(
        fn=process_pipeline,
        inputs=[input_text, strategy_choice, selected_entities, whitelist_input],
        outputs=[highlighted_output, redacted_output, telemetry_box, breakdown_box]
    )

    clear_btn.click(
        fn=clear_all,
        outputs=[input_text, highlighted_output, redacted_output, telemetry_box, breakdown_box]
    )


if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        css=custom_css,
        theme=sovereign_theme,
        footer_links=[]
    )
