"""Validate all workflow YAML files."""
from pathlib import Path
import yaml
import sys

def main():
    workflows_dir = Path(".github/workflows")
    yml_files = list(workflows_dir.glob("*.yml")) + list(workflows_dir.glob("*.yaml"))
    errors = 0
    print(f"Checking {len(yml_files)} workflow files in {workflows_dir}...")
    for yml_path in sorted(yml_files):
        try:
            with open(yml_path, "r", encoding="utf-8") as f:
                yaml.safe_load(f)
            print(f"  [OK] {yml_path.name}")
        except Exception as e:
            print(f"  [FAIL] {yml_path.name}: {e}")
            errors += 1
    
    if errors > 0:
        print(f"\nTotal errors: {errors}")
        sys.exit(1)
    else:
        print("\nAll workflow YAML files parsed successfully!")

if __name__ == "__main__":
    main()
