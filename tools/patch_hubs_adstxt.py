from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
hubs_php = ROOT / "wp-plugin" / "ipob-hubs" / "ipob-hubs.php"

c = hubs_php.read_text(encoding="utf-8")
c = c.replace("Version:           1.3.11", "Version:           1.3.12")
c = c.replace("define( 'IPOB_HUBS_VERSION', '1.3.11' );", "define( 'IPOB_HUBS_VERSION', '1.3.12' );")

target = "require_once IPOB_HUBS_DIR . 'includes/noindex.php';"
if "includes/ads-txt.php" not in c and target in c:
    c = c.replace(target, target + "\nrequire_once IPOB_HUBS_DIR . 'includes/ads-txt.php';")
    hubs_php.write_text(c, encoding="utf-8")
    print("ipob-hubs.php updated to 1.3.12 with ads-txt.php")
else:
    print("Already updated or target not found")
