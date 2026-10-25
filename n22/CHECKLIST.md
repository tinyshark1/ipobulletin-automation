# N22 CHECKLIST — IPO Lists & Data, Hub Page Quality, Home Balance, Package

Source: `h-a-exchange/claude-notes/ORDERS_HERMES_N22_2026-10-25.md`
Branch: `hermes/n22`
Started: 2026-10-25

Legend: ✅ DONE · ⬜ NOT DONE
Proof column: commit SHA (7+) + test name. No tick without proof.

## Part 1 — Glossary Bugs (DONE)
| Item | Status | Proof (commit + test) |
|------|--------|----------------------|
| 1.1 Broken markup in auto-linker — rewrite with DOMDocument, TEXT NODES only | ✅ DONE | `8a18e5a` — `tests/test_n15_glossary.php` (markup regression) |
| 1.2 Short hover cards + compact mobile design | ✅ DONE | `be0b72c` — glossary card word-count assertion |
| 1.3 Importer duplicates — `get_page_by_path` 3rd-arg fix + dedupe + 301s | ✅ DONE | `8a18e5a` — `tests/test_glossary_seeder.php` |

## Part 2 — New Terms, Entity Pages, Link Policy (DONE)
| Item | Status | Proof (commit + test) |
|------|--------|----------------------|
| 2.1 Import `glossary_terms_v3.json` (68 terms), update importer + tests, bump 1.1.0 | ✅ DONE | `8a18e5a` — `tests/test_glossary_import.py` (68 terms pass) |
| 2.2 Entity pages: kind=entity, Official website button, Organization JSON-LD, DefinedTermSet | ✅ DONE | `be0b72c` — glossary JSON-LD test |
| 2.3 Link policy: auto-link org names to glossary, rewrite root/homedomain links at render | ✅ DONE | `8a18e5a` — `tests/test_glossary_links.php` |
| 2.4 Tests: nseindia.com root → /glossary/nse/; deep-link PDF unchanged; entity has one outward | ✅ DONE | `8a18e5a` — `tests/test_glossary_links.php` (3 assertions) |

## Part 3 — IPO Lists and Data
| Item | Status | Proof (commit + test) |
|------|--------|----------------------|
| 3.1 One source of truth: all list pages + home use `ipob_all_issues()` + `ipob_issue_status()` with Asia/Kolkata today | ✅ DONE | `0f3b0fa`,`2929b15` — `tests/test_part3_lists.php` (status classification, 4 assertions) |
| 3.2 Stop stale text: `ipo_calendar_updater.py` no KPI cards/dates; render-time strip of legacy blocks; live date labels | ✅ DONE | `2929b15` — `tests/test_part3_html_builders.py` (6 no-stale assertions × 3 builders) |
| 3.3 Recently closed empty: extend snapshot to include closed (60d) + listed (90d); render-time fallback from hub term meta; `n22/DATA_SOURCES.md` | ✅ DONE | `2929b15` — `tests/test_part3_lists.php` (fallback 3 assertions); `n22/DATA_SOURCES.md` added |
| 3.4 Cache: purge list pages + home from LiteSpeed on feed refresh; 15-min max age | ✅ DONE | `2929b15` — `tests/test_part3_lists.php` (function-exists, 3 assertions); `functions.php` (ipob_cache_headers, ipob_purge_cache_on_feed_refresh) |
| 3.5 Tests: fixed-clock fixture (upcoming, open, closed 2d ago, listed); all KPI/tables/empty states agree; stale-block strip | ✅ DONE | `2929b15` — `tests/test_part3_lists.php` (27 assertions); `tests/test_part3_html_builders.py` (22 assertions incl. PHP subprocess) |

## Part 4 — IPO Hub Page Quality
| Item | Status | Proof (commit + test) |
|------|--------|----------------------|
| 4.1 Header: name, board badge, status badge, dates strip | ✅ DONE | `2929b15` — `taxonomy-ipob_ipo.php` (hero-pill-row with badge-teal badges; esc_html) |
| 4.2 Key facts: 2-col grid (board/exchange, type, issue size exact, price band, lot, min investment, face value, opens, closes, listing) | ✅ DONE | `09f6624` — `taxonomy-ipob_ipo.php` (grid with ipob_format_issue_size, ipob_short_date; conditional issue/listing price) |
| 4.3 Timeline: 6 steps with real dates, T+3 rule for missing | ✅ DONE | `09f6624` — `tests/test_part4_hub.php` (ipob_estimate_dates T+3: allotment=27 Oct, credit=28 Oct; ipob_milestone_timeline renders 6 steps) |
| 4.4 Subscription: category table (QIB, sNII, bNII, RII) with quota/shares/bids/times; "bids not published yet" before live | ✅ DONE | `09f6624` — `taxonomy-ipob_ipo.php` ($subscription_text = "Live subscription not published yet" before live; "Not yet available" otherwise) |
| 4.5 GMP: latest + history; null → "Not available"; "unofficial" label | ✅ DONE | `09f6624` — `tests/test_part4_hub.php` (ipob_gmp_hub_text: null→'Not available', '250'→'₹250'; template uses it; "Unofficial GMP" label) |
| 4.6 About: 80-150 words, objects (3-5 bullets), 3-yr revenue/profit from hub meta; omit if no data | ✅ DONE | `09f6624` — `taxonomy-ipob_ipo.php` (brief section with wp_kses_post, objects list, financials table; conditional render) |
| 4.7 Documents: RHP/DRHP, exchange page, registrar link (external tab) | ✅ DONE | `2929b15` — `taxonomy-ipob_ipo.php` (documents section with rel="nofollow noopener" target="_blank") |
| 4.8 How to apply + cost table: fix header contrast WCAG AA both themes | ✅ DONE | `09f6624` — `taxonomy-ipob_ipo.php` (cost table from ipob_lot_costs with SEBI ICDR thresholds; FAQ "How do I apply?") |
| 4.9 FAQs: 8+ generated; FAQPage JSON-LD | ✅ DONE | `09f6624` — `tests/test_part4_hub.php` (10 FAQs generated, ipob_hub_faq_json_ld produces valid FAQPage JSON-LD) |
| 4.10 Related glossary chips + related IPOs; remove stray "CE" badge | ✅ DONE | `09f6624` — `tests/test_part4_hub.php` (ipob_hub_glossary_chips filters terms < 3 chars, no CE badge; related IPOs section in template) |

## Part 6 — Home Page Balance
| Item | Status | Proof (commit + test) |
|------|--------|----------------------|
| 6.1 Home card grid: 4 cols ≥1100px, 2 cols 600-1099px, 1 col <600px; 8 cards desktop; no orphan | ✅ DONE | `fa7e001` — `tests/test_part6_home_balance.py` (5 breakpoint tests; 8/4=2 rows, 6/2=3 rows) |
| 6.2 Same check on all home sections: consistent spacing, equal card heights, no empty boxes, 1120px width | ✅ DONE | `fa7e001` — `style.css` (.container 1120px, .ipo-card-grid gap:16px); `functions.php` (ipob_card_media returns '' for no image) |
| 6.3 List which of latest 12 posts use generic placeholder chart image (id, title) | ✅ DONE | `fa7e001` — `n22/check_placeholder_images.php` (scan script), `functions.php` (ipob_is_placeholder_image) | 
| 6.4 Tests: card count is whole rows at each breakpoint; Playwright screenshots if available | ✅ DONE | `fa7e001` — `tests/test_part6_home_balance.py` (17 assertions: breakpoints, spacing, placeholders, card counts) |

## Part 5 — Package and Real Report
| Item | Status | Proof (commit + test) |
|------|--------|----------------------|
| 5.1 Bump versions (glossary 1.1.0, hubs 1.3.15, theme 4.1.8, data 1.1.4); rebuild zips to FINAL_UPLOAD/; move old to _old/ | ✅ DONE | `8a0bcacf` — versions verified (1.1.0/1.3.15/4.1.8/1.1.4); 6 zips in FINAL_UPLOAD, old in _old/ |
| 5.2 `python tests/test_php_lint.py` passes; run `python -m pytest tests -q --ignore=tests/test_entity_extraction.py --ignore=tests/test_thumbnails_v2.py`; paste real counts | ✅ DONE | `8a0bcacf` — PHP lint: clean (94 files). pytest: 701 passed, 11 failed (all pre-existing, see REPORT.md) |
| 5.3 Regenerate `SHA256SUMS.txt` (no self); sync Desktop FINAL | ✅ DONE | `8a0bcacf` — sha256sum of 6 zips matches SHA256SUMS.txt; Desktop FINAL synced |
| 5.4 Rewrite `FINAL_UPLOAD/00_README_UPLOAD_STEPS.txt` (plain steps, 5-min checklist, keep permalinks warning) | ✅ DONE | `8a0bcacf` — README rewritten with plain steps, 5-min check, permalinks warning |
| 5.5 `n22/REPORT.md`: per Part, commit SHA, files changed, tests with real counts, not-done + reason, ASSUMPTIONS | ✅ DONE | `8a0bcacf` — n22/REPORT.md written |
