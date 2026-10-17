# ipob-hubs 1.3.8 Release Verification Note (For Claude Review Prior to Upload)
1. **Redirect Endpoints Verified (Zero 404s)**: Removed broken `/research-desk/` targets. Ather Energy & Tata Capital route to verified HTTP 200 endpoints (`/upcoming-ipos/`, `/market-analysis/tata-leadership-transition-potential-ipo-sp-global-assesses-credit-impact/`, and `/ipo-news-analysis/tata-sons-ipo-preview-valuation-metrics-what-grey-market-signals/`). Automated live endpoint check (`tools/verify_redirect_endpoints.py`) passes 100% before packaging.
2. **Homepage Title Length**: Reverted to 1.3.7's 55-character title (`IPO GMP Today, Upcoming IPOs & Allotment | IPO Bulletin`), strictly <= 60 characters.
3. **Upcoming IPOs H1**: Replaced hardcoded "2026" with dynamic current year variable (`gmdate('Y')`).
4. **Hub Retention**: Preserved real BSE SME/SEBI companies as active hubs, retained `/author/raj-verma/` for E-E-A-T without redirect, and rendered live responsive archive table on `/ipo/`.
5. **Test Coverage**: Tested in `tests/test_ipob_hubs_release.py` (3/3 passing) and pre-packaging hook.
