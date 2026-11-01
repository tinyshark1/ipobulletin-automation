#!/usr/bin/env python3
"""
AdSense Compliance Fix for ipobulletin.com
- Updates Privacy Policy (page ID 3) with Google AdSense/Analytics disclosures
- Creates/updates WPCode cookie consent banner snippet
"""

import os
import sys
import json
import requests
from requests.auth import HTTPBasicAuth
from datetime import date

WP_URL = os.environ["WORDPRESS_URL"].rstrip("/")
WP_USER = os.environ["WORDPRESS_USERNAME"]
WP_PASS = os.environ["WORDPRESS_APP_PASSWORD"]
AUTH = HTTPBasicAuth(WP_USER, WP_PASS)
HEADERS = {"Content-Type": "application/json"}

TODAY = date.today().strftime("%B %d, %Y")

PRIVACY_POLICY_HTML = f"""<!-- Last Updated: {TODAY} -->
<p><em>Last updated: {TODAY}</em></p>

<p>This Privacy Policy explains how IPO Bulletin ("we", "us", or "our") collects, uses, and protects information when you visit ipobulletin.com or subscribe to our email digest. By using this website you agree to the practices described here.</p>

<hr/>

<h2>1. Information We Collect</h2>
<p><strong>Subscriber data:</strong> If you subscribe to our Morning Brief or email digest, we collect your email address.</p>
<p><strong>Usage data:</strong> We automatically collect technical information such as browser type, pages visited, approximate location, and time spent on pages. This is collected through cookies and analytics tools (see Sections 3 and 4).</p>
<p><strong>Contact data:</strong> If you contact us, we retain your message and email address to respond.</p>

<h2>2. How We Use It</h2>
<ul>
<li>To send the email digest you signed up for</li>
<li>To understand which content is useful and improve the site</li>
<li>To serve relevant advertisements (see Section 4)</li>
<li>To keep the site secure and prevent abuse</li>
</ul>
<p>We do not sell your personal data to third parties.</p>

<h2>3. Cookies</h2>
<p>We use cookies and similar tracking technologies to operate and improve the site. Cookies fall into these categories:</p>
<ul>
<li><strong>Essential cookies:</strong> Required for the site to function (e.g., session cookies). Cannot be disabled.</li>
<li><strong>Analytics cookies:</strong> We use <strong>Google Analytics</strong> to understand how visitors use the site. Google Analytics sets cookies that collect anonymised information about page views and traffic sources. <a href="https://tools.google.com/dlpage/gaoptout" target="_blank" rel="noopener">You can opt out of Google Analytics here.</a></li>
<li><strong>Advertising cookies:</strong> We use <strong>Google AdSense</strong> to display advertisements. Google and its partners use cookies to serve ads based on your prior visits to this and other websites. <a href="https://g.co/adsettings" target="_blank" rel="noopener">You can opt out of personalised ads at g.co/adsettings.</a></li>
<li><strong>Preference cookies:</strong> Remember your consent choices on this site.</li>
</ul>
<p>You can manage or disable cookies in your browser settings at any time. Disabling cookies may limit some site functionality.</p>

<h2>4. Advertising &mdash; Google AdSense</h2>
<p>IPO Bulletin uses <strong>Google AdSense</strong> to display advertisements. Google AdSense is a service provided by Google LLC, 1600 Amphitheatre Parkway, Mountain View, CA 94043, USA.</p>
<ul>
<li>Google uses cookies (including the DoubleClick cookie) to serve ads based on your interests and prior browsing activity.</li>
<li>Google may share data with its advertising partners to deliver personalised ads.</li>
<li>You can opt out of personalised advertising by visiting <a href="https://g.co/adsettings" target="_blank" rel="noopener">Google's Ads Settings</a>.</li>
<li>You can also opt out via the Network Advertising Initiative at <a href="https://www.networkadvertising.org/managing/opt_out.asp" target="_blank" rel="noopener">networkadvertising.org</a>.</li>
<li>For more information on how Google uses data from sites that use its services, visit <a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener">Google's Partner Sites policy</a>.</li>
</ul>

<h2>5. Third-Party Services</h2>
<p>The site integrates with the following third-party services, each with their own privacy policy:</p>
<ul>
<li><strong>Google Analytics</strong> &mdash; web analytics (<a href="https://policies.google.com/privacy" target="_blank" rel="noopener">Google Privacy Policy</a>)</li>
<li><strong>Google AdSense</strong> &mdash; advertising (<a href="https://policies.google.com/privacy" target="_blank" rel="noopener">Google Privacy Policy</a>)</li>
<li><strong>News APIs and market data providers</strong> &mdash; IPO data, GMP figures, and news headlines sourced from public filings and third-party APIs</li>
</ul>

<h2>6. Your Rights</h2>
<p>Depending on your location, you may have the following rights:</p>
<ul>
<li><strong>EU/UK (GDPR / UK GDPR):</strong> Right to access, rectify, erase, restrict processing, data portability, and to object. You may also lodge a complaint with your local supervisory authority.</li>
<li><strong>California (CCPA):</strong> Right to know what personal data is collected, right to delete, and right to opt out of sale. We do not sell personal data.</li>
<li><strong>India (DPDP Act):</strong> Right to access, correct, and erase your personal data; right to grievance redressal.</li>
</ul>
<p>To exercise any right, email <a href="mailto:compliance@ipobulletin.com">compliance@ipobulletin.com</a>.</p>

<h2>7. Data Retention</h2>
<p>Subscriber email addresses are retained until you unsubscribe. Usage/analytics data is retained per Google's standard retention periods (default 14 months for Google Analytics). Contact messages are retained for up to 2 years.</p>

<h2>8. International Transfers</h2>
<p>Data processed by Google Analytics and Google AdSense may be transferred to and stored on servers in the United States. Google maintains Standard Contractual Clauses for GDPR-compliant transfers.</p>

<h2>9. Children's Privacy</h2>
<p>This site is not directed at children under 13. We do not knowingly collect data from children.</p>

<h2>10. Financial Content Disclaimer</h2>
<p>IPO Bulletin is <strong>not registered with SEBI</strong> as an Investment Adviser, Research Analyst, Stockbroker, or Portfolio Manager. All content &mdash; including IPO reviews, GMP figures, and market commentary &mdash; is for informational purposes only and does not constitute investment advice. Always consult a SEBI-registered adviser before making investment decisions.</p>

<h2>11. Affiliate Disclosure</h2>
<p>Some "Apply Now" or broker links on this site are affiliate links. IPO Bulletin may earn a referral fee if you open an account through these links, at no additional cost to you. This does not influence our editorial content.</p>

<h2>12. Policy Updates</h2>
<p>We may update this policy from time to time. The "Last Updated" date at the top of this page reflects the most recent revision. Continued use of the site after an update constitutes acceptance of the revised policy.</p>

<h2>13. Contact &amp; Grievances</h2>
<p><strong>Privacy enquiries:</strong> <a href="mailto:compliance@ipobulletin.com">compliance@ipobulletin.com</a></p>
<p><strong>Grievance Officer (India &mdash; DPDP / IT Act):</strong><br/>
Chandni K Verma<br/>
IPO Bulletin, Kenduadih, near Kusunda Post Office, Dhanbad, Jharkhand 828116, India<br/>
<a href="mailto:grievance@ipobulletin.com">grievance@ipobulletin.com</a><br/>
Complaints acknowledged within 24 hours; resolved within 15 days.</p>
"""

COOKIE_BANNER_HTML = """<!-- IPO Bulletin Cookie Consent Banner v1.0 -->
<style>
#ipob-cookie-banner{position:fixed;bottom:0;left:0;right:0;background:#1a1a2e;color:#e0e0e0;padding:14px 20px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;font-size:14px;line-height:1.5;z-index:99999;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;box-shadow:0 -2px 8px rgba(0,0,0,0.3)}
#ipob-cookie-banner a{color:#6eb5ff;text-decoration:underline}
#ipob-cookie-banner .ipob-cb{display:flex;gap:10px;flex-shrink:0}
#ipob-cookie-banner button{padding:8px 18px;border:none;border-radius:4px;font-size:13px;font-weight:600;cursor:pointer;white-space:nowrap}
#ipob-ca{background:#e63946;color:#fff}#ipob-cd{background:transparent;color:#aaa;border:1px solid #555!important}
#ipob-ca:hover{background:#c1121f}#ipob-cd:hover{color:#fff;border-color:#999!important}
@media(max-width:600px){#ipob-cookie-banner{flex-direction:column;text-align:center}#ipob-cookie-banner .ipob-cb{justify-content:center}}
</style>
<div id="ipob-cookie-banner" role="dialog" aria-label="Cookie consent" style="display:none">
  <div style="flex:1;min-width:200px">We use cookies for analytics &amp; personalised ads (Google AdSense/Analytics). <a href="/privacy-policy/">Privacy Policy</a> &middot; <a href="https://g.co/adsettings" target="_blank" rel="noopener">Opt out of personalised ads</a></div>
  <div class="ipob-cb">
    <button id="ipob-cd" onclick="ipobCC('decline')">Decline non-essential</button>
    <button id="ipob-ca" onclick="ipobCC('accept')">Accept cookies</button>
  </div>
</div>
<script>
(function(){
  window.dataLayer=window.dataLayer||[];
  function gtag(){dataLayer.push(arguments);}
  var s=localStorage.getItem('ipob_cc');
  var g=s==='accept'?'granted':'denied';
  gtag('consent',s?'default':'default',{ad_storage:g,ad_user_data:g,ad_personalization:g,analytics_storage:g,wait_for_update:s?0:2000});
  window.ipobCC=function(c){
    localStorage.setItem('ipob_cc',c);
    var v=c==='accept'?'granted':'denied';
    gtag('consent','update',{ad_storage:v,ad_user_data:v,ad_personalization:v,analytics_storage:v});
    var b=document.getElementById('ipob-cookie-banner');if(b)b.style.display='none';
  };
  document.addEventListener('DOMContentLoaded',function(){
    if(!localStorage.getItem('ipob_cc')){var b=document.getElementById('ipob-cookie-banner');if(b)b.style.display='flex';}
  });
})();
</script>"""


def update_privacy_policy():
    url = f"{WP_URL}/wp-json/wp/v2/pages/3"
    payload = {"content": PRIVACY_POLICY_HTML, "status": "publish"}
    r = requests.post(url, auth=AUTH, headers=HEADERS, json=payload, timeout=30)
    if r.status_code in (200, 201):
        print(f"[OK] Privacy Policy updated — {r.json().get('link', '')}")
        return True
    else:
        print(f"[FAIL] Privacy Policy: HTTP {r.status_code} — {r.text[:300]}")
        return False


def upsert_cookie_banner():
    base = f"{WP_URL}/wp-json/wpcode/v1/snippets"
    r = requests.get(base, auth=AUTH, timeout=20)
    snippet_id = None
    if r.status_code == 200:
        for s in r.json():
            name = s.get("name", "").lower()
            if "cookie" in name or "consent" in name or "adsense" in name:
                snippet_id = s["id"]
                print(f"[INFO] Updating existing snippet ID {snippet_id}")
                break

    payload = {
        "name": "IPO Bulletin — Cookie Consent Banner",
        "code": COOKIE_BANNER_HTML,
        "code_type": "html",
        "location": "site_wide_footer",
        "active": True,
        "priority": 5,
    }

    if snippet_id:
        endpoint = f"{base}/{snippet_id}"
        r2 = requests.post(endpoint, auth=AUTH, headers=HEADERS, json=payload, timeout=30)
    else:
        r2 = requests.post(base, auth=AUTH, headers=HEADERS, json=payload, timeout=30)

    if r2.status_code in (200, 201):
        print(f"[OK] Cookie consent banner snippet active (WPCode REST API)")
        return True
    else:
        print(f"[WARN] WPCode API returned {r2.status_code}: {r2.text[:200]}")
        # Save the banner to a file for manual WPCode entry as fallback
        with open("adsense-compliance-banner.html", "w") as f:
            f.write(COOKIE_BANNER_HTML)
        print("[INFO] Banner HTML saved to adsense-compliance-banner.html for manual WPCode entry")
        return False


def main():
    print("=== AdSense Compliance Fix ===")
    print(f"Target: {WP_URL}")
    print(f"Date:   {TODAY}\n")

    ok1 = update_privacy_policy()
    ok2 = upsert_cookie_banner()

    if not ok1:
        print("\n[ERROR] Privacy policy update failed — check WP credentials")
        sys.exit(1)

    print("\n=== Summary ===")
    print(f"Privacy Policy:    {'UPDATED' if ok1 else 'FAILED'}")
    print(f"Cookie Banner:     {'ACTIVE via WPCode' if ok2 else 'SAVED as file (needs manual WPCode entry)'}")


if __name__ == "__main__":
    main()
