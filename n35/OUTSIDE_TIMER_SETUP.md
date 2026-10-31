# Outside Timer Setup for Morning Brief (cron-job.org)

To guarantee that the Morning Brief always runs on time and bypasses GitHub Actions scheduling delays (which can run several hours late), set up external webhook triggers on cron-job.org.

---

## 1. Create a Fine-Grained GitHub Personal Access Token (PAT)

1. Go to GitHub **Settings** -> **Developer Settings** -> **Personal Access Tokens** -> **Fine-grained tokens**.
2. Click **Generate new token**.
3. Configure:
   - **Token name**: `ipob-morning-brief-timer`
   - **Expiration**: `90 days` (set a calendar reminder to regenerate before expiry).
   - **Repository access**: Select **Only select repositories** -> Choose `tinyshark1/ipobulletin-automation`.
   - **Repository permissions**:
     - **Actions**: Select **Read and write** (needed to dispatch workflow runs).
     - Leave all other permissions as **No access**.
4. Click **Generate token** and copy the token value (`github_pat_...`).
   > **SECURITY WARNING**: Never commit this token into the repository or paste it in public channels. Store it securely in a password manager.

---

## 2. Configure Daily Morning Brief on cron-job.org

1. Log in to [cron-job.org](https://cron-job.org) and click **Create Cronjob**.
2. Configure the daily job:
   - **Title**: `IPOB Morning Brief Daily Dispatch`
   - **URL**: `https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/workflows/morning-brief.yml/dispatches`
   - **Request Method**: `POST`
   - **Schedule**:
     - Execution time: `01:55 UTC` (which corresponds to `07:25 IST`).
     - Days: Every day (Monday through Sunday).
   - **Headers**:
     - `Accept`: `application/vnd.github+json`
     - `Authorization`: `Bearer YOUR_GITHUB_FINE_GRAINED_TOKEN`
     - `X-GitHub-Api-Version`: `2022-11-28`
     - `User-Agent`: `cron-job.org-timer`
     - `Content-Type`: `application/json`
   - **Request Body (JSON)**:
     ```json
     {
       "ref": "main",
       "inputs": {
         "send": "true"
       }
     }
     ```
3. Save the job.

---

## 3. Configure Sunday Roundup on cron-job.org

1. Click **Create Cronjob**.
2. Configure the weekly job:
   - **Title**: `IPOB Sunday Roundup Weekly Dispatch`
   - **URL**: `https://api.github.com/repos/tinyshark1/ipobulletin-automation/actions/workflows/morning-brief.yml/dispatches`
   - **Request Method**: `POST`
   - **Schedule**:
     - Execution time: `03:25 UTC` (which corresponds to `08:55 IST`).
     - Days: Every **Sunday** only.
   - **Headers**:
     - Same headers as the daily job (including `Authorization: Bearer YOUR_GITHUB_FINE_GRAINED_TOKEN`).
   - **Request Body (JSON)**:
     ```json
     {
       "ref": "main",
       "inputs": {
         "send": "true",
         "weekly": "true"
       }
     }
     ```
3. Save the job.

---

## 4. How the Dispatch & Runner Coordinate
- The dispatch triggers GitHub Actions runner at **07:25 IST**.
- The runner renders the brief and checks for any fresh post published today.
- `tools/morning_brief.py` sleeps until **07:30 IST sharp** via `--wait-until-ist 07:30`.
- At 07:30 IST, it performs a final check for live stories and dispatches the emails.
- If a late start occurs, `BRIEF_LATE_CUTOFF_IST: '10:30'` allows it to send up to 10:30 IST.
- The remote `mail-stats` durable guard ensures that even if both the external cron and fallback GitHub schedule trigger, only **one** send occurs per day.
