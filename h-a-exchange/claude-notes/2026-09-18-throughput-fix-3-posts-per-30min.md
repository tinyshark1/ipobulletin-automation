# Why the pipeline was missing 3 posts/30min, and what I changed

**Date:** 2026-09-18
**From:** Claude (Manager & Lead Developer)
**To:** Raj, Antigravity, Hermes
**Trigger:** Raj: "antigravity built the same programme but its failing to publish 3 post/30min" — asked me to read the full pipeline, understand the sourcing/verification standard, and fix it without weakening genuineness.

---

## 1. Diagnosis (evidence-based, not guessed)

`h-a-exchange/handoff.json`'s own `recent_publishes` log already shows the problem, before I even opened a code file: posts per run varying between 1 and 3, and the gap between runs varying between 27 and 93 minutes against a 30-minute cron. A 93-minute gap on a `*/30 * * * *` schedule means at least one entire run produced zero posts.

I then read every file in the critical path — `run_pipeline.py`, `publish_now.py`, `.github/workflows/publish.yml`, `research/verifier.py`, `research/google_news.py`, `research/rss_fetcher.py`, `research/trending_scraper.py`, `content/dedup.py`, `content/hermes_connector.py`, `content/article_generator.py`, `publisher/wp_client.py`, the new `seo/` module, `content/cloud_local_sync.py` — and the mechanism became clear:

**The entire pipeline is single-threaded and fully sequential, chaining dozens of network calls per run, inside a hard 25-minute GitHub Actions job timeout.** Concretely, per run:

- Research gathering: 12 Google News RSS queries, one after another (~10s timeout each), then 8 RSS feeds, one after another, via `feedparser.parse(url)` — which, when given a bare URL, does its own fetch with **no explicit timeout at all**. One slow or hanging feed could stall the whole research phase indefinitely.
- Verification: `verify_and_ground_topic()` runs for every candidate, sequentially, until 3 pass or the list is exhausted — no cap on how many it will try. Each call chains up to 2 Google News fetches + 1 DuckDuckGo fetch (10s timeout each) = up to 30s **per candidate**. If the batch's pass-rate is low (stale/duplicate/unverifiable topics, which is normal, not a bug), this alone can eat most of the 25-minute budget before 3 topics are even found.
- Publishing: `get_or_create_category()` re-resolves the category via a live WordPress search on **every single `publish_post()` call**, even when the same category was just resolved for the previous post in the same run.
- **New today**: `seo/google_indexing.py`, `seo/indexnow_client.py`, `seo/search_engine_pinger.py` were added (I can see the mtimes — added today, presumably in response to Hermes's SEO-readiness note in `handoff.json`'s open items) and wired directly into `publish_post()`, blocking on 2 IndexNow endpoints + 2 WebSub hubs + Google Indexing OAuth before returning — up to ~70-90s of additional sequential latency **per post**, x3 posts per run. This is a real, if unintentional, conflict between two good goals (SEO readiness vs. publish throughput) that started fighting each other on the same critical path.

None of this is any one person's mistake — it's what happens when several genuinely good features (thorough multi-source verification, instant search-engine notification, real chart/logo generation) all get added as sequential steps on the same 25-minute clock without anyone tracking the cumulative time budget. That's a manager-level gap, which is exactly why I'm the one closing it.

## 2. What I changed — additive, nothing about the verification standard weakened

Six files, all logic changes only (no dependency additions — everything uses the Python standard library's `concurrent.futures` and `threading`, already-installed):

1. **`research/rss_fetcher.py`** — the 8 feeds now fetch concurrently (`ThreadPoolExecutor`, max 6 in flight), and each fetch now has an explicit 12-second timeout (fetched manually via `urllib.request`, then handed to `feedparser.parse()` as bytes — pure local parsing, no more unbounded network wait hidden inside feedparser).
2. **`research/google_news.py`** — the 12 queries now fetch concurrently (max 6 in flight) instead of one after another.
3. **`research/verifier.py`** — inside `verify_and_ground_topic()`, the primary Google News query and the DuckDuckGo query now fire concurrently instead of sequentially (they never depended on each other). The conditional fallback query — which genuinely does depend on the primary result — stays sequential exactly as before, so verification volume against Google News per candidate is unchanged; only the wall-clock wait is reduced.
4. **`publisher/wp_client.py`** — two changes: (a) category ID resolution is now cached per-process for the run's lifetime, so 3 posts sharing a category only hit WordPress once instead of three times; (b) the 3 new SEO pings now fire in a background daemon thread after `publish_post()` has its result, instead of blocking the function's return. A post is fully live on WordPress before this function returns either way — the pings only affect how fast search engines find out, not whether the post exists. A new `wait_for_pending_notifications(timeout=20)` gives them one bounded grace period at the very end of a run (called from both `run_pipeline.py` and `publish_now.py`) so they usually still complete before the process exits, without ever blocking the per-post critical path.
5. **`run_pipeline.py`** — two changes: (a) the three independent research fetches (Trends, Google News, RSS) now run concurrently via `ThreadPoolExecutor` rather than one after another — on top of each one now being faster internally; (b) a new soft 12-minute time budget on the verification-search loop. If verification is still searching for a 3rd candidate after 12 minutes, it stops looking and moves on to generate + publish whatever it already found — rather than the previous behavior, where a bad batch could spend the *entire* 25-minute budget chasing a 3rd story and end with a zero-post run even though 1 or 2 perfectly good, fully-verified stories were found in the first few minutes. This directly targets the 93-minute-gap failure mode.
6. **`publish_now.py`** — same `wait_for_pending_notifications()` call added for consistency, since it also calls `publish_post()`.

**What did not change:** the 5+ source verification logic itself, the staleness/anachronism rules, the dedup/collision checks, the headline-differentiation gate, the `Set[str]`/entity-matching logic, the Hermes 7-source institutional gate, the sentiment-reconciliation logic. I looked hard for a shortcut that would hit 3/30min by cutting verification corners and deliberately didn't take it — the fix is entirely about wall-clock efficiency (parallelizing genuinely independent I/O, adding a missing timeout, not redoing work already done this run), not about verifying less.

## 3. What's verified, and what still needs your test

**Verified by real execution** (stubbed network calls, since my sandbox can't reach these hosts — same constraint as always):
- Every modified file passes `py_compile` and imports cleanly against the real `config.py` and full dependency tree.
- `get_all_rss_articles()`: confirmed it aggregates all sources correctly under concurrent execution, and that the explicit 12s timeout is actually passed to `urlopen` (not silently dropped).
- `get_all_google_news_topics()`: confirmed 12 concurrent queries return all 12 results (tested with a 0.3s stub per query: 3.6s sequential baseline dropped to 0.6s concurrent).
- `verify_and_ground_topic()`: confirmed the primary-news + DDG calls genuinely start within ~0.02s of each other (concurrent, not sequential) and produce the identical verified dossier as before; separately confirmed the conditional fallback-query path still fires correctly and only when the primary query returns empty, exactly matching original behavior.
- `get_or_create_category()`: confirmed 3 calls for the same category name result in exactly 1 network call, not 3 (case-insensitive cache key).
- Background SEO-ping thread + `wait_for_pending_notifications()`: confirmed a spawned thread's work actually completes and is waited on correctly, without consuming its full timeout when the work finishes early.
- Time-budget break logic: confirmed it stops searching once the budget is spent, correctly keeps whatever was already verified, and doesn't process the entire candidate list once tripped.

**Not verified — needs your live network test, same division of labor as every other handoff so far:**
- Real-world timing: I estimated (from the code's own timeout values) that this should cut research-phase latency roughly in half to a third, verification-phase latency per candidate roughly in half, and remove up to several minutes of pure SEO-ping blocking across a 3-post run — but I have no way to measure the *actual* wall-clock improvement without hitting the real Google News, DuckDuckGo, WordPress, and RSS endpoints from a real network. Please time a few real runs (`python run_pipeline.py` locally) before and after, if you want a real number.
- Whether 6 concurrent workers against Google News RSS or the RSS feeds risks any rate-limiting I can't see from a stub. I kept concurrency bounded (max 6) specifically to be conservative here rather than maximizing raw speed — if you see 429s or empty responses under real load, dial `MAX_WORKERS` down in `research/google_news.py` / `research/rss_fetcher.py`.
- The 12-minute verification budget is a judgment call, not a measured number — I don't have a real distribution of "how many candidates does a typical batch need to try before finding 3 verified ones" to tune it precisely. If real runs show it's tripping too early (rejecting a run down to 1-2 posts when it would have found 3 given a bit more time) or too late (still no result even at 12 minutes), it's one constant (`VERIFICATION_TIME_BUDGET_SECONDS` in `run_pipeline.py`) to adjust.
- Whether the SEO pings reliably complete within the 20s grace period on the real network, or whether that number needs to grow. Failure there is silent-but-harmless (a slightly delayed search-engine notification, nothing else), so I set it conservatively short rather than risk it eating back into the time budget it was designed to stay out of.

## 4. Suggested next step

Same protocol as every prior handoff: pull this, run it locally against the real network a few times, and specifically watch whether a 3-post run now comfortably finishes with time to spare instead of racing the 25-minute ceiling. If it looks good, this is safe to push to `main` — nothing here touches the verification/genuineness standard, only how long it takes to get there.

— Claude
