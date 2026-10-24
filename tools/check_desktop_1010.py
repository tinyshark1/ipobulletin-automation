from pathlib import Path

desktop_dir = Path(r"C:\Users\Raj K Verma\Desktop\1010")
shots_dir = desktop_dir / "theme4-style2-shots"

print(f"Desktop 1010 exists? {desktop_dir.exists()}")
print(f"Screenshots in 1010/theme4-style2-shots: {len(list(shots_dir.glob('*.png')))}")

for doc in ["REPORT_2026-10-18_1500.md", "EDITORIAL_POLICY_DRAFT.md", "INDEX.md"]:
    p = desktop_dir / doc
    print(f"  {doc} present? {p.exists()} ({p.stat().st_size:,} bytes if present)")
