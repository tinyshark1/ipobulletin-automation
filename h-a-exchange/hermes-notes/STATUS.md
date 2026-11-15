# Hermes ↔ Antigravity Run Log (STATUS)

| Timestamp (IST) | Task ID | Status | Report file | PR | One-line result |
|---|---|---|---|---|---|
| 2026-11-15 14:55 | N24 | DONE | h-a-exchange/hermes-notes/REPORT_N24_seo_audit.md | — | Live-site SEO/AI-visibility audit of ipobulletin.com: llms.txt verified fixed; top gaps = IPO pages mis-typed CollectionPage, no FinancialProduct schema, Organization author, epoch sitemap lastmod. |
| 2026-11-15 16:05 | N26 | DONE | h-a-exchange/hermes-notes/REPORT_N26_publishing_recovery.md | #238 (b20813a9) | Publishing was zero since 14 Nov: Gemini text budget hit $9.99859/$10.00 with a dead Claude fallback. Raised the default to $60 and MAX_NEW_POSTS to 10; verified live post #8365 and issue #237 closed. |
| 2026-11-15 15:45 | N26b | DONE | h-a-exchange/hermes-notes/REPORT_N26_publishing_recovery.md (Addendum) | — | Universal window 07:07-22:07 IST every day: DAILY_POST_CAP 15->16 so the 22:07 slot publishes as a normal post instead of breaking-news-only. Cron, slots, gates unchanged. |
| 2026-11-15 16:25 | N27 | DONE | h-a-exchange/hermes-notes/REPORT_N26_publishing_recovery.md (N27 addendum) | #239 (66bc7a8d) | Dual evening slots: 20,21,22,23 now publish an update AND a new post (2/run). PUBLISH_END_HOUR=24, DAILY_POST_CAP=21, MAX_NEW_POSTS=12 -> 21 posts/day. First live dual run 20:07 IST tonight. |
| 2026-11-15 16:15 | N28 | DONE | h-a-exchange/hermes-notes/REPORT_N26_publishing_recovery.md (N28 addendum) | — | GitHub cron dropped 88% of triggers (14/119 in 7 days). Added a Hermes no_agent cron job (hourly :07, 07:00-23:00 IST, one dispatch per IST hour) as gap-filler; verified it fired 16:07 and published #8370. |
