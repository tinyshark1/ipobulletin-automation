import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT_CSV = ROOT / "data" / "full_post_audit_1394.csv"

with open(AUDIT_CSV, mode="r", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

row_by_id = {int(r["post_id"]): r for r in rows if r.get("post_id")}

is_merge = lambda r: r.get("recommendation", "").strip() in ("merge 301", "merge_301") or bool(r.get("duplicate_of_post_id", "").strip())

clusters = {}
for r in rows:
    cid = r.get("duplicate_cluster_id", "").strip()
    if cid:
        if cid not in clusters:
            clusters[cid] = []
        clusters[cid].append(r)

print(f"Total duplicate clusters in audit CSV: {len(clusters)}")

total_candidates = 0
pairs = []
for cid in sorted(clusters.keys()):
    posts = clusters[cid]
    canonical = [p for p in posts if not is_merge(p)]
    merges = [p for p in posts if is_merge(p)]
    if not canonical:
        print(f"[WARN] Cluster {cid} has no canonical!")
        continue
    master = canonical[0]
    for m in merges:
        total_candidates += 1
        pairs.append({
            "cluster": cid,
            "master_id": int(master["post_id"]),
            "master_title": master["title"],
            "master_url": master["url"],
            "candidate_id": int(m["post_id"]),
            "candidate_title": m["title"],
            "candidate_url": m["url"],
        })

print(f"Total candidate merge posts: {total_candidates}")
print(f"Sample first 5 pairs:")
for p in pairs[:5]:
    print(f"  Candidate #{p['candidate_id']} ({p['candidate_url']}) -> Master #{p['master_id']} ({p['master_url']})")
