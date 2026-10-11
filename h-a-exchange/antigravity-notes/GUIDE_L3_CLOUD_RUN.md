# P1 Publishing Reliability Report & Google Cloud Run (L3) Owner Setup Guide

**Date:** 2026-10-11 IST  
**Author:** Antigravity (Builder)

---

## 1. L1 → WordPress Outcome Reporting (`ipob-publisher 1.4.0`)

### Live Verification
- **Endpoint Checked:** `GET https://ipobulletin.com/wp-json/ipob-publisher/v1/outcome`
- **Live Status:** `HTTP 200 OK` (`ipob-publisher 1.4.0` is active on production).
- **Latest Recorded Outcomes on WordPress:**
  - `2026-10-11T07` (`L1`): `{"outcome": "published", "reason": "[tokens=11781] #5201", "posts": [5201], "at": "2026-10-11 07:19"}`
  - `2026-10-10T23` (`L1`): `{"outcome": "no_candidate", "reason": "no verified story and no fallback topic", "posts": [], "at": "2026-10-10 23:52"}`
- **Gap Fixed in This PR:**
  - Previously, when L1 stopped at the `pace` step with `cap_reached` (before `pip install`) or crashed/timed out and hit the `finalize` step, `content/run_outcome.py::main()` only wrote to local `h-a-exchange/tracker.json` and did not call `slot_control.report()` to WordPress.
  - Added stdlib-only auth fallback in `content/slot_control.py`, wired `_report_to_wp()` into `content/run_outcome.py::main()` (`record` and `finalize`), and passed `WORDPRESS_URL`, `WORDPRESS_USERNAME`, `WORDPRESS_APP_PASSWORD`, and `PUBLISH_LAYER: 'L1'` to both steps in `.github/workflows/publish.yml`.

---

## 2. Gemini Free-Tier & Paid Quota Audit

| Quota / Budget Pool | Monthly Cap | October 2026 Used (through 11 Oct) | Remaining | Daily Run Rate (at 10 posts/day cap) | Status |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **Gemini 2.5 Flash Text (`data/text_spend.json`)** | `$15.00` | **`$0.6913`** (`380` calls, `3.28M` tokens) | **`$14.31`** (95.4% left) | ~25–30 text calls/day (~`$0.04/day`) | **HEALTHY** — well inside AI Studio free tier (`15 RPM`, `250–500 RPD`) and paid guard |
| **Gemini Image + Vision (`data/scene_history.json`)** | `$20.00` | **`$8.20`** (`142` image calls + `28` vision + `19` profile) | **`$11.80`** (59.0% left) | ~5 paid Gemini images/day (`SCENE_PROVIDER_MODE=alternate` with Pollinations, ~`$0.20/day`) | **HEALTHY** — projected full-month October spend ~`$12.20 / $20.00` |

---

## 3. Click-by-Click Owner Guide: Google Cloud Run (L3 Backstop) Setup

Layer L3 runs the exact same Python pipeline on Google Cloud Run at **`:50` past every hour (07:50–22:50 IST)**. It checks WordPress first (takes 2 seconds, zero AI cost) and only generates a post if both L1 (GitHub Actions) and L2 (WordPress Observer) failed to fill that hour's slot.

You do **not** need to install anything on your computer. Everything below runs inside your browser using **Google Cloud Shell**.

### Step 1: Open Google Cloud Console & Cloud Shell (2 minutes)
1. Open **[https://console.cloud.google.com/](https://console.cloud.google.com/)** in your browser and sign in with your Google Cloud account.
2. In the top bar (to the right of the Google Cloud logo), click the **Project selector dropdown**:
   - Either select your existing Google Cloud project (the one with your free credits / billing enabled), or click **New Project**, name it `ipobulletin-automation`, and click **Create**.
   - Copy the **Project ID** shown in that popup (for example, `ipobulletin-automation-123456`).
3. Look at the **top-right corner** of the blue/white header bar and click the **Activate Cloud Shell** icon (it looks like a small rectangle with `>_` inside it).
4. A terminal panel will open at the bottom of your browser window. If it asks you to click **Authorize**, click **Authorize**.

### Step 2: Set Your Project ID and Enable Cloud Run + Vertex AI (2 minutes)
1. In the Cloud Shell terminal at the bottom of your browser, type the following line (replacing `YOUR_PROJECT_ID_HERE` with your actual Project ID from Step 1) and press **Enter**:
   ```bash
   export PROJECT="YOUR_PROJECT_ID_HERE"
   export REGION="asia-south1"
   export SA="ipob-publisher@$PROJECT.iam.gserviceaccount.com"
   gcloud config set project "$PROJECT"
   ```
2. Copy and paste this entire block into Cloud Shell and press **Enter** (it turns on Cloud Run, Cloud Scheduler, Artifact Registry, Secret Manager, and Vertex AI, and creates the `ipob-publisher` service account):
   ```bash
   gcloud services enable run.googleapis.com cloudscheduler.googleapis.com artifactregistry.googleapis.com \
     secretmanager.googleapis.com aiplatform.googleapis.com iamcredentials.googleapis.com

   gcloud artifacts repositories create ipob --repository-format=docker --location="$REGION"

   gcloud iam service-accounts create ipob-publisher --display-name="IPO Bulletin publisher"

   for role in roles/aiplatform.user roles/secretmanager.secretAccessor roles/artifactregistry.writer roles/run.developer roles/iam.serviceAccountUser; do
     gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$SA" --role="$role"
   done
   ```

### Step 3: Connect GitHub Actions to Google Cloud (Keyless — No JSON Keys) (1 minute)
Copy and paste this block into Cloud Shell and press **Enter**:
```bash
gcloud iam workload-identity-pools create github --location=global

gcloud iam workload-identity-pools providers create-oidc github --location=global --workload-identity-pool=github \
  --issuer-uri=https://token.actions.githubusercontent.com \
  --attribute-mapping=google.subject=assertion.sub,attribute.repository=assertion.repository \
  --attribute-condition="assertion.repository=='tinyshark1/ipobulletin-automation'"

POOL=$(gcloud iam workload-identity-pools describe github --location=global --format='value(name)')

gcloud iam service-accounts add-iam-policy-binding "$SA" --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/$POOL/attribute.repository/tinyshark1/ipobulletin-automation"

echo "=========================================="
echo "GCP_PROJECT_ID      = $PROJECT"
echo "GCP_REGION          = $REGION"
echo "GCP_SERVICE_ACCOUNT = $SA"
echo "GCP_WIF_PROVIDER    = $POOL/providers/github"
echo "=========================================="
```
**Keep those 4 printed lines visible** — you will paste them into GitHub in Step 5.

### Step 4: Store the 3 WordPress Secrets in Google Secret Manager (1 minute)
Copy and paste this block into Cloud Shell. It will prompt you one by one for:
- `WORDPRESS_URL` → type `https://ipobulletin.com` and press **Enter**
- `WORDPRESS_USERNAME` → type `Project2` (or your WP bot username) and press **Enter**
- `WORDPRESS_APP_PASSWORD` → paste your WordPress Application Password and press **Enter** *(characters are hidden while typing for safety)*

```bash
for s in WORDPRESS_URL WORDPRESS_USERNAME WORDPRESS_APP_PASSWORD; do
  printf "Enter value for %s: " "$s"
  read -rs v
  echo
  printf %s "$v" | gcloud secrets create "$s" --data-file=-
done
```

### Step 5: Add the 4 Variables in GitHub & Build the Container Image (2 minutes)
1. Open **[https://github.com/tinyshark1/ipobulletin-automation/settings/variables/actions](https://github.com/tinyshark1/ipobulletin-automation/settings/variables/actions)** in a new tab.
2. Make sure you are on the **Variables** tab (next to Secrets) and click **New repository variable** 4 times to add the 4 values printed at the end of Step 3:
   - `GCP_PROJECT_ID` → your project ID
   - `GCP_REGION` → `asia-south1`
   - `GCP_SERVICE_ACCOUNT` → `ipob-publisher@<your-project-id>.iam.gserviceaccount.com`
   - `GCP_WIF_PROVIDER` → `projects/<project-number>/locations/global/workloadIdentityPools/github/providers/github`
3. Next, click the **Actions** tab at the top of GitHub → click **Cloud Run image** in the left sidebar → click **Run workflow** → click the green **Run workflow** button.
4. Wait ~2 minutes for that workflow to turn green (it builds and pushes `publisher:latest` to your Google Cloud Artifact Registry).

### Step 6: Create the Cloud Run Job & Hourly Scheduler (`:50` IST) (1 minute)
Once the **Cloud Run image** workflow on GitHub is green, go back to your **Google Cloud Shell** tab and paste this final block:
```bash
IMAGE="$REGION-docker.pkg.dev/$PROJECT/ipob/publisher:latest"

gcloud run jobs create ipob-publisher --image="$IMAGE" --region="$REGION" --service-account="$SA" \
  --tasks=1 --max-retries=0 --task-timeout=25m --memory=2Gi --cpu=1 \
  --set-env-vars="VERTEX_PROJECT=$PROJECT,VERTEX_LOCATION=$REGION,DAILY_POST_CAP=10,L3_DAILY_TOKEN_CAP=150000" \
  --set-secrets="WORDPRESS_URL=WORDPRESS_URL:latest,WORDPRESS_USERNAME=WORDPRESS_USERNAME:latest,WORDPRESS_APP_PASSWORD=WORDPRESS_APP_PASSWORD:latest"

gcloud scheduler jobs create http ipob-publisher-l3 --location="$REGION" --schedule="50 7-22 * * *" \
  --time-zone="Asia/Kolkata" --http-method=POST \
  --uri="https://run.googleapis.com/v2/projects/$PROJECT/locations/$REGION/jobs/ipob-publisher:run" \
  --oauth-service-account-email="$SA"

# Run a 5-second test right now:
gcloud run jobs execute ipob-publisher --region="$REGION" --wait
```
That's it! When `gcloud run jobs execute` finishes in ~5 seconds, L3 is live and will guard every hourly slot from `07:50` to `22:50 IST`.
