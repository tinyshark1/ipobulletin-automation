# Google Publisher Center & Discover Setup Guide

Click-by-click onboarding and verification guide for establishing **IPO Bulletin (`ipobulletin.com`)** in Google News and Google Discover.

---

## 1. Google Publisher Center Onboarding Steps (for Raj)

1. **Access Publisher Center**:
   - Navigate to [Google Publisher Center](https://publishercenter.google.com/) and sign in with the verified Google Search Console account.
2. **Add Publication**:
   - Click **Add Publication**.
   - **Publication Name**: `IPO Bulletin`
   - **Primary Website Property**: `https://ipobulletin.com/`
   - **Location**: India
   - **Primary Language**: English
3. **Configure Content Sections**:
   - Go to **Content** tab $\rightarrow$ **New Section** $\rightarrow$ **Feed**.
   - Section Title: `IPO News & Analysis`
   - RSS Feed URL: `https://ipobulletin.com/feed/`
   - Access: `Anyone`
4. **Upload Visual Assets (Images Tab)**:
   - **Square Logo**: 512×512 px PNG (used for Google News app icon).
   - **Wide Logo (Light & Dark)**: 400×60 px transparent PNG with $\ge 10\text{ px}$ margin padding.
5. **Review and Publish**:
   - Verify that all article feeds load without XML parsing errors.
   - Click **Publish** to submit for automated catalog review.

---

## 2. Discover Readiness Quality Scorecard

- [ ] **Image Dimensions**: Featured image is at least $1200\text{ px}$ wide and in 16:9 aspect ratio.
- [ ] **Robots Directive**: `<meta name="robots" content="max-image-preview:large">` present in HTML `<head>`.
- [ ] **Non-Clickbait Headline**: Title is data-dense, entity-first, and avoids emotional curiosity gaps.
- [ ] **NewsArticle Schema**: Complete JSON-LD schema with `headline`, `image`, `datePublished`, `dateModified`, `author`, and `publisher`.
- [ ] **Trust Pages Active**: Direct links to About Us, Editorial Policy, and Contact pages in header and footer.
- [ ] **Primary Sourcing**: Key data points cited to NSE, BSE, or SEBI filings.
