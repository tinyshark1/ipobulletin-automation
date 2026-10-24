from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCH_REV = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"
DESKTOP = Path(r"C:\Users\Raj K Verma\Desktop\1010")

print("--- Review Directory Verification ---")
print("1. Exchange Directory:", EXCH_REV)
for item in sorted(EXCH_REV.glob("*")):
    if item.is_file():
        print(f"   [FILE] {item.name} ({item.stat().st_size:,} bytes)")
    elif item.is_dir():
        shots = list(item.glob("*.png"))
        print(f"   [DIR]  {item.name}/ ({len(shots)} PNG screenshots)")

print("\n2. Desktop Directory:", DESKTOP)
for item in sorted(DESKTOP.glob("*")):
    if item.is_file():
        print(f"   [FILE] {item.name} ({item.stat().st_size:,} bytes)")
    elif item.is_dir():
        shots = list(item.glob("*.png"))
        print(f"   [DIR]  {item.name}/ ({len(shots)} PNG screenshots)")
