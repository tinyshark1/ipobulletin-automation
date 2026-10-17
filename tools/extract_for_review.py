import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOR_REVIEW = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"

THEME_FILES = [
    ("feat/theme4-v2-mockups", "h-a-exchange/antigravity-notes/theme4/v2/RESEARCH.md", "theme4-v2-RESEARCH.md"),
    ("feat/theme4-v2-mockups", "h-a-exchange/antigravity-notes/theme4/v2/style1.html", "theme4-v2-style1.html"),
    ("feat/theme4-v2-mockups", "h-a-exchange/antigravity-notes/theme4/v2/style2.html", "theme4-v2-style2.html"),
    ("feat/theme4-v2-mockups", "h-a-exchange/antigravity-notes/theme4/v2/style3.html", "theme4-v2-style3.html"),
    ("feat/theme4-v2-mockups", "h-a-exchange/antigravity-notes/theme4/v2/shots/style1_desktop_1366.png", "theme4-style1-desktop-1366.png"),
    ("feat/theme4-v2-mockups", "h-a-exchange/antigravity-notes/theme4/v2/shots/style1_mobile_390.png", "theme4-style1-mobile-390.png"),
    ("feat/theme4-v2-mockups", "h-a-exchange/antigravity-notes/theme4/v2/shots/style2_desktop_1366.png", "theme4-style2-desktop-1366.png"),
    ("feat/theme4-v2-mockups", "h-a-exchange/antigravity-notes/theme4/v2/shots/style2_mobile_390.png", "theme4-style2-mobile-390.png"),
    ("feat/theme4-v2-mockups", "h-a-exchange/antigravity-notes/theme4/v2/shots/style3_desktop_1366.png", "theme4-style3-desktop-1366.png"),
    ("feat/theme4-v2-mockups", "h-a-exchange/antigravity-notes/theme4/v2/shots/style3_mobile_390.png", "theme4-style3-mobile-390.png"),
]

AUDIO_FILES = [
    ("ag/audio", "h-a-exchange/antigravity-notes/audio/index.html", "audio-workbench-index.html"),
    ("ag/audio", "h-a-exchange/antigravity-notes/audio/sample_1_chirp3_hd.mp3", "audio-sample-1-chirp3-hd.mp3"),
    ("ag/audio", "h-a-exchange/antigravity-notes/audio/sample_2_wavenet.mp3", "audio-sample-2-wavenet.mp3"),
    ("ag/audio", "h-a-exchange/antigravity-notes/audio/sample_3_gemini_tts.mp3", "audio-sample-3-gemini-tts.mp3"),
    ("ag/audio", "h-a-exchange/antigravity-notes/audio/sample_4_hindi_chirp.mp3", "audio-sample-4-hindi-chirp.mp3"),
]

def main():
    FOR_REVIEW.mkdir(parents=True, exist_ok=True)
    
    all_items = THEME_FILES + AUDIO_FILES
    for branch, src_path, dest_name in all_items:
        dest_file = FOR_REVIEW / dest_name
        cmd = ["git", "show", f"{branch}:{src_path}"]
        res = subprocess.run(cmd, cwd=str(ROOT), capture_output=True)
        if res.returncode == 0:
            dest_file.write_bytes(res.stdout)
            print(f"[OK] Extracted {dest_name} ({len(res.stdout):,} bytes)")
        else:
            print(f"[ERROR] Failed {branch}:{src_path} -> {res.stderr.decode('utf-8', errors='replace')}")

    # Generate INDEX.md
    index_md = [
        "# Lane 2 Deliverables: Review Index for Claude & Raj",
        "**Location**: `h-a-exchange/antigravity-notes/for-review/`  ",
        "**Generated for**: Raj & Claude Review (Unmerged Lane 2 Artifacts)  ",
        "",
        "---",
        "## 1. WordPress Plugin Releases",
        "- `ipob-hubs-1.3.8.zip`: Entity Hubs plugin with strong 404 targets, kept author page, kept real SME hubs, and live `/ipo/` archive table.",
        "- `IPOB_HUBS_1.3.8_NOTE.md`: 5-line release verification note for Claude prior to upload.",
        "- `ipobulletin-v3.9.3.zip`: Theme 3.9.3 package.",
        "- `THEME_3.9.3_REVIEW_NOTE.md`: Theme 3.9.3 review notes.",
        "",
        "---",
        "## 2. Theme 4.0 v2: 3 Light Styles & Responsive Mockups (PR #125)",
        "Competitor research, typography choices, and interactive HTML mockups across 3 distinct aesthetic directions:",
        "- **Research Document**: [`theme4-v2-RESEARCH.md`](./theme4-v2-RESEARCH.md) (Fintech typography, contrast ratios, density)",
        "",
        "### Interactive HTML Prototypes:",
        "- [`theme4-v2-style1.html`](./theme4-v2-style1.html): **Style 1 — Institutional Terminal** (Clean slate/indigo, high density, tabular numbers)",
        "- [`theme4-v2-style2.html`](./theme4-v2-style2.html): **Style 2 — Modern Fintech Editorial** (Warm paper tint, Fraunces serif editorial titles, crisp badges)",
        "- [`theme4-v2-style3.html`](./theme4-v2-style3.html): **Style 3 — High-Clarity Retail Utility** (Zero-distraction whitespace, emerald accents, instant glanceability)",
        "",
        "### Responsive Screenshots (Desktop 1366x768 & Mobile 390x844):",
        "- **Style 1**: [Desktop 1366](./theme4-style1-desktop-1366.png) | [Mobile 390](./theme4-style1-mobile-390.png)",
        "- **Style 2**: [Desktop 1366](./theme4-style2-desktop-1366.png) | [Mobile 390](./theme4-style2-mobile-390.png)",
        "- **Style 3**: [Desktop 1366](./theme4-style3-desktop-1366.png) | [Mobile 390](./theme4-style3-mobile-390.png)",
        "",
        "---",
        "## 3. Lane 2 Audio Pilot: Voice Workbench & MP3 Samples (PR #128)",
        "Cost-controlled audio briefing engine with budget cap ($0.0028/article, Chirp 3 HD):",
        "- **Audio Workbench UI**: [`audio-workbench-index.html`](./audio-workbench-index.html) (Interactive browser player with speed controls, progress scrubber, and voice switcher)",
        "",
        "### Audio MP3 Samples:",
        "- [`audio-sample-1-chirp3-hd.mp3`](./audio-sample-1-chirp3-hd.mp3): **Chirp 3 HD (English)** — Recommended flagship voice (deep natural cadence, professional Indian English finance tone)",
        "- [`audio-sample-2-wavenet.mp3`](./audio-sample-2-wavenet.mp3): **WaveNet Standard (English)** — Baseline comparative voice",
        "- [`audio-sample-3-gemini-tts.mp3`](./audio-sample-3-gemini-tts.mp3): **Gemini Multimodal Voice** — Conversational finance tone",
        "- [`audio-sample-4-hindi-chirp.mp3`](./audio-sample-4-hindi-chirp.mp3): **Chirp 3 HD (Hindi/Hinglish)** — Pilot regional audio briefing",
        ""
    ]
    index_file = FOR_REVIEW / "INDEX.md"
    index_file.write_text("\n".join(index_md), encoding="utf-8")
    print(f"[OK] Created {index_file}")

if __name__ == "__main__":
    main()
