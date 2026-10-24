import sqlite3
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WP_DIR = ROOT / "scratch" / "wordpress"
DB_FILE = WP_DIR / "wp-content" / "database" / ".ht.a687ad1136f7c35ea74c2d07c3998643" / ".ht.sqlite"

# 1. Update wp-config.php to disable WP-Cron and auto updates
wp_config = WP_DIR / "wp-config.php"
content = wp_config.read_text(encoding="utf-8")
if "DISABLE_WP_CRON" not in content:
    content = content.replace("define( 'WP_DEBUG', true );", "define( 'DISABLE_WP_CRON', true );\ndefine( 'WP_AUTO_UPDATE_CORE', false );\ndefine( 'WP_DEBUG', true );")
    wp_config.write_text(content, encoding="utf-8")
    print("Added DISABLE_WP_CRON and WP_AUTO_UPDATE_CORE to wp-config.php")

# 2. Sample site bundle data
bundle_data = {
    "upcoming": [
        {
            "ipo_name": "Aura Semiconductor Limited",
            "nse_symbol": "AURASEMI",
            "slug": "aura-semiconductor-ipo",
            "status": "upcoming",
            "price_band_low": 240,
            "price_band_high": 255,
            "issue_size_cr": 850,
            "open_date": "2026-10-24",
            "close_date": "2026-10-28",
            "listing_date": "2026-11-04",
            "lot_size": 58,
            "issue_type": "mainboard"
        },
        {
            "ipo_name": "FabIndia Overseas",
            "nse_symbol": "FABINDIA",
            "slug": "fabindia-ipo",
            "status": "upcoming",
            "price_band_low": 380,
            "price_band_high": 400,
            "issue_size_cr": 4000,
            "open_date": "2026-11-02",
            "close_date": "2026-11-05",
            "listing_date": "2026-11-12",
            "lot_size": 35,
            "issue_type": "mainboard"
        },
        {
            "ipo_name": "SolarCraft Energy SME",
            "nse_symbol": "SOLARCRAFT",
            "slug": "solarcraft-energy-sme",
            "status": "open",
            "price_band_low": 115,
            "price_band_high": 122,
            "issue_size_cr": 45,
            "open_date": "2026-10-16",
            "close_date": "2026-10-20",
            "lot_size": 1000,
            "issue_type": "sme"
        },
        {
            "ipo_name": "Rubicon Pharma Limited",
            "nse_symbol": "RUBICON",
            "slug": "rubicon-pharma-ipo",
            "status": "open",
            "price_band_low": 485,
            "price_band_high": 510,
            "issue_size_cr": 1200,
            "open_date": "2026-10-15",
            "close_date": "2026-10-19",
            "lot_size": 28,
            "issue_type": "mainboard"
        },
        {
            "ipo_name": "Brainbees Solutions (FirstCry)",
            "nse_symbol": "FIRSTCRY",
            "slug": "firstcry-ipo",
            "status": "listed",
            "price_band_high": 465,
            "issue_size_cr": 4193,
            "listing_date": "2026-09-15",
            "issue_type": "mainboard"
        }
    ],
    "gmp": [
        {
            "ipo_name": "Aura Semiconductor Limited",
            "gmp": 65,
            "gmp_pct": 25.5,
            "last_updated": "2026-10-18 09:00:00"
        },
        {
            "ipo_name": "SolarCraft Energy SME",
            "gmp": 38,
            "gmp_pct": 31.1,
            "last_updated": "2026-10-18 09:00:00"
        },
        {
            "ipo_name": "Rubicon Pharma Limited",
            "gmp": 82,
            "gmp_pct": 16.1,
            "last_updated": "2026-10-18 09:00:00"
        }
    ]
}

# 3. Store transient in SQLite database
conn = sqlite3.connect(str(DB_FILE))
cursor = conn.cursor()

# Set transient with long expiry
serialized = json.dumps(bundle_data)
# In WP transient: _transient_ipob_site_bundle_data, _transient_timeout_ipob_site_bundle_data
# Note: WP stores PHP serialized or JSON string
# Let's write PHP script to store transient via set_transient to ensure exact PHP serialization format!
conn.close()

# We will run a 2-line PHP script to call set_transient
php_script = f"""<?php
require_once __DIR__ . '/wp-load.php';
$bundle = json_decode('{json.dumps(bundle_data)}', true);
set_transient('ipob_site_bundle_data', $bundle, YEAR_IN_SECONDS);
set_transient('ipob_cal_open', IPOB_Data::get_open_ipos(), YEAR_IN_SECONDS);
set_transient('ipob_cal_upcoming', IPOB_Data::get_upcoming_ipos(), YEAR_IN_SECONDS);
set_transient('ipob_cal_listed', IPOB_Data::get_listed_ipos(), YEAR_IN_SECONDS);
echo "Transients pre-populated successfully!\\n";
"""

tmp_pop = WP_DIR / "pop_transients.php"
tmp_pop.write_text(php_script, encoding="utf-8")

import subprocess
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
res = subprocess.run([str(PHP_EXE), str(tmp_pop)], capture_output=True, text=True, cwd=str(WP_DIR))
print(res.stdout)
if tmp_pop.exists():
    tmp_pop.unlink()
