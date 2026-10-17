# Google Cloud Text-to-Speech (TTS) Setup Guide for Raj

This guide provides step-by-step instructions to create and configure a Google Cloud Text-to-Speech API key for generating real editorial audio samples and automated audio narration on IPO Bulletin.

---

## Step 1: Open Google Cloud Console
1. Navigate to [Google Cloud Console](https://console.cloud.google.com/).
2. Log in with your Google account.
3. Select your existing GCP project from the top dropdown, or click **New Project** (e.g. `ipobulletin-media`).

---

## Step 2: Enable the Text-to-Speech API
1. In the search bar at the top, type **Cloud Text-to-Speech API** (or go to **APIs & Services** > **Library**).
2. Click on **Cloud Text-to-Speech API** (identifier: `texttospeech.googleapis.com`).
3. Click the blue **Enable** button. (Wait ~10 seconds for provisioning).

---

## Step 3: Create an API Key (Fastest & Secure)
1. In the left navigation menu, go to **APIs & Services** > **Credentials**.
2. Click **+ CREATE CREDENTIALS** at the top of the page, then select **API key**.
3. A popup will show your new key (starts with `AIzaSy...`).
4. **Security Best Practice (API Restriction)**:
   - In the popup, click **Edit API key** (or click the key name in the list).
   - Under **API restrictions**, select **Restrict key**.
   - In the dropdown, check **Cloud Text-to-Speech API**.
   - Click **Save**.

*(Alternative: If using a Service Account JSON key, grant the role `Cloud Text-to-Speech User`, create a JSON key, and set `GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json`.)*

---

## Step 4: Configure the Key Locally
Open your local `.env` file in `ipobulletin-automation/` and add your key:
```env
GCP_TTS_KEY=AIzaSyYourActualKeyHere
```
> **Security Rule**: Raj types or pastes the key himself into `.env`. Never commit `.env` or keys to GitHub.

---

## Step 5: Test & Verify the Connection
Run the verification tool in PowerShell/terminal:
```powershell
python tools/verify_gcp_tts_setup.py
```
If configured correctly, the tool will query Google Cloud Text-to-Speech API and list available `en-IN` and `hi-IN` voices (including `en-IN-Chirp3-HD-Aoede` and `en-IN-Wavenet-A`).

---

## Free Tier & Cost Breakdown
- **Standard / WaveNet Voices**: **1,000,000 characters FREE** every month.
- **Chirp 3 HD Voices**: $0.000016 per character ($16.00 per 1 million characters).
  - An average 400-word IPO article is ~2,400 characters $\approx$ **$0.038 (₹3.20) per article**.
  - A 10-article pilot batch costs under **$0.40 (~₹34 total)**.
- The pipeline includes a strict monthly budget guard (`audio/tts_engine.py`) that halts synthesis if spending reaches configured limits.
