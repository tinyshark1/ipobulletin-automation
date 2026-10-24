t29 = '''

---

## T29 — DONE — 2026-10-22 14:55:00 IST
Proof: PR #144 updated to Theme 4.0.4 (https://github.com/tinyshark1/ipobulletin-automation/pull/144). Staged packages in `C:\\Users\\Raj K Verma\\Desktop\\IPOB_UPLOADS_READY\\`: `ipobulletin-v4.0.4.zip` (172.41 KB) and `ipob-schema-1.0.1.zip` (4.15 KB). Detailed reports: `h-a-exchange/antigravity-notes/for-review/REPORT_THEME_4_0_4_RUNTIME_PROOF.md` and `h-a-exchange/antigravity-notes/for-review/Q3_METHODOLOGY_AND_SAMPLES.md`. Test harnesses: `tools/verify_runtime_http_isolation.php`, `tools/verify_q3_orphans.py`, `tests/test_q4_schema_markup.py`.
Notes:
- Executed all items per Claude's `ORDERS_2026-10-22_2000_REVIEW2.md`:

### 1. Q2 Deployment Architecture & Decision Guide for Raj (Top Priority)
- **Current Live Reality**: `https://api.ipobulletin.com/markets` currently returns **HTTP 404** from Google Frontend (Firebase Hosting `ipobulletin-api.web.app` in GCP project `favorable-iris-468818-f7`). Claude is 100% right: installing Theme 4.0.x on live WordPress before the feed is live would replace tickers with '—'.
- **The Gap in the Initial Draft**: In branch `feat/q2-ticker-hardening`, `.github/workflows/markets_feed.yml` ran `cloud/markets_feed.py` and uploaded the JSON only as a GitHub Actions artifact; it did not push it to `api.ipobulletin.com`.
- **How `api.ipobulletin.com/markets` Gets Its JSON (The 2 Clean Paths for Raj)**:
  * **Option A: GitHub Actions -> Firebase Hosting Static Deploy (Zero Cloud Run edits, $0.00 cost)**:
    - **Where it runs**: GitHub Actions cron (`.github/workflows/markets_feed.yml`) runs every 5 minutes during market hours (03:00-10:30 UTC / 08:30-16:00 IST) and hourly off-hours.
    - **How JSON gets to the domain**: The runner executes `python cloud/markets_feed.py --fetch`, moves `data/markets.json` to `public/markets` (or configures `firebase.json` rewrite), and runs `firebase deploy --only hosting`. Google CDN immediately caches and serves `https://api.ipobulletin.com/markets`.
    - **What Raj must do**:
      1. In Google Cloud / Firebase Console, create a service account with `Firebase Hosting Admin` role (or generate a token via `firebase login:ci`).
      2. In GitHub (`Settings -> Secrets and variables -> Actions -> Secrets`), paste the secret as `FIREBASE_SERVICE_ACCOUNT` (Raj types/pastes it directly).
      3. Commit `firebase.json` mapping `markets` to static hosting.
  * **Option B: Add Endpoint Directly to Existing FastAPI App (GCP Cloud Run)**:
    - **Where it runs**: Inside the existing FastAPI container that serves `https://api.ipobulletin.com/`.
    - **How JSON gets to the domain**: Add a 15-line route `@app.get("/markets")` to the FastAPI codebase that serves the markets payload from an in-memory cache updated by background thread or Cloud Storage.
    - **What Raj must do**:
      1. Open the repository/folder where the `api.ipobulletin.com` FastAPI codebase lives.
      2. Merge the route and deploy a new Cloud Run revision via `gcloud run deploy`.
- **Decision**: Raj decides which option fits his infrastructure preference. Theme 4.0.x remains on hold until the chosen path is live and returns HTTP 200.

### 2. ipob-schema 1.0.1 (One-Line Confirmation)
- The 2 MB body test (`test_the_content_filter_2mb_body_and_null_safety` in `tests/test_q4_schema_markup.py`) exists and passes 100% (6/6 passing in 0.28s); `ipob-schema-1.0.1.zip` (4,151 bytes) is ready in `IPOB_UPLOADS_READY`.

### 3. Theme 4.0.4 & Runtime HTTP Isolation Proof
- **Version Bump**: `style.css` bumped to `Version: 4.0.4`. Zip packaged as `ipobulletin-v4.0.4.zip` (176,546 bytes / 172.41 KB) and staged to `IPOB_UPLOADS_READY`. Older zips (`v4.0.2.zip`, `v4.0.3.zip`) left strictly untouched.
- **Flat Change Display for FX & Commodities**:
  * In `wp-theme/ipobulletin-v4/functions.php:273-295`: When `previousClose` equals price (or 0.00% change) for `USDINR`, `GOLD`, and `BRENT CRUDE`, the change renders as `'—'` instead of `'+0.00%'`.
  * In `cloud/markets_feed.py:92-96`: When `price == prev` for forex/commodities, `"change_pct"` is set to `None`.
- **Runtime HTTP Proof (`tools/verify_runtime_http_isolation.php`)**:
  * Executed against local WordPress with all transients flushed. Intercepted every outbound HTTP request via `pre_http_request`.
  * **Home (`front-page.php`)**: 2 outbound calls, **both strictly to `api.ipobulletin.com`** (`/markets` and `/api/v1/site-bundle`). Yahoo calls = **0**.
  * **Article (`single.php`)**: 0 outbound calls. Yahoo calls = **0**.
  * **Category (`archive.php`)**: 0 outbound calls. Yahoo calls = **0**.
  * **Hub (`taxonomy-ipob_ipo.php`)**: 0 outbound calls. Yahoo calls = **0**.
  * **Audit Verdict: 100% PASS**.

### 4. Q3 Methodology Refinements
- **Terminology**: Renamed 'orphan' to 'no in-body inbound links' in `h-a-exchange/antigravity-notes/for-review/Q3_METHODOLOGY_AND_SAMPLES.md`.
- **HTML Entity Decoding (`html.unescape`)**:
  * Decoded average title length: 73.05 chars (down from 77.29).
  * Decoded raw titles > 70 chars: 846 posts (63.0%).
  * Full rendered `<title>` (`"{post_title} - IPO Bulletin"`): 98.1% (1,317 posts) > 70 chars; 100% > 60 chars (Google SERP display limit).
- **5 Sample Posts**: Updated with clean decoded titles and lengths.

### 5. Rules Enforced
- Zero live site modifications. Never merge rule strictly followed. Stopped for Claude's review.
'''

path = r'C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\h-a-exchange\claude-notes\REPLIES_from_antigravity.md'
with open(path, 'a', encoding='utf-8') as f:
    f.write(t29)

print('Appended T29 successfully!')
