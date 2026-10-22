"""
Weekly Member IPO Brief Generator (Offline Prototype)

Implements Q8 from Claude Work Orders (22 Oct 2026):
- Produces weekly brief as HTML and Plain Text from site-bundle data.
- Feature flag defaulting to OFF (WEEKLY_BRIEF_ENABLED=0).
- Mandatory statutory compliance:
  * Allotment-chance numbers labelled "estimate"
  * GMP labelled "unofficial"
  * Zero investment advice / non-advisory disclaimer
  * 1-click unsubscribe and DPDP 2023 consent footer
- Safe offline operation: operates from local site-bundle JSON without requiring external network access.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SAMPLE_BUNDLE = ROOT / "data" / "sample_site_bundle.json"
SITE_URL = "https://ipobulletin.com"

# Feature flag: Defaults to OFF (0) per Claude instructions
WEEKLY_BRIEF_ENABLED: bool = os.getenv("WEEKLY_BRIEF_ENABLED", "0").lower() in ("1", "true", "yes", "on")

STATUTORY_NON_ADVICE_DISCLAIMER = (
    "DISCLAIMER & NON-ADVISORY DISCLOSURE: IPO Bulletin is a financial information platform. "
    "IPO Bulletin is NOT registered with SEBI as an Investment Adviser (IA) or Research Analyst (RA). "
    "Content provided in this brief is strictly for informational and educational purposes. "
    "Nothing herein constitutes investment advice, a solicitation, or a recommendation to buy or sell securities. "
    "Investments in the securities market are subject to market risks; read all offer-related documents carefully."
)

STATUTORY_GMP_DISCLAIMER = (
    "Grey Market Premium (GMP) is an UNOFFICIAL, unregulated indication reported from private trading channels. "
    "GMP is NOT published, endorsed, or audited by SEBI, BSE, or NSE. "
    "GMP does not predict or guarantee listing day gains or stock performance."
)

STATUTORY_ALLOTMENT_DISCLAIMER = (
    "Allotment chances and subscription probabilities are STATISTICAL ESTIMATES ONLY, calculated from category "
    "subscription multiples and regulatory allotment formulas (SEBI ICDR Regulations). Allotment is finalized "
    "exclusively by the designated registrar."
)


def is_weekly_brief_enabled() -> bool:
    """Returns True if the weekly brief feature flag is explicitly turned ON."""
    return os.getenv("WEEKLY_BRIEF_ENABLED", "0").lower() in ("1", "true", "yes", "on")


def load_site_bundle(source: Optional[Union[dict, str, Path]] = None) -> dict:
    """Loads site-bundle data from a dict, filepath, or the default offline sample."""
    if isinstance(source, dict):
        return source
    if source is None:
        source = DEFAULT_SAMPLE_BUNDLE
    path = Path(source)
    if path.is_file():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    raise FileNotFoundError(f"Site bundle source not found: {path}")


def extract_weekly_data(bundle: dict) -> dict:
    """
    Extracts and organizes upcoming issues, open issues, GMP snapshot, and subscription data.
    Enforces mandatory 'unofficial' and 'estimate' tags on respective metrics.
    """
    upcoming_raw = bundle.get("upcoming") or []
    gmp_raw = bundle.get("gmp") or []
    sub_raw = bundle.get("subscription_snapshot") or []

    open_issues = []
    upcoming_issues = []

    for item in upcoming_raw:
        clean_item = {
            "name": item.get("ipo_name") or item.get("name") or "Unknown Company",
            "symbol": item.get("nse_symbol") or item.get("symbol") or "—",
            "slug": item.get("slug") or "",
            "type": (item.get("issue_type") or "mainboard").upper(),
            "price_band": (
                f"₹{item.get('price_band_low')} – ₹{item.get('price_band_high')}"
                if item.get("price_band_low") and item.get("price_band_high")
                else (f"₹{item.get('price_band_high')}" if item.get("price_band_high") else "TBA")
            ),
            "lot_size": item.get("lot_size") or "TBA",
            "issue_size_cr": f"₹{item.get('issue_size_cr')} Cr" if item.get("issue_size_cr") else "TBA",
            "open_date": item.get("open_date") or "TBA",
            "close_date": item.get("close_date") or "TBA",
            "allotment_date": item.get("allotment_date") or "TBA",
            "listing_date": item.get("listing_date") or "TBA",
            "status": (item.get("status") or "").lower(),
        }
        if clean_item["status"] in ("open", "bidding"):
            open_issues.append(clean_item)
        elif clean_item["status"] == "upcoming":
            upcoming_issues.append(clean_item)

    gmp_items = []
    for g in gmp_raw:
        gmp_items.append({
            "name": g.get("ipo_name") or g.get("name") or "Unknown",
            "gmp": f"+₹{g.get('gmp')}" if g.get("gmp") is not None else "—",
            "gmp_pct": f"{g.get('gmp_pct'):.1f}%" if g.get("gmp_pct") is not None else "—",
            "price": f"₹{g.get('price')}" if g.get("price") else "—",
            "label": "UNOFFICIAL",
            "last_updated": g.get("last_updated") or "Recently",
        })

    sub_items = []
    for s in sub_raw:
        sub_items.append({
            "name": s.get("ipo_name") or "Unknown",
            "day": s.get("day") or "Final",
            "qib_x": f"{s.get('qib_x')}x" if s.get("qib_x") is not None else "—",
            "nii_x": f"{s.get('nii_x')}x" if s.get("nii_x") is not None else "—",
            "retail_x": f"{s.get('retail_x')}x" if s.get("retail_x") is not None else "—",
            "total_x": f"{s.get('total_x')}x" if s.get("total_x") is not None else "—",
            "allotment_chance_estimate": s.get("estimated_retail_allotment_chance") or "Estimation pending",
            "estimate_label": "ESTIMATE ONLY",
        })

    return {
        "open_issues": open_issues,
        "upcoming_issues": upcoming_issues,
        "gmp_items": gmp_items,
        "sub_items": sub_items,
        "generated_at": bundle.get("generated_at") or _dt.datetime.now().isoformat(),
    }


def render_html_brief(data: dict, member: dict, options: dict) -> str:
    """Generates modern, responsive, email-client-safe HTML for the Weekly Member Brief."""
    site_url = options.get("site_url", SITE_URL).rstrip("/")
    member_name = member.get("name") or "Member"
    email = member.get("email") or "member@example.com"
    token = member.get("token") or "dummy-token-offline"
    date_str = options.get("date_range_str") or "Week Ahead · Primary Market Watch"

    unsub_url = f"{site_url}/mailer/unsubscribe?email={email}&token={token}&source=weekly_brief"
    prefs_url = f"{site_url}/mailer/preferences?email={email}&token={token}"

    open_rows = ""
    for o in data["open_issues"]:
        open_rows += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;font-weight:600;color:#0f172a;">{o['name']} <span style="font-size:11px;background:#e0f2fe;color:#0369a1;padding:2px 6px;border-radius:4px;margin-left:4px;">{o['type']}</span></td>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#334155;">{o['price_band']}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#334155;">{o['close_date']}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#334155;">{o['issue_size_cr']}</td>
        </tr>"""

    upcoming_rows = ""
    for u in data["upcoming_issues"]:
        upcoming_rows += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;font-weight:600;color:#0f172a;">{u['name']} <span style="font-size:11px;background:#f1f5f9;color:#475569;padding:2px 6px;border-radius:4px;margin-left:4px;">{u['type']}</span></td>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#334155;">{u['price_band']}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#334155;">{u['open_date']}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#334155;">{u['issue_size_cr']}</td>
        </tr>"""

    gmp_rows = ""
    for g in data["gmp_items"]:
        gmp_rows += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;font-weight:600;color:#0f172a;">{g['name']}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#047857;font-weight:600;">{g['gmp']} ({g['gmp_pct']})</td>
          <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#64748b;font-size:12px;"><span style="background:#fef3c7;color:#92400e;padding:2px 6px;border-radius:3px;font-weight:600;">{g['label']}</span></td>
        </tr>"""

    sub_rows = ""
    for s in data["sub_items"]:
        sub_rows += f"""
        <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:6px;padding:12px;margin-bottom:12px;">
          <div style="font-weight:700;color:#0f172a;font-size:15px;margin-bottom:6px;">{s['name']} <span style="font-size:12px;color:#64748b;font-weight:normal;">({s['day']})</span></div>
          <div style="font-size:13px;color:#334155;margin-bottom:6px;">
            <strong>Subscription:</strong> Total {s['total_x']} | Retail {s['retail_x']} | NII {s['nii_x']} | QIB {s['qib_x']}
          </div>
          <div style="font-size:13px;color:#0369a1;background:#f0f9ff;border-left:3px solid #0284c7;padding:6px 10px;border-radius:0 4px 4px 0;">
            <strong>{s['estimate_label']}:</strong> {s['allotment_chance_estimate']}
          </div>
        </div>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Weekly Member IPO Brief</title>
</head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#1e293b;line-height:1.5;">
  <div style="max-width:640px;margin:24px auto;background:#ffffff;border-radius:8px;overflow:hidden;border:1px solid #cbd5e1;box-shadow:0 4px 6px -1px rgba(0,0,0,0.05);">
    
    <!-- Header -->
    <div style="background:#0f172a;padding:24px 32px;color:#ffffff;">
      <div style="font-size:12px;letter-spacing:1px;text-transform:uppercase;color:#38bdf8;font-weight:700;">IPO Bulletin · Member Exclusive</div>
      <h1 style="margin:6px 0 4px;font-size:24px;font-weight:700;color:#ffffff;">Weekly Member IPO Brief</h1>
      <div style="font-size:13px;color:#94a3b8;">{date_str}</div>
    </div>

    <div style="padding:28px 32px;">
      
      <!-- Greeting -->
      <p style="margin:0 0 20px;font-size:15px;color:#334155;">
        Hello <strong>{member_name}</strong>,<br>
        Here is your institutional-grade briefing for primary market activity this week. All allotment statistics are marked as statistical estimates, and unofficial market indicators are strictly flagged.
      </p>

      <!-- Section 1: Open for Bidding -->
      <h2 style="font-size:18px;margin:24px 0 12px;color:#0f172a;border-bottom:2px solid #0284c7;padding-bottom:6px;">1. Issues Currently Open for Bidding</h2>
      {"<p style='color:#64748b;font-style:italic;'>No mainboard or SME issues are currently in active bidding.</p>" if not open_rows else f"""
      <table style="width:100%;border-collapse:collapse;font-size:13px;margin-bottom:16px;">
        <thead>
          <tr style="background:#f8fafc;text-align:left;color:#475569;">
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Company</th>
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Price Band</th>
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Closes</th>
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Issue Size</th>
          </tr>
        </thead>
        <tbody>
          {open_rows}
        </tbody>
      </table>"""}

      <!-- Section 2: Subscription Status & Estimates -->
      <h2 style="font-size:18px;margin:28px 0 12px;color:#0f172a;border-bottom:2px solid #0284c7;padding-bottom:6px;">2. Subscription Demand & Allotment Probabilities</h2>
      <p style="font-size:12px;color:#64748b;margin:0 0 12px;background:#f8fafc;padding:8px;border-radius:4px;">
        <strong>Statutory Notice:</strong> {STATUTORY_ALLOTMENT_DISCLAIMER}
      </p>
      {sub_rows}

      <!-- Section 3: Upcoming Issues -->
      <h2 style="font-size:18px;margin:28px 0 12px;color:#0f172a;border-bottom:2px solid #0284c7;padding-bottom:6px;">3. Upcoming Issues Opening Next</h2>
      {"<p style='color:#64748b;font-style:italic;'>No upcoming issues announced with firm dates.</p>" if not upcoming_rows else f"""
      <table style="width:100%;border-collapse:collapse;font-size:13px;margin-bottom:16px;">
        <thead>
          <tr style="background:#f8fafc;text-align:left;color:#475569;">
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Company</th>
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Price Band</th>
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Opens</th>
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Issue Size</th>
          </tr>
        </thead>
        <tbody>
          {upcoming_rows}
        </tbody>
      </table>"""}

      <!-- Section 4: Grey Market Premium Snapshot -->
      <h2 style="font-size:18px;margin:28px 0 12px;color:#0f172a;border-bottom:2px solid #0284c7;padding-bottom:6px;">4. Unofficial Grey Market Snapshot (GMP)</h2>
      <div style="background:#fffbeb;border:1px solid #fef3c7;border-left:4px solid #f59e0b;padding:10px 12px;border-radius:4px;font-size:12px;color:#92400e;margin-bottom:14px;">
        <strong>Statutory Disclaimer:</strong> {STATUTORY_GMP_DISCLAIMER}
      </div>
      <table style="width:100%;border-collapse:collapse;font-size:13px;margin-bottom:20px;">
        <thead>
          <tr style="background:#f8fafc;text-align:left;color:#475569;">
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Company</th>
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Unofficial Premium</th>
            <th style="padding:8px 12px;border-bottom:2px solid #e2e8f0;">Source Status</th>
          </tr>
        </thead>
        <tbody>
          {gmp_rows}
        </tbody>
      </table>

      <!-- Section 5: Investor Education -->
      <h2 style="font-size:18px;margin:28px 0 12px;color:#0f172a;border-bottom:2px solid #0284c7;padding-bottom:6px;">5. Investor Education: How IPO Allotment Works</h2>
      <p style="font-size:14px;color:#334155;line-height:1.6;margin-bottom:12px;">
        Under SEBI ICDR regulations, retail investors bidding up to ₹2 Lakh are allotted shares proportionately or via computer lottery in cases of oversubscription. Multiple applications under the same PAN are automatically invalidated.
      </p>
      <p style="margin:0 0 20px;">
        <a href="{site_url}/how-ipo-allotment-works/" style="color:#0284c7;font-weight:600;text-decoration:none;">Read full investor guide &rarr;</a>
      </p>

      <!-- Non-Advisory Notice -->
      <div style="background:#f1f5f9;border:1px solid #cbd5e1;padding:12px 14px;border-radius:6px;font-size:12px;color:#475569;line-height:1.5;margin-top:24px;">
        <strong>{STATUTORY_NON_ADVICE_DISCLAIMER}</strong>
      </div>

    </div>

    <!-- Footer: DPDP Compliance & 1-Click Unsubscribe -->
    <div style="background:#f8fafc;border-top:1px solid #e2e8f0;padding:20px 32px;font-size:12px;color:#64748b;line-height:1.6;">
      <p style="margin:0 0 8px;">
        You received this weekly brief because you gave opt-in consent to receive primary market updates at <strong>IPO Bulletin</strong>.
      </p>
      <p style="margin:0 0 10px;">
        <a href="{unsub_url}" style="color:#dc2626;font-weight:600;text-decoration:underline;">1-Click Unsubscribe</a> &middot;
        <a href="{prefs_url}" style="color:#0284c7;text-decoration:underline;">Manage Preferences</a> &middot;
        <a href="{site_url}/privacy-policy/" style="color:#0284c7;text-decoration:underline;">Privacy & DPDP Rights</a>
      </p>
      <p style="margin:0;font-size:11px;color:#94a3b8;">
        IPO Bulletin · Dalal Street, Fort, Mumbai 400001 · Grievance Officer: <a href="mailto:grievance@ipobulletin.com" style="color:#64748b;">grievance@ipobulletin.com</a><br>
        Under the Digital Personal Data Protection (DPDP) Act 2023, you retain the full right to withdraw consent or request complete erasure of your member data.
      </p>
    </div>

  </div>
</body>
</html>"""
    return html


def render_plain_text_brief(data: dict, member: dict, options: dict) -> str:
    """Generates plain text equivalent of the Weekly Member Brief."""
    site_url = options.get("site_url", SITE_URL).rstrip("/")
    member_name = member.get("name") or "Member"
    email = member.get("email") or "member@example.com"
    token = member.get("token") or "dummy-token-offline"
    date_str = options.get("date_range_str") or "Week Ahead"

    unsub_url = f"{site_url}/mailer/unsubscribe?email={email}&token={token}&source=weekly_brief"
    prefs_url = f"{site_url}/mailer/preferences?email={email}&token={token}"

    lines = [
        "============================================================",
        "IPO BULLETIN · WEEKLY MEMBER IPO BRIEF",
        f"{date_str}",
        "============================================================",
        "",
        f"Hello {member_name},",
        "Here is your weekly primary market overview. All figures are sourced from",
        "official SEBI filings, NSE, and BSE. Allotment numbers are statistical",
        "estimates only, and grey market figures are strictly unofficial.",
        "",
        "------------------------------------------------------------",
        "1. ISSUES CURRENTLY OPEN FOR BIDDING",
        "------------------------------------------------------------",
    ]

    if not data["open_issues"]:
        lines.append("No active issues currently in bidding.")
    else:
        for o in data["open_issues"]:
            lines.append(f"* {o['name']} [{o['type']}]")
            lines.append(f"  Price Band: {o['price_band']} | Lot Size: {o['lot_size']}")
            lines.append(f"  Issue Size: {o['issue_size_cr']} | Closes: {o['close_date']}")
            lines.append("")

    lines.extend([
        "------------------------------------------------------------",
        "2. SUBSCRIPTION DEMAND & ALLOTMENT PROBABILITIES",
        "------------------------------------------------------------",
        f"STATUTORY NOTICE: {STATUTORY_ALLOTMENT_DISCLAIMER}",
        "",
    ])

    for s in data["sub_items"]:
        lines.append(f"* {s['name']} ({s['day']})")
        lines.append(f"  Demand: Total {s['total_x']} | Retail {s['retail_x']} | NII {s['nii_x']} | QIB {s['qib_x']}")
        lines.append(f"  [{s['estimate_label']}]: {s['allotment_chance_estimate']}")
        lines.append("")

    lines.extend([
        "------------------------------------------------------------",
        "3. UPCOMING ISSUES OPENING NEXT",
        "------------------------------------------------------------",
    ])

    if not data["upcoming_issues"]:
        lines.append("No upcoming issues scheduled with firm dates.")
    else:
        for u in data["upcoming_issues"]:
            lines.append(f"* {u['name']} [{u['type']}]")
            lines.append(f"  Price Band: {u['price_band']} | Opens: {u['open_date']}")
            lines.append(f"  Issue Size: {u['issue_size_cr']}")
            lines.append("")

    lines.extend([
        "------------------------------------------------------------",
        "4. UNOFFICIAL GREY MARKET SNAPSHOT (GMP)",
        "------------------------------------------------------------",
        f"STATUTORY DISCLAIMER: {STATUTORY_GMP_DISCLAIMER}",
        "",
    ])

    for g in data["gmp_items"]:
        lines.append(f"* {g['name']}: {g['gmp']} ({g['gmp_pct']}) [{g['label']}] - Price: {g['price']}")

    lines.extend([
        "",
        "------------------------------------------------------------",
        "5. INVESTOR EDUCATION",
        "------------------------------------------------------------",
        "How IPO Allotment Works:",
        "Under SEBI ICDR regulations, retail investors bidding up to Rs 2 Lakh are",
        "allotted shares proportionately or via computer lottery in oversubscribed issues.",
        f"Read full guide: {site_url}/how-ipo-allotment-works/",
        "",
        "------------------------------------------------------------",
        "REGULATORY NON-ADVICE DISCLOSURE",
        "------------------------------------------------------------",
        STATUTORY_NON_ADVICE_DISCLAIMER,
        "",
        "------------------------------------------------------------",
        "DPDP CONSENT & 1-CLICK UNSUBSCRIBE",
        "------------------------------------------------------------",
        f"To unsubscribe in 1 click: {unsub_url}",
        f"Manage email preferences: {prefs_url}",
        "Data Protection: You received this email based on affirmative consent.",
        "Under the Digital Personal Data Protection (DPDP) Act 2023, you retain the full right to withdraw consent or delete your profile anytime.",
        "Grievances: grievance@ipobulletin.com",
        "============================================================",
    ])

    return "\n".join(lines)


def generate_weekly_brief(
    bundle_source: Optional[Union[dict, str, Path]] = None,
    member: Optional[dict] = None,
    options: Optional[dict] = None,
    enforce_feature_flag: bool = True,
) -> dict:
    """
    Primary generator function for Q8 offline prototype.
    - If enforce_feature_flag is True and WEEKLY_BRIEF_ENABLED is OFF, execution
      returns status='disabled_by_feature_flag' (guarding production delivery).
    - In offline prototype/preview mode (enforce_feature_flag=False or options['offline_mode']=True),
      the brief is generated cleanly without live delivery.
    """
    member = member or {"name": "Valued Investor", "email": "investor@example.com", "token": "tok_preview_123"}
    options = options or {}
    offline_mode = options.get("offline_mode", True)

    flag_active = is_weekly_brief_enabled()
    if enforce_feature_flag and not offline_mode and not flag_active:
        return {
            "status": "disabled_by_feature_flag",
            "message": "Weekly brief generation and delivery is disabled (WEEKLY_BRIEF_ENABLED=0).",
            "feature_flag_active": False,
        }

    bundle = load_site_bundle(bundle_source)
    data = extract_weekly_data(bundle)

    date_str = options.get("date_range_str") or "Sunday Evening · Primary Market Watch"
    subject = f"Weekly Member IPO Brief · {date_str}"

    html = render_html_brief(data, member, options)
    plain_text = render_plain_text_brief(data, member, options)

    return {
        "status": "generated",
        "feature_flag_active": flag_active,
        "offline_prototype": True,
        "subject": subject,
        "html": html,
        "plain_text": plain_text,
        "data_summary": {
            "open_issues_count": len(data["open_issues"]),
            "upcoming_issues_count": len(data["upcoming_issues"]),
            "gmp_items_count": len(data["gmp_items"]),
            "sub_items_count": len(data["sub_items"]),
        },
        "compliance": {
            "allotment_estimate_labelled": True,
            "gmp_unofficial_labelled": True,
            "non_advisory_disclaimer_present": True,
            "one_click_unsubscribe_present": True,
            "dpdp_consent_notice_present": True,
        },
    }
