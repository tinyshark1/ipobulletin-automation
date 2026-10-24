"""
Diagnostic script to find all elements violating Claude's clipping rule:
getBoundingClientRect().right <= window.innerWidth - 8 (<= 382px on 390px viewport).
"""

import asyncio
import json
import subprocess
import urllib.request
from pathlib import Path
import websockets

ROOT = Path(__file__).resolve().parent.parent
MOCKUPS_V4 = ROOT / "h-a-exchange" / "antigravity-notes" / "theme4" / "v4_pages"
MOCKUPS_ACC = ROOT / "h-a-exchange" / "antigravity-notes" / "theme4" / "accounts_pages"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CDP_PORT = 9223

JS_CLIPPING_CHECK = """
(() => {
    const innerWidth = window.innerWidth;
    const threshold = innerWidth - 8;
    const violators = [];

    // Full-bleed containers that naturally span the viewport width (up to innerWidth)
    const fullBleedTags = new Set(['HTML', 'BODY', 'HEADER', 'FOOTER', 'MAIN']);

    const allEls = document.querySelectorAll('*');
    for (const el of allEls) {
        // Skip elements inside known horizontally scrollable containers
        if (el.closest('.ipob-table-wrapper, .ticker-inner, .sub-nav-bar, table, thead, tbody, tr, th, td')) {
            continue;
        }

        const tag = el.tagName;
        const className = el.className || '';
        const id = el.id || '';

        // Skip full-bleed wrapper backgrounds and the root .container wrapper itself
        if (fullBleedTags.has(tag) || (typeof className === 'string' && (className.includes('ticker-bar') || className.includes('site-header') || className.includes('site-footer') || className.includes('ipob-auth-modal') || className.trim() === 'container'))) {
            continue;
        }

        // Only check elements with visual dimensions
        const rect = el.getBoundingClientRect();
        if (rect.width === 0 || rect.height === 0) continue;
        
        // Check if element is hidden
        const style = window.getComputedStyle(el);
        if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') continue;

        if (rect.right > threshold + 0.5) { // allow 0.5px rounding
            violators.push({
                tag: tag.toLowerCase(),
                id: id,
                class: typeof className === 'string' ? className.slice(0, 60) : '',
                right: Math.round(rect.right * 10) / 10,
                width: Math.round(rect.width * 10) / 10,
                excess: Math.round((rect.right - threshold) * 10) / 10,
                textSnippet: (el.innerText || el.textContent || '').trim().slice(0, 40)
            });
        }
    }
    return JSON.stringify({
        innerWidth: innerWidth,
        threshold: threshold,
        violators: violators
    });
})()
"""

async def check_clipping():
    html_files = sorted(list(MOCKUPS_V4.glob("*.html")) + list(MOCKUPS_ACC.glob("*.html")))
    print(f"Checking {len(html_files)} mockups for phone clipping at 390px...")

    profile_dir = ROOT / ".chrome_clip_profile"
    proc = subprocess.Popen([
        CHROME_EXE,
        "--headless=new",
        f"--remote-debugging-port={CDP_PORT}",
        "--disable-gpu",
        "--force-device-scale-factor=1",
        "--no-sandbox",
        f"--user-data-dir={profile_dir}",
    ])

    try:
        ws_url = None
        for _ in range(30):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=1) as resp:
                    pages = json.loads(resp.read().decode("utf-8"))
                    for p in pages:
                        if p.get("type") == "page":
                            ws_url = p.get("webSocketDebuggerUrl")
                            break
                    if ws_url:
                        break
            except Exception:
                await asyncio.sleep(0.3)

        if not ws_url:
            with urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/new", timeout=2) as resp:
                new_page = json.loads(resp.read().decode("utf-8"))
                ws_url = new_page.get("webSocketDebuggerUrl")

        msg_id = 0
        async with websockets.connect(ws_url, max_size=10_000_000) as ws:
            msg_id += 1
            await ws.send(json.dumps({"id": msg_id, "method": "Page.enable"}))
            await ws.recv()

            # Set viewport 390x844
            msg_id += 1
            await ws.send(json.dumps({
                "id": msg_id,
                "method": "Emulation.setDeviceMetricsOverride",
                "params": {"width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True, "fitWindow": False}
            }))
            await ws.recv()

            all_violations = {}
            for f in html_files:
                msg_id += 1
                await ws.send(json.dumps({
                    "id": msg_id,
                    "method": "Page.navigate",
                    "params": {"url": f.as_uri()}
                }))
                while True:
                    raw = await ws.recv()
                    msg = json.loads(raw)
                    if msg.get("id") == msg_id:
                        break

                await asyncio.sleep(0.15)

                msg_id += 1
                await ws.send(json.dumps({
                    "id": msg_id,
                    "method": "Runtime.evaluate",
                    "params": {"expression": JS_CLIPPING_CHECK, "returnByValue": True}
                }))
                while True:
                    raw = await ws.recv()
                    msg = json.loads(raw)
                    if msg.get("id") == msg_id:
                        val = json.loads(msg["result"]["result"]["value"])
                        if val["violators"]:
                            all_violations[f.name] = val["violators"]
                        break

        print("\n==================== CLIPPING CHECK RESULTS ====================")
        if not all_violations:
            print("PERFECT: 0 clipping violations across all mockups!")
        else:
            print(f"FOUND CLIPPING IN {len(all_violations)} FILES:\n")
            for fname, viols in all_violations.items():
                print(f"--- {fname} ({len(viols)} violating elements) ---")
                for v in viols[:6]:
                    clean_snippet = v['textSnippet'].encode('ascii', 'replace').decode('ascii')
                    print(f"  [{v['tag']}.{v['class']}] right={v['right']}px (excess +{v['excess']}px) snippet: '{clean_snippet}'")
                if len(viols) > 6:
                    print(f"  ... and {len(viols) - 6} more elements")

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except Exception:
            proc.kill()

if __name__ == "__main__":
    asyncio.run(check_clipping())
