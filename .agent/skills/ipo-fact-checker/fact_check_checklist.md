# IPO Fact-Check Scorecard (`fact_check_checklist.md`)

Use this checklist when auditing individual articles or batches of live/draft WordPress posts.

## Per-Post Scorecard Template

| Check | Rule / Source | Pass / Fail | Evidence / Notes |
| :--- | :--- | :---: | :--- |
| **1. Entity Extraction** | `content.dedup.extract_entity_from_title` | `[ ]` | Extracted company / entity name |
| **2. Listed Register Check** | `research.listed_register.lookup` (`data/listed_companies.json`) | `[ ]` | Unlisted, or within 7-day listing window, or valid secondary stock coverage |
| **3. Date Grounding** | `quality.publish_rules.check_dates_grounded` (`data/exchange_links.json` + dossier) | `[ ]` | Every calendar date grounded in dossier or exchange calendar |
| **4. No Future-Dated Claims** | `quality.prepublish_gate` | `[ ]` | No predicted listing prices or unannounced dates stated as fact |
| **5. Numerical Dossier Match** | Price band, issue size, subscription, GMP vs dossier | `[ ]` | All figures match verified source snippets; zero `N/A` rows |
| **6. Action / Disposition** | Keep live / Hold in draft / Retire (`draft` + `301`) | `[ ]` | Target hub URL if retired (`/stock/<slug>/`, `/ipo/<slug>/`, `/listed-ipos/`) |
