import os
import sys
import csv
from seo.internal_linker import InternalLinker

def main():
    print("Initializing InternalLinker...")
    linker = InternalLinker()
    out_csv = 'data/internal_linking_proposal.csv'
    print(f"Generating internal linking proposal across {len(linker.posts_cache)} posts...")
    linker.generate_proposal_csv(out_csv)

    with open(out_csv, 'r', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    print(f"\nGenerated {len(rows)} proposals in {out_csv}")
    total_proposed = sum(int(r['total_proposed_links']) for r in rows)
    print(f"Total internal links proposed: {total_proposed} (avg {total_proposed/len(rows):.2f} links/post)")

    # Verify constraints
    violations = []
    for r in rows:
        pid = r['post_id']
        words = int(r['word_count'])
        links_count = int(r['total_proposed_links'])
        max_allowed = int(r['max_links_allowed'])
        if links_count > max_allowed:
            violations.append(f"Post {pid} exceeded link density: {links_count} > {max_allowed}")
        # Verify no noindex URLs
        for col in ('hub_url', 'guide_url', 'related_post_1_url', 'related_post_2_url'):
            u = r[col].strip()
            if u and not linker.is_url_safe(u):
                violations.append(f"Post {pid} proposed unsafe/noindex URL: {u}")
        # Verify anchors are non-empty and not generic
        for col in ('hub_anchor', 'guide_anchor', 'related_post_1_anchor', 'related_post_2_anchor'):
            a = r[col].strip().lower()
            if a in ('click here', 'read more', 'link', 'here', 'source'):
                violations.append(f"Post {pid} has generic stop anchor: {a}")

    print(f"Constraint violations: {len(violations)}")
    if violations:
        for v in violations[:5]:
            print(f"  {v}")
        sys.exit(1)

    print("\nSample proposal (Row 1):")
    sample = rows[0]
    for k, v in sample.items():
        print(f"  {k}: {v}")

if __name__ == '__main__':
    main()
