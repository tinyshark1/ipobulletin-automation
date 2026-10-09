# Publishing guarantee

Goal: a post goes out every hour from 07:00 to 23:00 IST (up to the daily cap of 15), even when one system is down,
and the owner hears about it when nothing can publish. Nothing here needs Claude at run time: articles are written by
Gemini / Vertex AI only.

## The layers for one slot (example: the 08:00 IST slot)

| When (IST) | Layer | What it does |
|---|---|---|
| 08:07, 08:37 | **L1 GitHub Actions** (`publish.yml`, cron `7,37 * * * *` UTC, usually ~13 min late) | Normal publish run: news, then fallback topics, all gates. |
| ~08:25 | **L2 WordPress observer** (ipob-publisher 1.4.0, PR B) | No post in the slot yet: reads L1's outcome and re-dispatches L1 with the fix (no candidate → `recovery=true`; model error → `model=backup`). Still nothing by ~08:40, or GitHub can't be reached: publishes an evergreen IPO guide itself with Gemini. |
| ~08:50 | **L3 Google Cloud Run** (PR C) | Cloud Scheduler starts a job that first checks cheaply for a post in the slot. Only if there is none: runs the same Python pipeline from a container of `main`, in recovery mode, with every gate. Works when GitHub is down. |
| hourly | **External backstop** (Cowork scheduled task) | Gap over 90 min → dispatches `publish.yml` (inputs below). |
| 90 min without a post | **Alert** | One email to the owner from news@ with the last 3 run outcomes, plus the GitHub issue "Publisher stalled". One alert per gap. |

The WordPress watchdog in ipob-publisher 1.3.1 already re-dispatches L1 after 65 min without a post. It runs on WP cron
every 30 min, and today's runs show it reaching GitHub every 30 min during the 8-9 Oct stall.

**No double posts:** before writing, every layer takes the slot lock (`POST /wp-json/ipob-publisher/v1/slot-lock`,
about 15 min TTL). A layer that can't get it, or finds the slot already has a post, stops. With plugin < 1.4.0 the
lock endpoint doesn't exist and L1 publishes as before.

## What each run records

Every L1 run writes one line to `h-a-exchange/tracker.json` → `run_outcomes`, and (plugin 1.4.0) posts it to
`/wp-json/ipob-publisher/v1/outcome` so the next layer knows why:

`published` · `no_candidate` (stale / duplicate / listed / failed validation) · `held` (draft + reason) ·
`api_error` (model or WordPress failed after retries) · `cap_reached` · `not_due` · `outside_window` ·
`failed` (crash / timeout).

`python3 -m content.run_outcome show` prints the last 10.

## Recovery mode

After 2 empty runs in a row inside 07:00-23:00 IST (below the cap), or when dispatched with `recovery=true`, a run:

- reads 40 items per news feed (not 20) and tries the freshest stories first;
- adds NSE's upcoming-issues list as candidates (exchange data, so dates and prices are grounded);
- verifies up to 3 candidates and makes up to 10 attempts;
- last, writes one of 66 evergreen IPO-education guides (`research/evergreen_bank.py`). Each guide is used at most
  once in 7 days and never when a recent title covers it.

It never relaxes the listed-company gate, date grounding, freshness for news, the 48 h same-company rule or the
quality gate.

## Retries

Gemini / Vertex, the REST fallback and WordPress calls retry twice (2 s, 6 s) on 429 / 5xx / timeouts. A model that
keeps failing is skipped for the rest of the run, so the backup Gemini model takes over. A WordPress create-post retry
first checks whether the timed-out request already created the post, so a retry never makes a second post.
Claude is off (`ALLOW_CLAUDE_FALLBACK=on` turns it back on as an extra fallback).

## Dispatching `publish.yml` (backstop, watchdog, phone)

`POST https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/workflows/publish.yml/dispatches`
with a fine-grained token (this repository only, **Actions: Read and write**):

```json
{"ref": "main", "inputs": {"source": "backstop", "recovery": "true", "model": "primary", "force": "false", "topic": ""}}
```

All inputs are optional. `recovery: "true"` is right for the backstop, since it only fires after a 90-min gap.
`model: "backup"` starts with the second Gemini model. Never send `force: "true"`.

## Owner checklist

**Now (PR A)**
1. Add the repository secret `OWNER_ALERT_TO` (your email) under Settings → Secrets → Actions. Without it, alerts
   go to `DIGEST_PREVIEW_TO`. `NEWS_SMTP_PASSWORD` is already set.
2. Check the watchdog token: WordPress → Settings → IPO Publisher shows "Watchdog Triggered … Dispatched" (not
   "Trigger Error"). The token should be a fine-grained token with Actions: Read and write on this repository.

**WordPress (PR B, ipob-publisher 1.4.0)**
1. Upload the plugin zip from `wp-plugin/dist/`.
2. Settings → IPO Publisher: paste a Gemini API key (Google AI Studio). It is used only for the evergreen fallback post.
3. Real cron (recommended): WP cron only runs when someone visits the site. In IONOS → Hosting → Cron Jobs, add a
   job every 5 minutes: `wget -q -O - https://ipobulletin.com/wp-cron.php?doing_wp_cron >/dev/null 2>&1`.
   Then add `define( 'DISABLE_WP_CRON', true );` to `wp-config.php`.

**Google Cloud (PR C)**
1. Create a project and note its ID.
2. Enable these APIs: Cloud Run, Cloud Scheduler, Artifact Registry, Secret Manager, Vertex AI, IAM Credentials.
3. Create an Artifact Registry Docker repository `ipob` (region `asia-south1`).
4. Create a service account `ipob-publisher` with roles Vertex AI User, Secret Manager Secret Accessor, Artifact
   Registry Writer, Cloud Run Developer.
5. Set up Workload Identity Federation for GitHub (no JSON keys): a pool and an OIDC provider for
   `token.actions.githubusercontent.com`, restricted to `tinyshark1/ipobulletin-automation`, allowed to impersonate
   the service account.
6. Add to Secret Manager: `WORDPRESS_URL`, `WORDPRESS_USERNAME`, `WORDPRESS_APP_PASSWORD`, `NEWS_SMTP_PASSWORD`.
7. Add GitHub repository variables `GCP_PROJECT_ID`, `GCP_REGION`, `GCP_WIF_PROVIDER`, `GCP_SERVICE_ACCOUNT`. The
   image-build workflow then pushes a new image on every merge into `main`.
8. Create the Cloud Run job and the Cloud Scheduler trigger with the commands in `cloud/README.md`.
