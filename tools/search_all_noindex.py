from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

for p in ROOT.rglob("*.php"):
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        if "noindex_ids" in text or "ipob_noindex" in text:
            print(f"Found in {p.relative_to(ROOT)}")
            for idx, line in enumerate(text.splitlines(), 1):
                if "noindex_ids" in line or "ipob_noindex" in line:
                    print(f"  {idx}: {line.strip()[:100]}")
    except Exception:
        pass
