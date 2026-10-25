# Switching On IPO Bulletin API Data Push (N25)

This document provides the exact manual steps for Raj to switch data ingestion to our own IPO Bulletin API (`https://api.ipobulletin.com`) as the primary data source.

---

## 1. How It Works

With N25, `tools/push_ipo_data.py`:
1. Fetches the complete dataset from `https://api.ipobulletin.com/api/v1/site-bundle` and `/api/v1/accuracy`.
2. Cleans known API data defects:
   - Strips stray status suffixes (`Closed`, `Open`, `Upcoming`) from company names.
   - Drops non-IPO entities listed in `n25/exclusions.json` (e.g. NSE, Rays of Belief).
   - Deduplicates multiple rows for the same company (e.g. Bonfiglioli Transmissions).
   - Re-derives status strictly from milestone dates in IST (e.g. Core4 Engineers marked open, not upcoming).
3. Fills any gaps using `data/ipoguru_cache.json` (merge priority: API > IPOGuru cache; empty values never overwrite non-empty values).
4. Records provenance: `"source": "api" | "ipoguru" | "merged"`, `sources_n`, and `track_record`.
5. POSTs a single clean payload to the site's REST bridge (`/wp-json/ipob/v1/ipo-data`).
6. If the API is ever unreachable, it automatically falls back to `data/ipoguru_cache.json` with `"source_note": "fallback"`.

---

## 2. Secrets & Environment Variables

The push script requires the same WordPress credentials already configured for the email mailer and site operations:

| Variable | Status in GitHub Secrets | Description |
|---|---|---|
| `WORDPRESS_URL` | **Already Set** | WordPress site URL (e.g. `https://ipobulletin.com`) |
| `WORDPRESS_USERNAME` | **Already Set** | WordPress user with application password |
| `WORDPRESS_APP_PASSWORD` | **Already Set** | WordPress Application Password |
| `IPOB_API_KEY` | **Already Set / Optional** | X-API-Key header (API is currently public; sent if present) |
| `IPOB_API_BASE` | **Optional** | Default is `https://api.ipobulletin.com`. Set only if overriding |

No new repository secrets are required to start pushing.

---

## 3. Workflow Integration (Manual Step for Raj)

Per strict workspace rules, agent tools **do not modify `.github/workflows/*`**. Raj can enable automated pushing by adding the push step to `.github/workflows/ipoguru-sync.yml` or adding a dedicated 2-hourly workflow.

### Option A: Add Push Step to `.github/workflows/ipoguru-sync.yml`
Add the following step at the end of the `sync` job:

```yaml
      - name: Push unified IPO data to WordPress
        continue-on-error: true
        env:
          WORDPRESS_URL: ${{ secrets.WORDPRESS_URL }}
          WORDPRESS_USERNAME: ${{ secrets.WORDPRESS_USERNAME }}
          WORDPRESS_APP_PASSWORD: ${{ secrets.WORDPRESS_APP_PASSWORD }}
          IPOB_API_KEY: ${{ secrets.IPOB_API_KEY }}
        run: python3 tools/push_ipo_data.py
```

### Option B: Run via `workflow_dispatch` or Standalone Cron
You can run the push script on a 2-hour schedule matching the API refresh cycle:
`0 4,6,8,10,12,14 * * *` (UTC).

---

## 4. Manual Testing / Verification

To verify the push locally or in a runner without modifying live data:
```bash
# 1. Dry run (fetches API, cleans data, reports counts, sends nothing)
python tools/push_ipo_data.py --dry-run

# 2. Live push (requires credentials)
WORDPRESS_URL="https://ipobulletin.com" \
WORDPRESS_USERNAME="raj" \
WORDPRESS_APP_PASSWORD="xxxx xxxx xxxx xxxx" \
python tools/push_ipo_data.py
```

### Expected Output
```text
[IPO DATA] API online: building payload from API with cache fallback
[IPO DATA] payload: 32 gmp rows, 39 ipo rows, 0 subscriptions, source_note=api
[IPO DATA] accepted: {"ok":true,"gmp":32,"ipos":39,"hubs":32}
```

### Verification on Live Site
1. **Bridge endpoint**: `curl https://ipobulletin.com/wp-json/ipob/v1/ipo-data`
   - Check that `source_note` is `"api"` (or `"merged"`).
   - Check that `track_record` includes `{"ipos_measured": 24, "within_10_pct": 66.7, "within_10_count": 16}`.
2. **GMP Tracker & Updates**: Open `/gmp-updates/`
   - Green banner at top: *"Our GMP was within 10% of listing price for 16 of 24 IPOs"*.
   - Provenance text on GMP cards: *"Unofficial GMP, N sources, updated <IST time>"*.
   - Empty/zero GMP values show *"No quote yet"*, never ₹0.
