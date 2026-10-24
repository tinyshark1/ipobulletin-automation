"""
Automated Mobile Overflow Assertion Suite
Verifies: document.documentElement.scrollWidth <= window.innerWidth
Across all 16 Theme 4.0 Style 2 & Accounts mockups at 360px and 390px viewports.
Uses Chrome headless via Chrome DevTools Protocol (CDP).
"""

import asyncio
import json
import subprocess
import time
import urllib.request
from pathlib import Path
import websockets

ROOT = Path(__file__).resolve().parent.parent
MOCKUPS_V4 = ROOT / "h-a-exchange" / "antigravity-notes" / "theme4" / "v4_pages"
MOCKUPS_ACC = ROOT / "h-a-exchange" / "antigravity-notes" / "theme4" / "accounts_pages"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CDP_PORT = 9222


async def run_assertion_suite():
    html_files = sorted(list(MOCKUPS_V4.glob("*.html")) + list(MOCKUPS_ACC.glob("*.html")))
    if not html_files:
        raise RuntimeError("No mockup HTML files found!")

    print(f"[TEST] Starting Chrome Headless on port {CDP_PORT}...")
    proc = subprocess.Popen([
        CHROME_EXE,
        "--headless=new",
        f"--remote-debugging-port={CDP_PORT}",
        "--disable-gpu",
        "--force-device-scale-factor=1",
        "--no-sandbox",
        "--user-data-dir=" + str(ROOT / ".chrome_test_profile"),
    ])

    try:
        # Wait for Chrome CDP to be available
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
            # If no page target exists, create one
            with urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/new", timeout=2) as resp:
                new_page = json.loads(resp.read().decode("utf-8"))
                ws_url = new_page.get("webSocketDebuggerUrl")

        if not ws_url:
            raise RuntimeError("Failed to connect to Chrome CDP endpoint.")

        print(f"[TEST] Connected to CDP: {ws_url}")
        viewports = [390, 360]
        results = []
        msg_id = 0

        async with websockets.connect(ws_url, max_size=10_000_000) as ws:
            # Enable Page domain
            msg_id += 1
            await ws.send(json.dumps({"id": msg_id, "method": "Page.enable"}))
            await ws.recv()

            for width in viewports:
                print(f"\n==================== VIEWPORT {width}px ====================")
                # Override device metrics
                msg_id += 1
                await ws.send(json.dumps({
                    "id": msg_id,
                    "method": "Emulation.setDeviceMetricsOverride",
                    "params": {
                        "width": width,
                        "height": 844,
                        "deviceScaleFactor": 1,
                        "mobile": True,
                        "fitWindow": False
                    }
                }))
                await ws.recv()

                for f in html_files:
                    file_uri = f.as_uri()
                    msg_id += 1
                    await ws.send(json.dumps({
                        "id": msg_id,
                        "method": "Page.navigate",
                        "params": {"url": file_uri}
                    }))
                    # Read until navigate response
                    while True:
                        raw = await ws.recv()
                        msg = json.loads(raw)
                        if msg.get("id") == msg_id:
                            break

                    # Small delay for layout calculation
                    await asyncio.sleep(0.15)

                    # Evaluate document.documentElement.scrollWidth <= window.innerWidth
                    js_code = """
                    JSON.stringify({
                        scrollWidth: document.documentElement.scrollWidth,
                        innerWidth: window.innerWidth,
                        bodyScrollWidth: document.body ? document.body.scrollWidth : 0,
                        overflow: document.documentElement.scrollWidth > window.innerWidth,
                        overflowDiff: Math.max(0, document.documentElement.scrollWidth - window.innerWidth)
                    })
                    """
                    msg_id += 1
                    await ws.send(json.dumps({
                        "id": msg_id,
                        "method": "Runtime.evaluate",
                        "params": {"expression": js_code, "returnByValue": True}
                    }))
                    
                    eval_res = None
                    while True:
                        raw = await ws.recv()
                        msg = json.loads(raw)
                        if msg.get("id") == msg_id:
                            if "error" in msg:
                                raise RuntimeError(f"CDP Error evaluating {f.name}: {msg['error']}")
                            res_val = msg["result"]["result"].get("value")
                            eval_res = json.loads(res_val) if res_val else {}
                            break

                    s_width = eval_res["scrollWidth"]
                    i_width = eval_res["innerWidth"]
                    overflow = eval_res["overflow"]
                    diff = eval_res["overflowDiff"]

                    status = "PASS" if not overflow else f"FAIL (+{diff}px)"
                    results.append({
                        "file": f.name,
                        "viewport": width,
                        "scrollWidth": s_width,
                        "innerWidth": i_width,
                        "overflow": overflow,
                        "status": status,
                    })

                    print(f"[{status}] {f.name:35s} | scrollWidth={s_width:3d}px | innerWidth={i_width:3d}px")

        # Summary check
        failed = [r for r in results if r["overflow"]]
        print("\n==================== TEST SUMMARY ====================")
        print(f"Total assertions tested: {len(results)} ({len(html_files)} pages x 2 viewports)")
        print(f"Passed: {len(results) - len(failed)}")
        print(f"Failed: {len(failed)}")

        if failed:
            print("\nFAILURES DETECTED:")
            for f in failed:
                print(f"  - {f['file']} at {f['viewport']}px: scrollWidth={f['scrollWidth']} > innerWidth={f['innerWidth']}")
            raise AssertionError(f"{len(failed)} page(s) exceeded horizontal viewport limits!")
        else:
            print("\n[ASSERTION PASSED] document.documentElement.scrollWidth <= window.innerWidth holds TRUE for all pages at 360px and 390px!")

    finally:
        print("[TEST] Terminating Chrome...")
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    asyncio.run(run_assertion_suite())
