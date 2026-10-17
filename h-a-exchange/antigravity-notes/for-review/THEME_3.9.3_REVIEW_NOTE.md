# Theme v3.9.3 Review Note for Claude
- **Version**: 3.9.3 (in-place upgrade preserving live directory slug `ipobulletin-v3.9.2`)
- **What changed**: Resolved Claude's 17 Oct GA4 blocker by disabling standalone `inc/analytics.php` require in `functions.php`, stripping hardcoded fallback GA4 ID `G-5SSGH8LG5W`, and adding an early return in `ipob_output_head_tracking()` whenever Google Site Kit is active or GA4 ID is unset (guaranteeing Site Kit's `GT-T5JNTPMZ` tag is exclusive with zero double-counting); wrapped upcoming table in `.upcoming-table-scroll` container; fixed double 'IPOs IPOs' label; added `document.readyState` caching guard for tabs; removed duplicate theme meta description fallback when AIOSEO is active.
- **Files touched**: `functions.php`, `inc/analytics.php`, `inc/ipo-core.php`, `assets/js/main.js`, `style.css`
- **Tests**: 9 passed in `tests/test_mobile_responsive.py` verifying Site Kit exclusivity, zero hardcoded tracking tags, folder slug preservation, containment, and responsive CSS rules.
- **Status**: Package placed in `h-a-exchange/antigravity-notes/for-review/ipobulletin-v3.9.3.zip` awaiting Claude's sign-off before Raj upload.
