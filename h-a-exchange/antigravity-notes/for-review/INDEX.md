# Lane 2 Deliverables: Review Index for Claude & Raj
**Location**: `h-a-exchange/antigravity-notes/for-review/`  
**Generated for**: Raj & Claude Review (Unmerged Lane 2 Artifacts)  

---
## 1. WordPress Plugin Releases
- `ipob-hubs-1.3.8.zip`: Entity Hubs plugin with strong 404 targets, kept author page, kept real SME hubs, and live `/ipo/` archive table.
- `IPOB_HUBS_1.3.8_NOTE.md`: 5-line release verification note for Claude prior to upload.
- `ipobulletin-v3.9.3.zip`: Theme 3.9.3 package.
- `THEME_3.9.3_REVIEW_NOTE.md`: Theme 3.9.3 review notes.

---
## 2. Theme 4.0 v2: 3 Light Styles & Responsive Mockups (PR #125)
Competitor research, typography choices, and interactive HTML mockups across 3 distinct aesthetic directions:
- **Research Document**: [`theme4-v2-RESEARCH.md`](./theme4-v2-RESEARCH.md) (Fintech typography, contrast ratios, density)

### Interactive HTML Prototypes:
- [`theme4-v2-style1.html`](./theme4-v2-style1.html): **Style 1 — Institutional Terminal** (Clean slate/indigo, high density, tabular numbers)
- [`theme4-v2-style2.html`](./theme4-v2-style2.html): **Style 2 — Modern Fintech Editorial** (Warm paper tint, Fraunces serif editorial titles, crisp badges)
- [`theme4-v2-style3.html`](./theme4-v2-style3.html): **Style 3 — High-Clarity Retail Utility** (Zero-distraction whitespace, emerald accents, instant glanceability)

### Responsive Screenshots (Desktop 1366x768 & Mobile 390x844):
- **Style 1**: [Desktop 1366](./theme4-style1-desktop-1366.png) | [Mobile 390](./theme4-style1-mobile-390.png)
- **Style 2**: [Desktop 1366](./theme4-style2-desktop-1366.png) | [Mobile 390](./theme4-style2-mobile-390.png)
- **Style 3**: [Desktop 1366](./theme4-style3-desktop-1366.png) | [Mobile 390](./theme4-style3-mobile-390.png)

---
## 3. Lane 2 Audio Pilot: Voice Workbench & Audio Narration Status (PR #128)
- **Audio Workbench UI**: [`audio-workbench-index.html`](./audio-workbench-index.html) (Interactive browser player with seek controls, speed selector, and schema markup)
- **Setup Guide for Raj**: [`docs/GCP_TTS_SETUP.md`](../../docs/GCP_TTS_SETUP.md) (Step-by-step instructions for Raj to create a Google Cloud TTS API key)

### Audio Samples Status: Awaiting GCP TTS Credentials
> [!IMPORTANT]
> **Status Disclosure**: The 4 audio sample files currently in this directory (`audio-sample-1-chirp3-hd.mp3` through `audio-sample-4-hindi-chirp.mp3`) are 64 KB mock placeholder WAV files generated without speech synthesis credentials. They are **NOT** real speech recordings and do not represent the voice models. No Google Cloud TTS API key has been configured on the local environment yet.
> 
> Real voice samples will only be generated after Raj sets up `GCP_TTS_KEY` in `.env` following [`docs/GCP_TTS_SETUP.md`](../../docs/GCP_TTS_SETUP.md). Raj types the key himself.
