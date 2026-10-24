import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_DIR = ROOT / "scratch" / "php"
PHP_ZIP = ROOT / "scratch" / "php-8.2.20-nts-Win32-vs16-x64.zip"
URL = "https://windows.php.net/downloads/releases/archives/php-8.2.20-nts-Win32-vs16-x64.zip"

PHP_DIR.mkdir(parents=True, exist_ok=True)

if not (PHP_DIR / "php.exe").exists():
    if not PHP_ZIP.exists():
        print(f"Downloading PHP 8.2 from {URL}...")
        urllib.request.urlretrieve(URL, PHP_ZIP)
        print(f"Downloaded {PHP_ZIP.stat().st_size:,} bytes.")

    print(f"Extracting {PHP_ZIP} into {PHP_DIR}...")
    with zipfile.ZipFile(PHP_ZIP, "r") as zf:
        zf.extractall(PHP_DIR)
    print("Extracted PHP successfully.")

# Setup php.ini
ini_dev = PHP_DIR / "php.ini-development"
ini = PHP_DIR / "php.ini"
if ini_dev.exists() and not ini.exists():
    content = ini_dev.read_text(encoding="utf-8")
    # Enable necessary extensions
    content = content.replace(";extension_dir = \"ext\"", "extension_dir = \"ext\"")
    content = content.replace(";extension=curl", "extension=curl")
    content = content.replace(";extension=mbstring", "extension=mbstring")
    content = content.replace(";extension=openssl", "extension=openssl")
    content = content.replace(";extension=pdo_sqlite", "extension=pdo_sqlite")
    content = content.replace(";extension=sqlite3", "extension=sqlite3")
    content = content.replace(";extension=fileinfo", "extension=fileinfo")
    content = content.replace(";extension=gd", "extension=gd")
    ini.write_text(content, encoding="utf-8")
    print("Configured php.ini with curl, openssl, mbstring, pdo_sqlite, sqlite3, gd.")

print(f"PHP Executable: {PHP_DIR / 'php.exe'}")
