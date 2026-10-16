# Content Refresh vs New Post Decision Matrix

Decision framework for managing lifecycle updates on **IPO Bulletin (`ipobulletin.com`)** to maximize SEO authority and prevent keyword cannibalization.

## 1. Decision Matrix

| Situation / Trigger | Primary Search Intent | Correct Action | Rationale |
|---|---|---|---|
| **Subscription closes (Day 3)** | "Company IPO subscription status" | **Update Existing Post** | Bidding outcome directly completes the preview narrative. |
| **Registrar activates allotment portal** | "Company IPO allotment status Link Intime" | **Update Existing Post** | Existing high-ranking preview URL absorbs massive search volume spike. |
| **Listing day debut quote** | "Company IPO listing price gain" | **Update Existing Post** | Immediate debut reaction fits seamlessly at top of existing company profile. |
| **Comprehensive Post-Listing Analysis (2–4 days after)** | "Company share performance sector outlook" | **Publish New Post** | Distinct analytical scope; does not conflict with allotment intent. |
| **First Quarterly Results (Q1/Q2/Q3)** | "Company Q2 results net profit" | **Publish New Post** | Independent earnings event; links back to `/stock/<symbol>/` hub. |
| **Regulatory investigation / forensic discovery** | "Company promoter SEBI inquiry" | **Publish New Post** | High-impact independent journalistic investigative report. |

---

## 2. In-Place Update Execution Checklist

When updating an existing post, execute these steps in order:

1. **Retain URL Slug**: Never edit the WordPress permalink slug.
2. **Add Update Banner**: Place `<div class="ipo-update-callout">` at the very top of post content with an IST timestamp and summary.
3. **Adjust Title**: If the previous title contained transient phrases (e.g. "Opens Today", "Subscription Closes"), revise it to highlight the new milestone (e.g. "Allotment Finalized").
4. **Update Meta Description**: Align meta description with new search queries (mention registrar name, allotment status, or listing price).
5. **Update Timestamp**: WordPress REST `modified` / `dateModified` in JSON-LD schema must reflect the update time.
6. **Cross-Link Hub**: Verify the post includes an active link to the `/ipo/<slug>/` or `/stock/<symbol>/` hub.
