import requests
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import WP_URL, WP_USER, WP_APP_PASSWORD

auth = (WP_USER, WP_APP_PASSWORD)
headers = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}

editorial_html = """<p><em>Last updated: 18 October 2026</em><br>
<em>IPO Bulletin editorial team</em></p>
<hr />
<h2>What We Do</h2>
<p>IPO Bulletin covers Indian Initial Public Offerings (Mainboard and SME), market listings, and stock exchange updates for informational and educational purposes.</p>

<h2>How We Source Our Data</h2>
<p>IPO figures (price band, dates, lot size, subscription) are taken from NSE, BSE and SEBI data where available. Many articles are written with AI assistance from automated data feeds; the editor sets the rules, checks samples and handles corrections. If we get something wrong, we correct it and note the change.</p>

<h2>Grey Market Premium (GMP) Notice</h2>
<p>GMP figures are unofficial market estimates, not exchange data. They reflect informal dealer sentiment before listing, change frequently, and carry no official status or guarantee.</p>

<h2>Affiliate Links and Independence</h2>
<p>Some links may be referral or affiliate links. They never change what we write. We do not give buy or sell advice.</p>

<h2>Non-Advisory Notice</h2>
<p>Neither IPO Bulletin nor its editorial team is a SEBI-registered Investment Adviser or Research Analyst. Nothing on this website is financial advice or a recommendation to apply for or trade any security. Always conduct your own research or speak with a licensed financial adviser.</p>

<h2>Corrections</h2>
<p>If you spot an error, typo, or outdated number, please reach out via our <a href="https://ipobulletin.com/contact-us/">Contact Us</a> page. We review corrections promptly and note factual updates directly on the page.</p>"""

comment_html = """<p><em>Last updated: 18 October 2026</em><br>
<em>IPO Bulletin Moderation Desk</em></p>
<hr />
<h2>1. Constructive, Spam-Free Reader Discussions</h2>
<p>IPO Bulletin welcomes thoughtful analysis, questions, and civil commentary on Indian public issues, DRHP filings, and capital market developments.</p>
<p>To protect readers from financial scams, pumping operations, and automated spam, all reader discussions are moderated under clear guidelines.</p>
<hr />
<h2>2. Verified Reader Participation</h2>
<ul>
<li><strong>Passwordless Verification:</strong> Commenting requires a verified reader account authenticated via a one-time cryptographic code (OTP) sent to your email.</li>
<li><strong>First-Comment Moderation:</strong> The first comment posted by any newly registered reader is reviewed by the editorial desk before appearing publicly. Once your initial comment is approved, subsequent constructive comments post directly.</li>
<li><strong>Rate Limits:</strong> To ensure server stability and prevent abuse, accounts are limited to posting a maximum of 5 comments per hour.</li>
</ul>
<hr />
<h2>3. Prohibited Content (Zero Tolerance)</h2>
<p>Comments containing any of the following will be rejected or immediately removed, and repeat violators will have their commenting privileges revoked:</p>
<ol>
<li><strong>Stock Tips &amp; Pumping Schemes:</strong> "Sure-shot multibaggers", buy/sell calls, target prices, or claims of guaranteed listing gains.</li>
<li><strong>Promotional Links &amp; Social Groups:</strong> Invitations to join WhatsApp groups, Telegram channels, Discord servers, paid advisory services, or unvetted external sites.</li>
<li><strong>Abuse &amp; Harassment:</strong> Insults, defamatory language, hate speech, threats, or personal attacks directed at other readers, editorial staff, or company founders.</li>
<li><strong>Impersonation:</strong> Using names, handles, or avatars intended to impersonate staff, moderators, SEBI officials, or corporate executives.</li>
<li><strong>Private Data Exposure:</strong> Posting phone numbers, personal bank details, PAN numbers, or private contact information.</li>
</ol>
<hr />
<h2>4. Community Reporting &amp; Moderation</h2>
<p>Readers play an active role in keeping discussions clean:</p>
<ul>
<li><strong>Flagging:</strong> Logged-in readers who have an approved comment may flag any comment or reader avatar that violates these rules using the <strong>"Report"</strong> button.</li>
<li><strong>Automated Hold:</strong> When 3 unique readers flag a comment or avatar, it is automatically hidden from public view and held for editorial review.</li>
<li><strong>Appeals:</strong> If you believe your comment was moderated in error, you may reach out to our team via the <a href="https://ipobulletin.com/contact-us/">Contact Us</a> page.</li>
</ul>
<hr />
<h2>5. Privacy &amp; Data Rights (DPDP Compliance)</h2>
<ul>
<li>Readers can update their display name or choose from built-in avatars at <code>/reader-profile/</code>.</li>
<li>Custom photo uploads are restricted to 3 changes per day to prevent server flooding.</li>
<li>You may delete your account and personal data at any time via your reader profile under the Digital Personal Data Protection (DPDP) Act. When an account is deleted, personal identifying details are expunged and past comments are anonymized to "Former Reader".</li>
</ul>"""

pages_to_publish = [
    {
        "title": "Editorial Policy",
        "slug": "editorial-policy",
        "content": editorial_html,
    },
    {
        "title": "Comment Policy",
        "slug": "comment-policy",
        "content": comment_html,
    }
]

created_pages = []

for page_info in pages_to_publish:
    slug = page_info["slug"]
    # Check if page already exists
    r_check = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?slug={slug}&status=any", auth=auth, headers=headers)
    existing = r_check.json() if r_check.status_code == 200 else []
    
    payload = {
        "title": page_info["title"],
        "slug": slug,
        "content": page_info["content"],
        "status": "publish",
        "comment_status": "closed",
        "ping_status": "closed",
    }
    
    if existing:
        page_id = existing[0]["id"]
        print(f"Updating existing page {slug} (ID: {page_id})...")
        r = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{page_id}", auth=auth, headers=headers, json=payload)
    else:
        print(f"Creating new page {slug}...")
        r = requests.post(f"{WP_URL}/wp-json/wp/v2/pages", auth=auth, headers=headers, json=payload)
        
    if r.status_code in [200, 201]:
        data = r.json()
        print(f"Success! {slug} page published: ID {data['id']}, URL {data['link']}")
        created_pages.append(data)
    else:
        print(f"Failed to publish {slug}: {r.status_code} {r.text[:300]}")

# Now add both to Footer Menu (ID 414)
footer_menu_id = 414
print("\nAdding items to Footer Menu...")
for p in created_pages:
    menu_item_payload = {
        "title": p["title"]["rendered"],
        "url": p["link"],
        "menus": footer_menu_id,
        "object": "page",
        "object_id": p["id"],
        "type": "post_type",
        "status": "publish",
    }
    r_item = requests.post(f"{WP_URL}/wp-json/wp/v2/menu-items", auth=auth, headers=headers, json=menu_item_payload)
    print(f"Menu item for {p['slug']}: status {r_item.status_code}")

# Verification: Fetch both URLs directly from the web
print("\n--- LIVE VERIFICATION ---")
for p in created_pages:
    url = p["link"]
    resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    print(f"URL: {url}")
    print(f"  HTTP Status: {resp.status_code}")
    
    # Check robots meta
    has_noindex = False
    robots_meta = re.findall(r'<meta\s+name=["\']robots["\']\s+content=["\']([^"\']+)["\']', resp.text, re.IGNORECASE)
    x_robots = resp.headers.get("X-Robots-Tag", "")
    print(f"  meta name='robots': {robots_meta}")
    print(f"  X-Robots-Tag: {x_robots}")
    if any("noindex" in m.lower() for m in robots_meta) or "noindex" in x_robots.lower():
        has_noindex = True
    print(f"  Indexable (No noindex): {not has_noindex}")
