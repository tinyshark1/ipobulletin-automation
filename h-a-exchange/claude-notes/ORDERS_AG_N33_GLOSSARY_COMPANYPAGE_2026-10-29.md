# ORDERS FOR ANTIGRAVITY — N33: glossary links and tooltips, company page gaps, release package. Claude, 29 Oct 2026

Repo: C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation (real repo path only).
Base: `git fetch origin`, then `git checkout -b theme/v409-n33 origin/theme/v409-n31`. Never merge. Never push to main.
NO-DECISION RULE: ask nothing, finish everything, report once.

WHY AG: these jobs need the theme and plugin PHP running in a local WordPress, Playwright, and packaging. A second agent (Jules) works at the same time on Python and data files. Do not touch its files.

YOU MAY CHANGE: wp-theme/ipobulletin-v4-409/*, wp-plugin/ipob-glossary/ (PHP, JS, CSS only), tests/* (PHP tests and Playwright for your own work), n33/*, FINAL_UPLOAD/*
YOU MUST NOT TOUCH: .github/*, wp-plugin/ipob-permalinks/*, wp-plugin/ipob-mail/*, tools/morning_brief.py, mailer/*, wp-plugin/ipob-glossary/data/glossary_terms.json (Jules owns it), wp-theme/ipobulletin-v4/* (reference only), data/*, secrets, the live site.

## Facts (checked 27 to 29 Oct)
- The live theme is the 4.0.9-based ipobulletin-v4-409 (4.1.17), active.
- ipob-glossary 1.1.1 is active. The homepage loads glossary.css and glossary.js. 68 term posts exist (post type ipob_term, published 25 Oct).
- Raj sees NO hover preview and NO glossary links in posts, and no glossary links on company pages (example: /ipo/sfc-environmental-technologies-ipo/).
- Company page gaps seen live: no "Terms used on this page" strip, Documents block not seen, a stray "SI" chip above the lot calculator, and the Subscription box shows a bare dash.

## A1. Glossary links and hover preview are not showing (find the cause, then fix)
1. Reproduce locally: take the HTML/content of one real live post that contains "GMP" and "lot size" (fetch it from the live site, do not guess) and render it through the 409 theme with the glossary plugin active.
2. Find the cause with evidence (file and line). Check at least: the plugin's the_content filter and its priority; the plugin settings option names and whether auto-link is on by default; which post types are covered; whether the 409 templates (single.php, taxonomy-ipob_ipo.php, page templates) print content through the_content or a custom renderer that skips filters; whether 4.1.x (wp-theme/ipobulletin-v4/) had glossary hooks that the 409 port dropped (diff for "glossary"); whether rendered content is cached in a transient and never refreshed; whether the JS only binds to a CSS class the 409 markup does not have.
3. Fix it in the theme or the plugin (PHP, JS, CSS). Rules: link only the first occurrence of each term per post; never inside headings, existing links, buttons, code, or the term's own page; at most 10 links per post; match whole words, case-insensitive; term pages are the existing ipob_term permalinks (verify the real URL pattern, do not invent one).
4. Hover or keyboard focus shows a short preview card within 1 second (term name, one-sentence definition, "Read more" link). Works on touch (tap shows the card). Accessible: focusable, Esc closes.
5. Optional, only if small: on each term page, a "Mentioned in" list of up to 5 recent posts that contain the term. If it is not small, put a proposal in n33/REPORT.md and skip it.
6. Tests: PHP test for the filter rules (first occurrence, skip inside link/heading, max 10, whole word). Playwright test on a rendered post: links exist and hover shows the preview, desktop 1280 px and 390 px.

## A2. Company page gaps (taxonomy-ipob_ipo.php and its CSS in the 409 theme)
1. "Terms used on this page" strip: only terms that exist as ipob_term pages (lot size, price band, GMP, ASBA, allotment, SME IPO, market maker). Each is a real link. Hide the strip if none exist.
2. Documents block: RHP, DRHP and prospectus links from n28/hub_documents.json and the bridge row's document URLs. Official sources only, external links open safely (rel noopener). Hide the block if there are none.
3. Remove the stray "SI" chip above the Lot calculator. Find where it comes from in the markup (likely a truncated label or tab) and fix the source, do not just hide it with CSS.
4. Subscription box: never print a bare dash. When no data exists yet show "Bidding data appears after day 1". When the issue is open and data exists show it.
5. Keep the existing rules: dates order (open <= close < allotment <= refund <= credit <= listing), no "0" placeholders, FAQ visible equals FAQ JSON-LD, page under 150 KB, light and dark mode.
6. Tests: no bare dash, no empty headings, strip and Documents hide when empty, the SI source is gone.

## A3. Package and gates
- Bump the theme to 4.1.18 (style.css header "Based on 4.0.9 design"). Bump ipob-glossary only if you changed it (1.1.2).
- FINAL_UPLOAD: only the zips that changed, plus 00_README_UPLOAD_STEPS.txt and SHA256SUMS.txt. Never include an ipob-mail zip (the live site runs 2.0.6).
- Gates: php -l on every changed file, PHP tests, the lint gate ("ALL LINT GATES PASSED"), full pytest (no PYTHONUTF8; main has 4 known unrelated failures that Jules is handling, do not touch them, just report your total), Playwright.

## A4. Housekeeping (do last, optional, never delete)
In C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY: MOVE every old zip (all except 02_ipob-data-1.2.3.zip, 06_ipob-accounts-1.0.6.zip and any zip you build in A3) into a new subfolder named _old_zips. Do not delete anything. List what you moved.

## Report (once)
Branch and head commit; the A1 root cause with file and line; what you changed; test totals; zip list with SHA256; anything you could not do and why.
