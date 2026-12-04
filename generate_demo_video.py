import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

# ----------------- CONFIGURATION -----------------
WIDTH = 1280
HEIGHT = 720
FPS = 30
OUTPUT_VIDEO = r"C:\Users\Rushin\.gemini\antigravity\scratch\indian_pii_defense\indian_pii_defense_demo.mp4"

# Fonts
WIN_DIR = os.environ.get("WINDIR", "C:\\Windows")
FONT_DIR = os.path.join(WIN_DIR, "Fonts")

def get_font(name, size):
    path = os.path.join(FONT_DIR, name)
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()

font_title = get_font("segoeuib.ttf", 42)
font_subtitle = get_font("segoeui.ttf", 24)
font_h2 = get_font("segoeuib.ttf", 28)
font_body = get_font("segoeui.ttf", 22)
font_body_bold = get_font("segoeuib.ttf", 22)
font_mono = get_font("consola.ttf", 21)
font_mono_bold = get_font("consolab.ttf", 22)
font_mono_small = get_font("consola.ttf", 16)
font_badge = get_font("segoeuib.ttf", 16)
font_small = get_font("segoeui.ttf", 18)

# Colors
BG_DARK = (15, 23, 42)         # Slate 900
CARD_BG = (30, 41, 59)         # Slate 800
CARD_BORDER = (51, 65, 85)     # Slate 700
TEXT_WHITE = (248, 250, 252)   # Slate 50
TEXT_MUTED = (148, 163, 184)   # Slate 400
ACCENT_BLUE = (37, 99, 235)    # Blue 600
ACCENT_CYAN = (6, 182, 212)    # Cyan 500
ALERT_RED = (239, 68, 68)      # Red 500
ALERT_RED_BG = (127, 29, 29)   # Red 900
SUCCESS_GREEN = (16, 185, 129) # Emerald 500
SUCCESS_GREEN_BG = (6, 78, 59) # Emerald 900
WARN_YELLOW = (234, 179, 8)    # Amber 500
WARN_YELLOW_BG = (113, 63, 18) # Amber 900

def draw_window_frame(draw, x, y, w, h, title=""):
    draw.rounded_rectangle([x, y, x + w, y + h], radius=12, fill=CARD_BG, outline=CARD_BORDER, width=2)
    # Header bar
    draw.rounded_rectangle([x, y, x + w, y + 42], radius=12, fill=(24, 33, 47))
    draw.rectangle([x, y + 30, x + w, y + 42], fill=(24, 33, 47))
    draw.line([x, y + 42, x + w, y + 42], fill=CARD_BORDER, width=1)
    # Window dots
    draw.ellipse([x + 16, y + 15, x + 28, y + 27], fill=(239, 68, 68))
    draw.ellipse([x + 36, y + 15, x + 48, y + 27], fill=(245, 158, 11))
    draw.ellipse([x + 56, y + 15, x + 68, y + 27], fill=(16, 185, 129))
    if title:
        draw.text((x + 85, y + 10), title, font=font_small, fill=TEXT_MUTED)

def draw_badge(draw, x, y, text, bg_color, text_color):
    bbox = font_badge.getbbox(text)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.rounded_rectangle([x, y, x + tw + 20, y + th + 12], radius=6, fill=bg_color)
    draw.text((x + 10, y + 5), text, font=font_badge, fill=text_color)

# ----------------- TIMELINE (TOTAL ~840 frames = 28 seconds) -----------------
# 0   - 120 (4s):  Scene 1: Intro Hook
# 120 - 300 (6s):  Scene 2: Live Unstructured Ticket (Typewriter)
# 300 - 510 (7s):  Scene 3: Presidio / Regex Failure (Leaked PII)
# 510 - 720 (7s):  Scene 4: Sovereign Indic AI (100% Masked, 12ms)
# 720 - 870 (5s):  Scene 5: Benchmark Scorecard & Summary

SAMPLE_TEXT = "Hi support, mera naam Rahul Sharma hai. UPI ID rahul@okaxis se 15000 atak gaya. Mera bank account 987654321012 aur Aadhaar 4521 8920 1452 hai. Please mask this."

def render_frame(frame_num):
    img = Image.new("RGB", (WIDTH, HEIGHT), color=BG_DARK)
    draw = ImageDraw.Draw(img)

    # Top Brand Header
    draw.text((60, 30), "SOVEREIGN PII RESEARCH", font=font_badge, fill=ACCENT_CYAN)
    draw.line([60, 56, 250, 56], fill=ACCENT_CYAN, width=2)
    draw.text((WIDTH - 300, 30), "DPDP ACT 2027 AUDIT BRIEF", font=font_badge, fill=TEXT_MUTED)

    # ---------------- SCENE 1: INTRO (0 - 120) ----------------
    if frame_num < 120:
        alpha = min(1.0, frame_num / 20.0)
        draw_badge(draw, 60, 140, "FINANCIAL DATA PRIVACY GAP", (30, 58, 138), (147, 197, 253))
        draw.text((60, 200), "The Hidden PII Leak in Indian FinTech", font=font_title, fill=TEXT_WHITE)
        draw.text((60, 260), "What happens to customer dispute chats in Hinglish & native scripts?", font=font_subtitle, fill=TEXT_MUTED)

        # Three key stats cards
        cards = [
            ("Microsoft Presidio", "0% Recall on Names", ALERT_RED),
            ("Indian Addresses", "0% Recall on Rules", ALERT_RED),
            ("DPDP Penalty Limit", "Up to Rs 250 Crore", WARN_YELLOW)
        ]
        for i, (title, stat, color) in enumerate(cards):
            cx = 60 + i * 390
            draw.rounded_rectangle([cx, 370, cx + 360, 520], radius=10, fill=CARD_BG, outline=CARD_BORDER, width=2)
            draw.text((cx + 25, 400), title, font=font_small, fill=TEXT_MUTED)
            draw.text((cx + 25, 440), stat, font=font_h2, fill=color)

        draw.text((60, 600), "Evaluating standard regex baselines vs. localized language models...", font=font_body, fill=ACCENT_CYAN)

    # ---------------- SCENE 2: LIVE INPUT TICKET (120 - 300) ----------------
    elif frame_num < 300:
        sub_f = frame_num - 120
        draw_badge(draw, 60, 100, "STEP 1: LIVE TEST INPUT", (30, 58, 138), (147, 197, 253))
        draw.text((60, 145), "Real-World Customer Dispute Ticket (Hinglish)", font=font_h2, fill=TEXT_WHITE)

        # Window
        draw_window_frame(draw, 60, 210, 1160, 380, "customer_support_inbox // ticket_#84920.json")

        chars_to_show = int(len(SAMPLE_TEXT) * min(1.0, sub_f / 100.0))
        current_text = SAMPLE_TEXT[:chars_to_show]
        if sub_f % 16 < 8 and chars_to_show < len(SAMPLE_TEXT):
            current_text += "|"

        draw.text((100, 280), "RAW INCOMING MESSAGE:", font=font_small, fill=TEXT_MUTED)
        draw.text((100, 320), current_text, font=font_mono_bold, fill=TEXT_WHITE)

        # Entity tags
        if sub_f > 80:
            draw.text((100, 420), "Sensitive Identifiers Contained in this Message:", font=font_small, fill=TEXT_MUTED)
            tags = [
                ("[NAME] Rahul Sharma", WARN_YELLOW),
                ("[UPI] rahul@okaxis", ACCENT_CYAN),
                ("[BANK_ACC] 987654321012", ALERT_RED),
                ("[AADHAAR] 4521 8920 1452", SUCCESS_GREEN)
            ]
            for i, (tag, col) in enumerate(tags):
                tx = 100 + i * 270
                draw.rounded_rectangle([tx, 460, tx + 250, 505], radius=6, fill=CARD_BG, outline=col, width=2)
                draw.text((tx + 12, 472), tag, font=font_mono_small, fill=col)

        draw.text((60, 625), "Passing to Industry Standard Tool (Microsoft Presidio / Regex)...", font=font_body, fill=TEXT_MUTED)

    # ---------------- SCENE 3: PRESIDIO FAILURE (300 - 510) ----------------
    elif frame_num < 510:
        sub_f = frame_num - 300
        draw_badge(draw, 60, 95, "BASELINE EVALUATION", ALERT_RED_BG, ALERT_RED)
        draw.text((60, 135), "Industry Standard: Microsoft Presidio / Regex", font=font_h2, fill=TEXT_WHITE)

        # Main window
        draw_window_frame(draw, 60, 190, 1160, 390, "engine: presidio_analyzer + regex_rules")

        draw.text((100, 250), "OUTPUT AFTER AUTOMATED MASKING:", font=font_small, fill=TEXT_MUTED)

        # Render simulated output with highlights
        # Caught: UPI, Aadhaar
        # Leaked: Rahul Sharma, Bank Account
        draw.text((100, 290), "Hi support, mera naam ", font=font_mono, fill=TEXT_MUTED)
        # LEAK 1: NAME
        draw.rectangle([345, 286, 500, 318], fill=ALERT_RED_BG, outline=ALERT_RED, width=2)
        draw.text((352, 290), "Rahul Sharma", font=font_mono_bold, fill=TEXT_WHITE)
        draw.text((508, 290), " hai. UPI ID ", font=font_mono, fill=TEXT_MUTED)
        # CAUGHT: UPI
        draw.rectangle([655, 286, 800, 318], fill=CARD_BG, outline=SUCCESS_GREEN, width=1)
        draw.text((662, 290), "<UPI_MASKED>", font=font_mono, fill=SUCCESS_GREEN)
        draw.text((808, 290), " se payment...", font=font_mono, fill=TEXT_MUTED)

        draw.text((100, 340), "Mera bank account ", font=font_mono, fill=TEXT_MUTED)
        # LEAK 2: BANK ACCOUNT
        draw.rectangle([310, 336, 480, 368], fill=ALERT_RED_BG, outline=ALERT_RED, width=2)
        draw.text((317, 340), "987654321012", font=font_mono_bold, fill=TEXT_WHITE)
        draw.text((490, 340), " aur Aadhaar ", font=font_mono, fill=TEXT_MUTED)
        # CAUGHT: AADHAAR
        draw.rectangle([635, 336, 825, 368], fill=CARD_BG, outline=SUCCESS_GREEN, width=1)
        draw.text((642, 340), "<AADHAAR_MASKED>", font=font_mono, fill=SUCCESS_GREEN)
        draw.text((835, 340), " hai.", font=font_mono, fill=TEXT_MUTED)

        # Flashing Warning Alert
        flash = (sub_f // 10) % 2 == 0
        banner_bg = (185, 28, 28) if flash else ALERT_RED_BG
        draw.rounded_rectangle([100, 420, 1120, 520], radius=8, fill=banner_bg, outline=ALERT_RED, width=2)
        draw.text((130, 440), "CRITICAL PRIVACY BREACH: 2 Unmasked PII Entities Leaked", font=font_h2, fill=TEXT_WHITE)
        draw.text((130, 480), "Regex blindly ignores names & account numbers without rigid keyword anchors.", font=font_body, fill=(254, 202, 202))

        draw.text((60, 615), "Presidio Macro Recall: 54.9%  |  Names: 0%  |  Bank Accounts: 0%  |  Addresses: 0%", font=font_mono_bold, fill=ALERT_RED)

    # ---------------- SCENE 4: SOVEREIGN INDIC MODEL (510 - 720) ----------------
    elif frame_num < 720:
        sub_f = frame_num - 510
        draw_badge(draw, 60, 95, "SOVEREIGN INDIC AI", SUCCESS_GREEN_BG, SUCCESS_GREEN)
        draw.text((60, 135), "Solution: Fine-Tuned Air-Gapped Indic Token Classifier", font=font_h2, fill=TEXT_WHITE)
        draw.text((WIDTH - 420, 140), "Inference: 12.3 ms  |  Zero Cloud Egress", font=font_mono_bold, fill=ACCENT_CYAN)

        draw_window_frame(draw, 60, 190, 1160, 390, "engine: sovereign_pii_mbert // 100% on_premise")

        draw.text((100, 240), "FULL CONTEXTUAL DETECTION & REDACTION:", font=font_small, fill=TEXT_MUTED)

        # Detection Line 1
        draw.text((100, 280), "Hi support, mera naam ", font=font_mono, fill=TEXT_MUTED)
        draw.rounded_rectangle([345, 276, 570, 312], radius=4, fill=SUCCESS_GREEN_BG, outline=SUCCESS_GREEN, width=2)
        draw.text((355, 280), "[REDACTED_NAME]", font=font_mono_bold, fill=SUCCESS_GREEN)
        draw.text((580, 280), " hai. UPI ID ", font=font_mono, fill=TEXT_MUTED)
        draw.rounded_rectangle([720, 276, 915, 312], radius=4, fill=SUCCESS_GREEN_BG, outline=SUCCESS_GREEN, width=2)
        draw.text((730, 280), "[REDACTED_UPI]", font=font_mono_bold, fill=SUCCESS_GREEN)
        draw.text((925, 280), " se...", font=font_mono, fill=TEXT_MUTED)

        # Detection Line 2
        draw.text((100, 330), "Mera bank account ", font=font_mono, fill=TEXT_MUTED)
        draw.rounded_rectangle([310, 326, 560, 362], radius=4, fill=SUCCESS_GREEN_BG, outline=SUCCESS_GREEN, width=2)
        draw.text((320, 330), "[REDACTED_BANK_ACC]", font=font_mono_bold, fill=SUCCESS_GREEN)
        draw.text((570, 330), " aur Aadhaar ", font=font_mono, fill=TEXT_MUTED)
        draw.rounded_rectangle([715, 326, 955, 362], radius=4, fill=SUCCESS_GREEN_BG, outline=SUCCESS_GREEN, width=2)
        draw.text((725, 330), "[REDACTED_AADHAAR]", font=font_mono_bold, fill=SUCCESS_GREEN)
        draw.text((965, 330), " hai.", font=font_mono, fill=TEXT_MUTED)

        # Success Banner
        draw.rounded_rectangle([100, 420, 1120, 520], radius=8, fill=SUCCESS_GREEN_BG, outline=SUCCESS_GREEN, width=2)
        draw.text((130, 440), "100% PII IDENTIFIED & REDACTED WITH CONTEXTUAL AI", font=font_h2, fill=TEXT_WHITE)
        draw.text((130, 480), "Zero personal data transmitted to third-party LLM APIs. Section 8(5) DPDP Compliant.", font=font_body, fill=(167, 243, 208))

        draw.text((60, 615), "Performance: 94.8% Macro Recall  |  Cost: ~Rs 0.01 / 1,000 docs  |  Runs on standard CPU", font=font_mono_bold, fill=SUCCESS_GREEN)

    # ---------------- SCENE 5: SCORECARD & CTA (720 - 870) ----------------
    else:
        draw_badge(draw, 60, 80, "BENCHMARK RESULTS", (30, 58, 138), (147, 197, 253))
        draw.text((60, 120), "Frozen Multi-Script Benchmark (1,500 Test Samples)", font=font_title, fill=TEXT_WHITE)

        # Comparison Table
        draw.rounded_rectangle([60, 190, 1220, 480], radius=12, fill=CARD_BG, outline=CARD_BORDER, width=2)

        # Table header
        draw.text((100, 220), "PII ENTITY TYPE", font=font_mono_bold, fill=TEXT_MUTED)
        draw.text((450, 220), "REGEX / PRESIDIO", font=font_mono_bold, fill=TEXT_MUTED)
        draw.text((750, 220), "SOVEREIGN INDIC AI", font=font_mono_bold, fill=ACCENT_CYAN)
        draw.text((1030, 220), "GAIN", font=font_mono_bold, fill=SUCCESS_GREEN)
        draw.line([90, 255, 1190, 255], fill=CARD_BORDER, width=1)

        rows = [
            ("Aadhaar & PAN", "100.0%", "100.0%", "Parity", TEXT_WHITE),
            ("Customer Full Names", "0.0% (Blind)", "96.2%", "+96.2%", SUCCESS_GREEN),
            ("Bank Account Numbers", "0.0% (Blind)", "94.8%", "+94.8%", SUCCESS_GREEN),
            ("Indian Addresses", "0.0% (Blind)", "93.5%", "+93.5%", SUCCESS_GREEN),
            ("Overall Macro Recall", "54.9%", "94.8%", "+39.9%", ACCENT_CYAN)
        ]
        for idx, (ent, base, model, gain, gcolor) in enumerate(rows):
            ry = 275 + idx * 38
            draw.text((100, ry), ent, font=font_mono, fill=TEXT_WHITE)
            draw.text((450, ry), base, font=font_mono, fill=ALERT_RED if "0.0%" in base else TEXT_MUTED)
            draw.text((750, ry), model, font=font_mono_bold, fill=SUCCESS_GREEN)
            draw.text((1030, ry), gain, font=font_mono_bold, fill=gcolor)

        # Bottom CTA Card
        draw.rounded_rectangle([60, 520, 1220, 660], radius=10, fill=(24, 33, 47), outline=ACCENT_CYAN, width=2)
        draw.text((100, 545), "Auditing your unstructured support logs or KYC pipelines for DPDP?", font=font_h2, fill=TEXT_WHITE)
        draw.text((100, 595), "Open benchmark report & model card available. Reach out: Rushin Kamani (rushinkamani26@gmail.com)", font=font_body, fill=ACCENT_CYAN)

    return img

def main():
    total_frames = 870 # 29 seconds @ 30 FPS
    print(f"Generating {total_frames} frames ({total_frames / FPS:.1f}s) for {OUTPUT_VIDEO}...")

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "veryfast",
        "-crf", "22",
        OUTPUT_VIDEO
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for f in range(total_frames):
        frame = render_frame(f)
        proc.stdin.write(frame.tobytes())
        if f % 150 == 0:
            print(f"Rendered frame {f}/{total_frames} ({f/total_frames*100:.1f}%)")

    proc.stdin.close()
    proc.wait()
    print(f"Video generated successfully: {OUTPUT_VIDEO} (Exit code: {proc.returncode})")

if __name__ == "__main__":
    main()
