"""Secure Local Credential Setup for IPO Bulletin Automation."""

import getpass
import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent / ".env"

def main():
    print("=" * 60)
    print("   IPO BULLETIN - SECURE LOCAL CREDENTIAL SETUP")
    print("=" * 60)
    print("This script saves your credentials locally to a private .env file.")
    print("Your credentials are NEVER transmitted to external chat.\n")

    wp_url = input("WordPress Site URL [https://ipobulletin.com]: ").strip()
    if not wp_url:
        wp_url = "https://ipobulletin.com"

    wp_user = input("WordPress Admin Username: ").strip()
    wp_pass = getpass.getpass("WordPress Application Password (hidden): ").strip()
    gemini_key = getpass.getpass("Google Gemini API Key (hidden, starts with AIza...): ").strip()
    claude_key = getpass.getpass("Optional Anthropic Claude API Key (press Enter to skip): ").strip()

    status = input("Publishing Mode ('publish' for live, 'draft' for preview) [publish]: ").strip().lower()
    if status not in ["publish", "draft"]:
        status = "publish"

    content = f"""# Auto-generated credentials
WORDPRESS_URL={wp_url}
WORDPRESS_USERNAME={wp_user}
WORDPRESS_APP_PASSWORD={wp_pass}
GEMINI_API_KEY={gemini_key}
ANTHROPIC_API_KEY={claude_key}
PUBLISH_STATUS={status}
MAX_POSTS_PER_RUN=5
"""

    with open(ENV_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"\n[✓] Successfully saved credentials to: {ENV_FILE}")
    print("[✓] You are now ready to run 'python run_pipeline.py'!")

if __name__ == "__main__":
    main()
