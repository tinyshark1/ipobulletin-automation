from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
hubs_php = ROOT / "wp-plugin" / "ipob-hubs" / "ipob-hubs.php"
noindex_php = ROOT / "wp-plugin" / "ipob-hubs" / "includes" / "noindex.php"

# 1. Update ipob-hubs.php
content = hubs_php.read_text(encoding="utf-8")
content = content.replace("define( 'IPOB_HUBS_VERSION', '1.3.10' );", "define( 'IPOB_HUBS_VERSION', '1.3.11' );")
content = content.replace("Version:           1.3.10", "Version:           1.3.11")

target = "require_once IPOB_HUBS_DIR . 'includes/retirements.php';"
if "includes/noindex.php" not in content and target in content:
    content = content.replace(target, target + "\nrequire_once IPOB_HUBS_DIR . 'includes/noindex.php';")
    hubs_php.write_text(content, encoding="utf-8")
    print("ipob-hubs.php patched successfully")
else:
    print("ipob-hubs.php: target not found or already included")

# 2. Update includes/noindex.php to hook maybe_seed_noindex on init
n_content = noindex_php.read_text(encoding="utf-8")
seed_target = "function ipob_hubs_maybe_seed_noindex() {"
if "add_action( 'init', 'ipob_hubs_maybe_seed_noindex'" not in n_content and seed_target in n_content:
    hook_code = "add_action( 'init', 'ipob_hubs_maybe_seed_noindex', 5 );\n\n"
    n_content = n_content.replace(seed_target, hook_code + seed_target)
    noindex_php.write_text(n_content, encoding="utf-8")
    print("includes/noindex.php patched with auto-seed hook")
else:
    print("includes/noindex.php: hook already present or target not found")
