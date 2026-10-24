import json
import sys
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def fetch_all_terms(tax_rest):
    terms = []
    page = 1
    while True:
        url = f"https://ipobulletin.com/wp-json/wp/v2/{tax_rest}?per_page=100&page={page}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                batch = json.loads(resp.read().decode("utf-8"))
                if not batch:
                    break
                terms.extend(batch)
                page += 1
        except Exception:
            break
    return terms

def main():
    print("Fetching live ipo terms...")
    ipo_terms = fetch_all_terms("ipos")
    print(f"Total live ipo terms: {len(ipo_terms)}")

    print("Fetching live stock terms...")
    stock_terms = fetch_all_terms("stocks")
    print(f"Total live stock terms: {len(stock_terms)}")

    ipo_map = {t["slug"]: t["link"] for t in ipo_terms}
    stock_map = {t["slug"]: t["link"] for t in stock_terms}

    # Analyze 71 retired items
    log_file = Path("data/retire_log.jsonl")
    all_items = []
    with open(log_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entry = json.loads(line)
                if entry.get("execute"):
                    all_items.extend(entry.get("items", []))

    generic_ipo = [it for it in all_items if it.get("to") == "/ipo/"]

    print(f"\nAnalyzing {len(generic_ipo)} items that currently redirect to /ipo/:\n")
    suggestions = []
    for it in generic_ipo:
        pid = it.get("id")
        path = it.get("path")
        
        # Try matching entity
        matched_target = None
        # Check known entities
        path_lower = path.lower()
        if "swiggy" in path_lower:
            matched_target = "/ipo/swiggy-ipo/" if "swiggy-ipo" in ipo_map else "/ipo/swiggy/"
        elif "ather-energy" in path_lower or "ather" in path_lower:
            matched_target = "/ipo/ather-energy-ipo/" if "ather-energy-ipo" in ipo_map else "/ipo/ather-energy/"
        elif "ntpc-green" in path_lower:
            matched_target = "/ipo/ntpc-green-energy-ipo/" if "ntpc-green-energy-ipo" in ipo_map else "/ipo/ntpc-green-energy/"
        elif "afcons" in path_lower:
            matched_target = "/ipo/afcons-infrastructure-ipo/" if "afcons-infrastructure-ipo" in ipo_map else "/ipo/afcons-infrastructure/"
        elif "waaree" in path_lower:
            matched_target = "/ipo/waaree-energies-ipo/" if "waaree-energies-ipo" in ipo_map else "/ipo/waaree-energies/"
        elif "tata-capital" in path_lower:
            matched_target = "/ipo/tata-capital-ipo/" if "tata-capital-ipo" in ipo_map else "/ipo/tata-capital/"
        elif "hyundai" in path_lower:
            matched_target = "/ipo/hyundai-motor-india-ipo/" if "hyundai-motor-india-ipo" in ipo_map else "/ipo/hyundai-motor-india/"
        elif "hdb-financial" in path_lower:
            matched_target = "/ipo/hdb-financial-services-ipo/" if "hdb-financial-services-ipo" in ipo_map else "/ipo/hdb-financial-services/"
        elif "hexaware" in path_lower:
            matched_target = "/ipo/hexaware-technologies-ipo/" if "hexaware-technologies-ipo" in ipo_map else "/ipo/hexaware-technologies/"
        elif "national-securities-depository" in path_lower or "nsdl" in path_lower:
            matched_target = "/ipo/nsdl-ipo/" if "nsdl-ipo" in ipo_map else "/ipo/national-securities-depository-limited-ipo/"
        elif "arkade" in path_lower:
            matched_target = "/ipo/arkade-developers-ipo/"
        elif "acme-solar" in path_lower:
            matched_target = "/ipo/acme-solar-holdings-ipo/"
        elif "augmont" in path_lower:
            matched_target = "/ipo/augmont-enterprises-ipo/"
        elif "kross" in path_lower:
            matched_target = "/ipo/kross-limited-ipo/" if "kross-limited-ipo" in ipo_map else "/ipo/kross-ipo/"
        elif "tolins" in path_lower:
            matched_target = "/ipo/tolins-tyres-ipo/" if "tolins-tyres-ipo" in ipo_map else "/ipo/tolins-ipo/"
        elif "manba" in path_lower:
            matched_target = "/ipo/manba-finance-ipo/" if "manba-finance-ipo" in ipo_map else "/ipo/manba-ipo/"
        elif "northern-arc" in path_lower:
            matched_target = "/ipo/northern-arc-capital-ipo/" if "northern-arc-capital-ipo" in ipo_map else "/ipo/northern-arc-ipo/"
        elif "diffusion" in path_lower:
            matched_target = "/ipo/diffusion-engineers-ipo/" if "diffusion-engineers-ipo" in ipo_map else "/ipo/diffusion-engineers/"
        elif "vishal-mega-mart" in path_lower:
            matched_target = "/ipo/vishal-mega-mart-ipo/" if "vishal-mega-mart-ipo" in ipo_map else "/ipo/vishal-mega-mart/"
        elif "smartworks" in path_lower:
            matched_target = "/ipo/smartworks-coworking-spaces-ipo/" if "smartworks-coworking-spaces-ipo" in ipo_map else "/ipo/smartworks-ipo/"
        elif "mobikwik" in path_lower:
            matched_target = "/ipo/one-mobikwik-systems-ipo/" if "one-mobikwik-systems-ipo" in ipo_map else "/ipo/mobikwik-ipo/"
        elif "orient-technologies" in path_lower:
            matched_target = "/ipo/orient-technologies-ipo/"
        elif "akums" in path_lower:
            matched_target = "/ipo/akums-drugs-and-pharmaceuticals-ipo/" if "akums-drugs-and-pharmaceuticals-ipo" in ipo_map else "/ipo/akums-drugs-ipo/"
        elif "saraswati-saree" in path_lower:
            matched_target = "/ipo/saraswati-saree-depot-ipo/"
        elif "anthropic" in path_lower:
            matched_target = "/ipo/anthropic-ipo/"
        elif "airtel-money" in path_lower:
            matched_target = "/ipo/airtel-money-ipo/"

        print(f"ID {pid}: {path}")
        print(f"   Current: /ipo/  -> Proposed: {matched_target or '/ipo/'}")
        suggestions.append({
            "id": pid,
            "path": path,
            "current": it.get("to"),
            "proposed": matched_target or "/ipo/"
        })

    with open("data/proposed_301_remaps.json", "w", encoding="utf-8") as f:
        json.dump(suggestions, f, indent=2)
    print(f"\nWrote {len(suggestions)} proposed remaps to data/proposed_301_remaps.json")

if __name__ == "__main__":
    main()
