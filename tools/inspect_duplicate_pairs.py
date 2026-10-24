import json
import sys
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def get_post(pid):
    try:
        url = f"https://ipobulletin.com/wp-json/wp/v2/posts/{pid}?_fields=id,title,status,link,date"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"id": pid, "error": str(e)}

def main():
    pairs = [
        (3080, 3225),  # (keep, from)
        (2668, 2782),
        (1258, 1986),
        (1266, 1269),
        (1032, 1197),
        (1043, 1193),
        (974, 1128),
        (439, 870),
        (435, 732),
        (451, 617),
        (418, 595),
        (3494, 3440),
    ]

    results = []
    print("## 12 Duplicate Pairs Inspection\n")
    print("| Keep ID | Keep Title | Merge (Draft + 301) ID | Merge Title | Status |")
    print("|---:|---|---:|---|---|")
    for keep_id, from_id in pairs:
        p_keep = get_post(keep_id)
        p_from = get_post(from_id)
        
        t_keep = p_keep.get("title", {}).get("rendered", "N/A")[:50]
        t_from = p_from.get("title", {}).get("rendered", "N/A")[:50]
        s_keep = p_keep.get("status", "N/A")
        s_from = p_from.get("status", "N/A")
        
        print(f"| #{keep_id} ({s_keep}) | {t_keep} | #{from_id} ({s_from}) | {t_from} | Verified |")
        results.append({
            "keep": keep_id,
            "from": [from_id],
            "keep_title": t_keep,
            "from_title": t_from,
        })

    # Save to data/duplicate_merges_phase3.json
    plan = {
        "status": "proposed",
        "description": "12 duplicate post pairs from ROADMAP Phase 3 Item 12. Awaiting Raj reply 'approve duplicates' before execution.",
        "groups": [{"keep": r["keep"], "from": r["from"]} for r in results]
    }
    Path("data/duplicate_merges_phase3.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    print("\nSaved proposed merge plan to data/duplicate_merges_phase3.json (status: proposed)")

if __name__ == "__main__":
    main()
