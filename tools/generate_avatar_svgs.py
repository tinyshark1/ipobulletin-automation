"""
Generates 10 bespoke, lightweight, accessible SVG avatars for IPO Bulletin reader accounts.
All avatars use the Theme 4.0 Style 2 palette (Teal #0D9488, Navy #1E3A8A, Soft Mint #CCFBF1),
are 256x256, strictly under 10 KB, and feature diverse people and neutral market icons.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AVATARS_DIR = ROOT / "wp-plugin" / "ipob-accounts" / "assets" / "avatars"
AVATARS_DIR.mkdir(parents=True, exist_ok=True)

AVATARS = {
    "avatar-1.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-label="Avatar: Professional Woman">
  <rect width="256" height="256" rx="128" fill="#E6FFFA"/>
  <circle cx="128" cy="110" r="48" fill="#F7D0B2"/>
  <path d="M76 100 Q128 50 180 100 Q188 70 160 55 Q128 45 96 55 Q68 70 76 100 Z" fill="#2D3748"/>
  <circle cx="112" cy="112" r="4" fill="#2D3748"/>
  <circle cx="144" cy="112" r="4" fill="#2D3748"/>
  <path d="M118 130 Q128 138 138 130" stroke="#C5855F" stroke-width="3" fill="none" stroke-linecap="round"/>
  <path d="M64 240 Q64 175 128 175 Q192 175 192 240 Z" fill="#0D9488"/>
  <polygon points="128,175 116,210 140,210" fill="#FFFFFF"/>
</svg>""",

    "avatar-2.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-label="Avatar: Tech Investor Man">
  <rect width="256" height="256" rx="128" fill="#F0F9FF"/>
  <circle cx="128" cy="112" r="48" fill="#D49B74"/>
  <path d="M80 92 Q128 58 176 92 Q176 72 156 60 Q128 52 100 60 Q80 72 80 92 Z" fill="#1A202C"/>
  <rect x="100" y="104" width="22" height="16" rx="4" fill="none" stroke="#1E3A8A" stroke-width="3"/>
  <rect x="134" y="104" width="22" height="16" rx="4" fill="none" stroke="#1E3A8A" stroke-width="3"/>
  <line x1="122" y1="112" x2="134" y2="112" stroke="#1E3A8A" stroke-width="3"/>
  <circle cx="111" cy="112" r="3" fill="#1A202C"/>
  <circle cx="145" cy="112" r="3" fill="#1A202C"/>
  <path d="M120 134 Q128 140 136 134" stroke="#9C6644" stroke-width="3" fill="none" stroke-linecap="round"/>
  <path d="M60 240 Q60 180 128 180 Q196 180 196 240 Z" fill="#1E3A8A"/>
</svg>""",

    "avatar-3.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-label="Avatar: Senior Analyst Woman">
  <rect width="256" height="256" rx="128" fill="#F8FAFC"/>
  <circle cx="128" cy="114" r="48" fill="#A86A45"/>
  <path d="M72 110 Q128 45 184 110 Q190 70 160 50 Q128 42 96 50 Q66 70 72 110 Z" fill="#94A3B8"/>
  <circle cx="112" cy="114" r="4" fill="#1E293B"/>
  <circle cx="144" cy="114" r="4" fill="#1E293B"/>
  <path d="M118 134 Q128 142 138 134" stroke="#7A4B2A" stroke-width="3" fill="none" stroke-linecap="round"/>
  <path d="M60 240 Q60 182 128 182 Q196 182 196 240 Z" fill="#0F766E"/>
  <path d="M100 182 Q128 200 156 182" fill="#CCFBF1"/>
</svg>""",

    "avatar-4.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-label="Avatar: Young Trader">
  <rect width="256" height="256" rx="128" fill="#ECFDF5"/>
  <circle cx="128" cy="112" r="48" fill="#E2BA98"/>
  <path d="M82 92 Q128 62 174 92 Q174 65 152 55 Q128 48 104 55 Q82 65 82 92 Z" fill="#4B5563"/>
  <circle cx="112" cy="112" r="4" fill="#111827"/>
  <circle cx="144" cy="112" r="4" fill="#111827"/>
  <path d="M118 132 Q128 140 138 132" stroke="#B0825B" stroke-width="3" fill="none" stroke-linecap="round"/>
  <path d="M64 240 Q64 180 128 180 Q192 180 192 240 Z" fill="#0D9488"/>
  <polygon points="128,180 120,205 136,205" fill="#CCFBF1"/>
</svg>""",

    "avatar-5.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-label="Avatar: Female Executive">
  <rect width="256" height="256" rx="128" fill="#FEF3C7"/>
  <circle cx="128" cy="66" r="22" fill="#1F2937"/>
  <circle cx="128" cy="114" r="48" fill="#E8B58D"/>
  <path d="M78 115 Q128 70 178 115 Q180 85 156 70 Q128 62 100 70 Q76 85 78 115 Z" fill="#1F2937"/>
  <circle cx="112" cy="116" r="4" fill="#1F2937"/>
  <circle cx="144" cy="116" r="4" fill="#1F2937"/>
  <path d="M118 136 Q128 144 138 136" stroke="#B87D50" stroke-width="3" fill="none" stroke-linecap="round"/>
  <path d="M60 240 Q60 182 128 182 Q196 182 196 240 Z" fill="#1E3A8A"/>
</svg>""",

    "avatar-6.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-label="Avatar: Experienced Male Analyst">
  <rect width="256" height="256" rx="128" fill="#F1F5F9"/>
  <circle cx="128" cy="112" r="48" fill="#8C5332"/>
  <path d="M82 86 Q128 55 174 86 Q174 66 154 56 Q128 48 102 56 Q82 66 82 86 Z" fill="#1E293B"/>
  <circle cx="112" cy="112" r="4" fill="#0F172A"/>
  <circle cx="144" cy="112" r="4" fill="#0F172A"/>
  <path d="M110 128 Q128 124 146 128 Q138 136 128 136 Q118 136 110 128 Z" fill="#1E293B"/>
  <path d="M120 142 Q128 146 136 142" stroke="#5E351E" stroke-width="2" fill="none" stroke-linecap="round"/>
  <path d="M62 240 Q62 182 128 182 Q194 182 194 240 Z" fill="#334155"/>
</svg>""",

    "avatar-7.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-label="Avatar: Candlestick Chart">
  <rect width="256" height="256" rx="128" fill="#0F172A"/>
  <!-- Candle 1: Loss / Red-Coral -->
  <line x1="88" y1="70" x2="88" y2="186" stroke="#EF4444" stroke-width="4" stroke-linecap="round"/>
  <rect x="76" y="96" width="24" height="60" rx="4" fill="#EF4444"/>
  <!-- Candle 2: Gain / Fresh Teal -->
  <line x1="136" y1="50" x2="136" y2="206" stroke="#0D9488" stroke-width="4" stroke-linecap="round"/>
  <rect x="124" y="74" width="24" height="90" rx="4" fill="#0D9488"/>
  <!-- Candle 3: Small Gain / Mint -->
  <line x1="184" y1="80" x2="184" y2="176" stroke="#10B981" stroke-width="4" stroke-linecap="round"/>
  <rect x="172" y="104" width="24" height="48" rx="4" fill="#10B981"/>
</svg>""",

    "avatar-8.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-label="Avatar: Indian Rupee Coin">
  <rect width="256" height="256" rx="128" fill="#0D9488"/>
  <circle cx="128" cy="128" r="92" fill="#0F766E" stroke="#CCFBF1" stroke-width="6"/>
  <circle cx="128" cy="128" r="76" fill="#115E59"/>
  <!-- Rupee Symbol -->
  <path d="M106 90 L152 90 M106 108 L148 108 M106 90 L106 132 Q138 132 138 108 Q138 90 106 90 Z M122 130 L154 172" 
        stroke="#CCFBF1" stroke-width="11" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
</svg>""",

    "avatar-9.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-label="Avatar: Market Growth Trend">
  <rect width="256" height="256" rx="128" fill="#1E3A8A"/>
  <!-- Upward Trend Grid & Line -->
  <path d="M56 180 L100 148 L142 162 L200 86" stroke="#0D9488" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
  <path d="M56 180 L100 148 L142 162 L200 86 L200 200 L56 200 Z" fill="rgba(13, 148, 136, 0.2)"/>
  <circle cx="56" cy="180" r="8" fill="#CCFBF1"/>
  <circle cx="100" cy="148" r="8" fill="#CCFBF1"/>
  <circle cx="142" cy="162" r="8" fill="#CCFBF1"/>
  <circle cx="200" cy="86" r="10" fill="#10B981"/>
</svg>""",

    "avatar-10.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-label="Avatar: Dalal Street Shield">
  <rect width="256" height="256" rx="128" fill="#0B132B"/>
  <path d="M128 54 Q176 66 186 94 Q186 160 128 206 Q70 160 70 94 Q80 66 128 54 Z" fill="#0D9488"/>
  <path d="M128 66 Q168 76 176 100 Q176 152 128 192 Q80 152 80 100 Q88 76 128 66 Z" fill="#1E3A8A"/>
  <path d="M106 128 L122 144 L154 110" stroke="#CCFBF1" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
</svg>"""
}

def main():
    for filename, content in AVATARS.items():
        file_path = AVATARS_DIR / filename
        file_path.write_text(content.strip(), encoding="utf-8")
        size = file_path.stat().st_size
        print(f"Generated {filename}: {size:,} bytes (< 10 KB)")
        assert size < 10240, f"{filename} is {size} bytes, exceeds 10 KB limit!"

    print("[SUCCESS] All 10 avatars generated and verified under 10 KB.")

if __name__ == "__main__":
    main()
