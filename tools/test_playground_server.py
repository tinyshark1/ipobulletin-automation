import subprocess
import time
import urllib.request
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"
HUBS_DIR = ROOT / "wp-plugin" / "ipob-hubs"
ACCOUNTS_DIR = ROOT / "wp-plugin" / "ipob-accounts"

blueprint = {
    "$schema": "https://playground.wordpress.net/blueprint-schema.json",
    "landingPage": "/",
    "preferredVersions": {
        "php": "8.0",
        "wp": "6.6"
    },
    "steps": [
        {
            "step": "defineWpConfigConsts",
            "consts": {
                "WP_DEBUG": True,
                "WP_DEBUG_LOG": True,
                "WP_DEBUG_DISPLAY": True
            }
        },
        {
            "step": "setSiteOptions",
            "options": {
                "template": "ipobulletin-v4",
                "stylesheet": "ipobulletin-v4",
                "blogname": "IPO Bulletin"
            }
        },
        {
            "step": "activatePlugin",
            "pluginPath": "ipob-hubs/ipob-hubs.php"
        },
        {
            "step": "activatePlugin",
            "pluginPath": "ipob-accounts/ipob-accounts.php"
        }
    ]
}

bp_file = ROOT / "scratch" / "blueprint.json"
bp_file.parent.mkdir(parents=True, exist_ok=True)
bp_file.write_text(json.dumps(blueprint, indent=2), encoding="utf-8")
print(f"Created blueprint at {bp_file}")

# Mount paths
theme_mount = f"{THEME_DIR.as_posix()}:/wordpress/wp-content/themes/ipobulletin-v4"
hubs_mount = f"{HUBS_DIR.as_posix()}:/wordpress/wp-content/plugins/ipob-hubs"
accounts_mount = f"{ACCOUNTS_DIR.as_posix()}:/wordpress/wp-content/plugins/ipob-accounts"

cmd = [
    "cmd", "/c", "npx", "@wp-playground/cli", "server",
    "--port", "9400",
    "--mount", theme_mount,
    "--mount", hubs_mount,
    "--mount", accounts_mount,
    "--blueprint", str(bp_file)
]

print("Launching WP Playground server...")
print("Command:", " ".join(cmd))
proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=str(ROOT))

# Wait for server to boot
time.sleep(15)

try:
    req = urllib.request.Request("http://127.0.0.1:9400/", headers={"User-Agent": "TestBrowser"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        content = resp.read().decode("utf-8", errors="replace")
        print(f"HTTP {resp.status}, content length: {len(content)}")
        print("First 300 chars:", content[:300])
except Exception as e:
    print("Request failed:", e)

proc.terminate()
print("Terminated server.")
