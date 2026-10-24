import zipfile
from pathlib import Path

ROOT = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation")
zip_path = Path(r"C:\Users\Raj K Verma\Desktop\1010\ipob-accounts-1.0.1.zip")
target_dir = ROOT / "wp-plugin" / "ipob-accounts"

with zipfile.ZipFile(zip_path) as z:
    php = z.read("ipob-accounts/ipob-accounts.php").decode("utf-8")
    js = z.read("ipob-accounts/assets/js/accounts.js").decode("utf-8")

# Bump version to 1.0.3
php = php.replace("Version: 1.0.1", "Version: 1.0.3")
php = php.replace("define( 'IPOB_ACCOUNTS_VERSION', '1.0.1' );", "define( 'IPOB_ACCOUNTS_VERSION', '1.0.3' );")

(target_dir / "ipob-accounts.php").write_text(php, encoding="utf-8")
(target_dir / "assets" / "js" / "accounts.js").write_text(js, encoding="utf-8")

print("[OK] Successfully restored ipob-accounts from 1.0.1 and bumped to 1.0.3!")
