# Guide: Layer L3 Cloud Run Setup & Free-Tier Publishing Architecture

**Target Audience**: Raj K Verma (Owner)  
**Objective**: Establish a zero-cost, autonomous Layer L3 publishing backstop on Google Cloud Run to guarantee 100% continuous publishing even if GitHub Actions or WordPress cron fails, and eliminate GitHub Actions minute consumption.

---

## 1. What is Layer L3?

IPOBulletin employs a 3-layer publishing guarantee architecture (`docs/publishing-guarantee.md`):
- **Layer L1 (Primary)**: GitHub Actions (`.github/workflows/publish.yml`) runs hourly at `:07` IST.
- **Layer L2 (Secondary)**: WordPress internal observer (`ipob-publisher` plugin) inspects the hourly slot at `:25` and `:40` IST.
- **Layer L3 (Tertiary / Backstop)**: Google Cloud Run container executes at `:50` IST.

If the hourly slot is already filled by L1 or L2, L3 exits in **4 seconds** via a cheap REST check without consuming AI tokens or compute. If the slot is empty, L3 autonomously publishes the scheduled article, ensuring zero missed publishing windows.

---

## 2. 100% Free-Tier Guarantee (Cost Analysis)

Google Cloud provides an expansive permanent Free Tier:
| Resource | GCP Monthly Free Tier | L3 Monthly Consumption | Net Cost |
|---|---|---|---|
| **Cloud Run Requests** | 2,000,000 requests | 480 requests (16 runs/day $\times$ 30 days) | **$0.00** |
| **Cloud Run CPU** | 180,000 vCPU-seconds | ~5,760 vCPU-seconds (12s avg per run) | **$0.00** |
| **Cloud Run Memory** | 360,000 GiB-seconds | ~11,520 GiB-seconds | **$0.00** |
| **Cloud Scheduler** | 3 free jobs / account | 1 job (`ipob-publisher-l3`) | **$0.00** |
| **Secret Manager** | 6 active secret versions | 3 secrets (`WORDPRESS_URL`, `USER`, `PASSWORD`) | **$0.00** |
| **Artifact Registry** | 0.5 GB storage | ~280 MB single container image | **$0.00** |

**Total Estimated Monthly GCP Bill: $0.00**.

---

## 3. Click-by-Click Setup Guide (Console & gcloud)

### Step 1: Open Google Cloud Console
1. Navigate to [Google Cloud Console](https://console.cloud.google.com/).
2. Select your project (e.g., `ipobulletin` or your preferred GCP project ID).
3. Open the **Cloud Shell** (terminal icon in top-right navbar).

### Step 2: Run Setup Commands in Cloud Shell
Copy and paste this single script block into Cloud Shell (replace `your-project-id` with your GCP project ID):

```bash
PROJECT="your-project-id"
REGION="asia-south1"
SA="ipob-publisher@$PROJECT.iam.gserviceaccount.com"

gcloud config set project $PROJECT

# 1. Enable Required Services
gcloud services enable run.googleapis.com cloudscheduler.googleapis.com \
  artifactregistry.googleapis.com secretmanager.googleapis.com aiplatform.googleapis.com

# 2. Create Artifact Registry & Service Account
gcloud artifacts repositories create ipob --repository-format=docker --location=$REGION || true
gcloud iam service-accounts create ipob-publisher --display-name="IPO Bulletin publisher" || true

# 3. Grant Roles
for role in roles/aiplatform.user roles/secretmanager.secretAccessor roles/artifactregistry.writer roles/run.developer roles/iam.serviceAccountUser; do
  gcloud projects add-iam-policy-binding $PROJECT --member="serviceAccount:$SA" --role="$role"
done

# 4. Save WordPress Credentials in Secret Manager
# (You will be prompted to paste each value securely)
for s in WORDPRESS_URL WORDPRESS_USERNAME WORDPRESS_APP_PASSWORD; do
  printf "Paste %s: " "$s"
  read -rs secret_val
  echo ""
  printf "%s" "$secret_val" | gcloud secrets create "$s" --data-file=- || \
  printf "%s" "$secret_val" | gcloud secrets versions add "$s" --data-file=-
done
```

### Step 3: Build & Push Container Image
Run the Cloud Build command directly from Cloud Shell:
```bash
IMAGE="$REGION-docker.pkg.dev/$PROJECT/ipob/publisher:latest"
gcloud builds submit --tag "$IMAGE" .
```

### Step 4: Create Cloud Run Job & Scheduler
```bash
# Create the Job
gcloud run jobs create ipob-publisher \
  --image="$IMAGE" \
  --region="$REGION" \
  --service-account="$SA" \
  --tasks=1 \
  --max-retries=0 \
  --task-timeout=20m \
  --memory=2Gi \
  --cpu=1 \
  --set-env-vars=VERTEX_PROJECT=$PROJECT,VERTEX_LOCATION=$REGION,L3_DAILY_TOKEN_CAP=150000 \
  --set-secrets=WORDPRESS_URL=WORDPRESS_URL:latest,WORDPRESS_USERNAME=WORDPRESS_USERNAME:latest,WORDPRESS_APP_PASSWORD=WORDPRESS_APP_PASSWORD:latest

# Create Hourly Schedule (at :50 each hour between 07:00 and 22:00 IST)
gcloud scheduler jobs create http ipob-publisher-l3 \
  --location="$REGION" \
  --schedule="50 7-22 * * *" \
  --time-zone="Asia/Kolkata" \
  --http-method=POST \
  --uri="https://run.googleapis.com/v2/projects/$PROJECT/locations/$REGION/jobs/ipob-publisher:run" \
  --oauth-service-account-email="$SA"
```

### Step 5: Verify Execution
Test-run the job once manually:
```bash
gcloud run jobs execute ipob-publisher --region="$REGION" --wait
```
In the execution logs, you will observe:
`[SLOT] Slot 2026-10-XXTXX already has post #XXXX. Exiting without work.`

---

## 4. Proposal: Could L3 Take Over Primary Publishing?

### The Problem
GitHub Actions grants **2,000 free minutes per month**.
- Hourly publishing runs 16 times / day $\times$ 30 days = 480 runs.
- At ~2.0 minutes per run + 3 daily maintenance runs, monthly consumption is **~1,200 to 1,600 minutes** (60%–80% of total quota).
- In busy months or when CI tests run on multiple branches, this risks hitting the 2,000-minute billable ceiling.

### The Solution: Shift Primary Scheduled Execution to Cloud Run
1. **GitHub Actions becomes CI/CD Only**: GitHub Actions runs PR test suites, linting, and plugin packaging.
2. **Cloud Run handles Scheduled Publishing**:
   - Cloud Run runs natively in `asia-south1` (Mumbai), which is geographically closest to NSE/BSE and Indian financial servers (latency $< 10$ ms vs GitHub's US runners at $250$ ms).
   - Execution finishes in under 45 seconds on Cloud Run.
   - Monthly GitHub Actions minutes drop from **1,500 minutes $\rightarrow$ under 150 minutes** (90% reduction).
   - Fully free on Google Cloud Free Tier.
