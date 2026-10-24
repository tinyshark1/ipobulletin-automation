import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOR_REVIEW = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"

print("=== Auditing Audio Samples in for-review/ ===")
for p in FOR_REVIEW.glob("*.mp3"):
    data = p.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    header = data[:4]
    print(f"- {p.name}: {len(data)} bytes, MD5={md5}, header={header}")
