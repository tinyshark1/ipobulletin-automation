# Layer L3: Google Cloud Run backstop

The same pipeline as `publish.yml`, run from a container of `main`. It runs at about :50 each hour from 07:50 to
22:50 IST and does work only when the slot is still empty (see `cloud/run_job.py` and `docs/publishing-guarantee.md`).
Nothing here is deployed automatically: the owner runs these commands once.

Replace `PROJECT` and keep `REGION=asia-south1` (or your region).

```bash
PROJECT=your-project-id REGION=asia-south1 SA=ipob-publisher@$PROJECT.iam.gserviceaccount.com
gcloud config set project $PROJECT

# 1. APIs, registry, service account
gcloud services enable run.googleapis.com cloudscheduler.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com aiplatform.googleapis.com iamcredentials.googleapis.com
gcloud artifacts repositories create ipob --repository-format=docker --location=$REGION
gcloud iam service-accounts create ipob-publisher --display-name="IPO Bulletin publisher"
for role in roles/aiplatform.user roles/secretmanager.secretAccessor roles/artifactregistry.writer roles/run.developer roles/iam.serviceAccountUser; do
  gcloud projects add-iam-policy-binding $PROJECT --member=serviceAccount:$SA --role=$role
done

# 2. Keyless GitHub -> GCP (Workload Identity Federation)
gcloud iam workload-identity-pools create github --location=global
gcloud iam workload-identity-pools providers create-oidc github --location=global --workload-identity-pool=github \
  --issuer-uri=https://token.actions.githubusercontent.com \
  --attribute-mapping=google.subject=assertion.sub,attribute.repository=assertion.repository \
  --attribute-condition="assertion.repository=='tinyshark1/ipobulletin-automation'"
POOL=$(gcloud iam workload-identity-pools describe github --location=global --format='value(name)')
gcloud iam service-accounts add-iam-policy-binding $SA --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/$POOL/attribute.repository/tinyshark1/ipobulletin-automation"
echo "GCP_WIF_PROVIDER = $POOL/providers/github"      # -> GitHub repository variable

# 3. Secrets (you'll be asked to type each value; never paste them into chat)
for s in WORDPRESS_URL WORDPRESS_USERNAME WORDPRESS_APP_PASSWORD; do
  printf "%s: " $s; read -rs v; echo; printf %s "$v" | gcloud secrets create $s --data-file=-
done
```

4. GitHub → Settings → Secrets and variables → Actions → **Variables**: `GCP_PROJECT_ID`, `GCP_REGION`,
   `GCP_WIF_PROVIDER` (printed above), `GCP_SERVICE_ACCOUNT` (`$SA`). Then run **Actions → Cloud Run image → Run
   workflow** once to push the first image.

```bash
# 5. The job (1 task, no retries, 25 min max) and the hourly trigger at :50 IST
IMAGE=$REGION-docker.pkg.dev/$PROJECT/ipob/publisher:latest
gcloud run jobs create ipob-publisher --image=$IMAGE --region=$REGION --service-account=$SA \
  --tasks=1 --max-retries=0 --task-timeout=25m --memory=2Gi --cpu=1 \
  --set-env-vars=VERTEX_PROJECT=$PROJECT,VERTEX_LOCATION=$REGION,L3_DAILY_TOKEN_CAP=150000 \
  --set-secrets=WORDPRESS_URL=WORDPRESS_URL:latest,WORDPRESS_USERNAME=WORDPRESS_USERNAME:latest,WORDPRESS_APP_PASSWORD=WORDPRESS_APP_PASSWORD:latest
gcloud scheduler jobs create http ipob-publisher-l3 --location=$REGION --schedule="50 7-22 * * *" \
  --time-zone=Asia/Kolkata --http-method=POST \
  --uri="https://run.googleapis.com/v2/projects/$PROJECT/locations/$REGION/jobs/ipob-publisher:run" \
  --oauth-service-account-email=$SA

# Test once (prints the cheap check's decision; publishes only if the slot is empty)
gcloud run jobs execute ipob-publisher --region=$REGION --wait
```

**Cost:** most runs stop at the cheap check after a few seconds (a few REST reads, no model call). A full run uses
Vertex Gemini only, capped by `L3_DAILY_TOKEN_CAP` tokens per day (default 150,000, about $0.05), and makes no
image-model calls (brand card image).
