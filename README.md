# IPO Bulletin AI Content Engine 🚀

Fully autonomous AI pipeline that scans market sources, generates human-quality financial articles with analyst attributions and graphics, and auto-publishes directly to [ipobulletin.com](https://ipobulletin.com).

---

## ⚡ Quick Start (3 Steps)

### Step 1: Open PowerShell in this folder
Navigate to:
```powershell
cd "C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation"
```

### Step 2: Run Setup
Run the setup script:
```powershell
.\setup.ps1
```
Or if Python is already installed:
```powershell
python -m pip install -r requirements.txt
python setup_credentials.py
```
This will prompt you securely for:
1. **WordPress Username**: (Your admin login name)
2. **WordPress Application Password**: (Generated from WP-Admin -> Users -> Profile -> Application Passwords)
3. **Google Gemini API Key**: (Free from [aistudio.google.com](https://aistudio.google.com))

### Step 3: Run the Content Engine!
```powershell
python run_pipeline.py
```

---

## 🏗️ Architecture & Features

- **Multi-Source Research**: Scans Moneycontrol, Economic Times, LiveMint, Financial Express, and Google News RSS feeds.
- **Smart Deduplication**: SQLite database (`data/published.db`) ensures no story is ever duplicated.
- **AI Journalist Core**: Gemini 2.0 Flash (with Claude fallback) crafts structured articles with:
  - Analyst quotes & platform attributions
  - Tables of IPO dates, price bands, and issue size
  - Bull & Bear investment arguments
  - Mandatory SEBI compliance disclaimers
- **Visual Branding**: Auto-generates branded 1200x630 OpenGraph graphic cards and uploads them as WordPress featured images.
- **Automated Publishing**: Directly pushes posts to WordPress categories and tags via the WordPress REST API.

---

## ⏰ Automated Scheduling (Windows Task Scheduler)

To run the pipeline automatically every 2 hours:
1. Open Windows **Task Scheduler** (`taskschd.msc`).
2. Click **Create Basic Task** -> Name: `IPOBulletin_Automation`.
3. Trigger: **Daily** -> Recur every 1 days -> Repeat task every **2 hours**.
4. Action: **Start a program**:
   - Program/script: `python`
   - Add arguments: `run_pipeline.py`
   - Start in: `C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation`
