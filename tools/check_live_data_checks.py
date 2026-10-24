import urllib.request
import json
import bs4
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def check_indices():
    url = "https://ipobulletin.com/indian-indices/"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            soup = bs4.BeautifulSoup(resp.read().decode("utf-8"), "html.parser")
            print("=== Indian Indices Page Title & Headings ===")
            print("Title:", soup.title.string if soup.title else "N/A")
            tables = soup.find_all("table")
            print(f"Found {len(tables)} tables")
            for i, tbl in enumerate(tables):
                headers = [th.get_text().strip() for th in tbl.find_all("th")]
                rows = tbl.find_all("tr")
                print(f"Table {i+1} headers: {headers}, rows: {len(rows)}")
                if len(rows) > 1:
                    first_row = [td.get_text().strip() for td in rows[1].find_all(["td", "th"])]
                    print(f"  Row 1: {first_row}")
    except Exception as e:
        print("Error checking indices:", e)

def check_gmp():
    url = "https://ipobulletin.com/gmp-updates/"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            soup = bs4.BeautifulSoup(resp.read().decode("utf-8"), "html.parser")
            print("\n=== GMP Page Title & Headings ===")
            print("Title:", soup.title.string if soup.title else "N/A")
            tables = soup.find_all("table")
            print(f"Found {len(tables)} tables")
            for i, tbl in enumerate(tables):
                headers = [th.get_text().strip() for th in tbl.find_all("th")]
                rows = tbl.find_all("tr")
                print(f"Table {i+1} headers: {headers}, rows: {len(rows)}")
                if len(rows) > 1:
                    first_row = [td.get_text().strip() for td in rows[1].find_all(["td", "th"])]
                    print(f"  Row 1: {first_row}")
    except Exception as e:
        print("Error checking GMP:", e)

if __name__ == "__main__":
    check_indices()
    check_gmp()
