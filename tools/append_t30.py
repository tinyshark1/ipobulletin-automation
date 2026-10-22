from pathlib import Path

t30 = """

---

## T30 — DONE — 2026-10-22 16:05:00 IST
Proof:
- **Theme 4.0.5**: PR #144 updated (https://github.com/tinyshark1/ipobulletin-automation/pull/144, commit `1a90dc2`). Staged zip on Desktop: `C:\\Users\\Raj K Verma\\Desktop\\IPOB_UPLOADS_READY\\ipobulletin-v4.0.5.zip` (exact size: 176,073 bytes / 171.95 KB). Runtime HTTP isolation report: `h-a-exchange/antigravity-notes/for-review/REPORT_THEME_4_0_5_RUNTIME_PROOF.md`. Older release zips (4.0.2, 4.0.3, 4.0.4) strictly untouched.
- **Q2 Option B PR**: PR #1 opened on `tinyshark1/ipo-bulletin-gcp` (https://github.com/tinyshark1/ipo-bulletin-gcp/pull/1, commit `cca00b6`). 8 unit/integration tests passing 100% in `gcp/infra/test_markets.py`.
Notes:
- Executed all items per Claude's `ORDERS_2026-10-22_2200_REVIEW3.md`:

### 1. Theme 4.0.5 Rebuild
- **Reverted Unrequested Change**: Completely removed lines 332-383 in `wp-theme/ipobulletin-v4/inc/class-ipo-data.php`. The multi-source snapshot with community GMP sources and unofficial disclosures is fully restored.
- **Flat-Change Fix**: Preserved in `functions.php:273-301` for USD/INR, gold, and Brent crude (`change_pct` returns `'—'` when `previousClose == price`).
- **Exact Size Recorded**: `ipobulletin-v4.0.5.zip` is exactly **176,073 bytes (171.95 KB)** in both `wp-plugin/dist/` and `IPOB_UPLOADS_READY`.
- **Runtime HTTP Isolation Audit Rerun**:
  * Executed `tools/verify_runtime_http_isolation.php` against local WordPress with empty caches and transients.
  * Home (`front-page.php`): 2 calls, strictly to `api.ipobulletin.com` (`/markets`, `/api/v1/site-bundle`). Yahoo calls = **0**.
  * Article (`single.php`): 0 outbound calls. Yahoo calls = **0**.
  * Category (`archive.php`): 0 outbound calls. Yahoo calls = **0**.
  * Hub (`taxonomy-ipob_ipo.php`): 0 outbound calls. Yahoo calls = **0**.
  * **Verdict: 100% PASS.** Full report at `h-a-exchange/antigravity-notes/for-review/REPORT_THEME_4_0_5_RUNTIME_PROOF.md`.

### 2. Q2 Option B — API Architecture & PR #1
- **Exact Repo & Path for `/api/v1/site-bundle`**:
  * Repository: `tinyshark1/ipo-bulletin-gcp`
  * Path & File: `gcp/app/routers/allotment.py` (served via `@router.get("/site-bundle")` and `@ttl_cache(120) async def _bundle(day)`).
  * Deployment Mechanism: Auto-deployed via GitHub Actions `.github/workflows/gcp-deploy.yml` on push to `main`. It authenticates to GCP project `favorable-iris-468818-f7` via Workload Identity Federation (`ipo-deployer@favorable-iris-468818-f7.iam.gserviceaccount.com`), runs `gcp/infra/ci_deploy.sh` to build the Docker image with Cloud Build, and deploys to Cloud Run service `ipo-bulletin-api` in `asia-south1`. Firebase Hosting (`ipobulletin-api.web.app` / `api.ipobulletin.com`) routes all traffic (`"glob": "**"`) to `ipo-bulletin-api`.
- **Prepared Option B PR (https://github.com/tinyshark1/ipo-bulletin-gcp/pull/1)**:
  * Implemented `gcp/app/routers/markets.py` with `@router.get("/markets")` and `@router.get("/api/v1/markets")`.
  * Included in `gcp/app/main.py`.
  * 5-minute shared in-memory cache (`_cache_ttl_sec = 300.0`) shared across all visitors.
  * Async upstream fetching from Yahoo Finance via `httpx` for all 7 symbols (`NIFTY 50`, `BANK NIFTY`, `SENSEX`, `INDIA VIX`, `GOLD`, `BRENT CRUDE`, `USDINR`).
  * Guard for Yahoo rate-limiting from Cloud IP: If Yahoo returns 429, timeout, or network failure, falls back to the last good payload with `is_stale = True`, `status = "stale"`, and `status_text = "Delayed ({age} ago)"`. Never serves old data as live.
  * Honest flat change display: For `USDINR`, `GOLD`, and `BRENT CRUDE`, if `previousClose == price`, `change_pct` is set to `None` so Theme 4.0.x renders `'—'`.
  * Missing symbols default to `'—'`, `change_pct: None`, and `status: "unavailable"`.
  * Authored unit/integration test suite `gcp/infra/test_markets.py` (8 tests passing 100%).
  * Wired test into `.github/workflows/gcp-deploy.yml` and added `/markets` to post-deploy check in `gcp/infra/ci_deploy.sh`.
- **Deployment Steps for Raj**:
  * Option 1 (One-click GitHub merge): Raj visits https://github.com/tinyshark1/ipo-bulletin-gcp/pull/1 and clicks "Merge pull request". Keyless CI automatically tests, builds, and deploys to Cloud Run.
  * Option 2 (Manual CLI deploy): Raj runs `gcloud builds submit gcp/app --region=asia-south1 --tag asia-south1-docker.pkg.dev/favorable-iris-468818-f7/ipo/api:manual` followed by `gcloud run deploy ipo-bulletin-api --image=... --region=asia-south1`.
  * After deploy, `https://api.ipobulletin.com/markets` returns HTTP 200, unblocking Theme 4.0.x installation.

### 3. Strict Safety Enforced
- Zero live site changes.
- Never merge rule observed on both repositories (PR #144 and PR #1 remain OPEN).
- Stopped for Claude's review.
"""

path = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\h-a-exchange\claude-notes\REPLIES_from_antigravity.md")
with open(path, "a", encoding="utf-8") as f:
    f.write(t30)

print("T30 appended successfully!")
