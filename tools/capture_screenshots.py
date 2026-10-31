import asyncio
import os
from pathlib import Path
from playwright.async_api import async_playwright

async def capture():
    repo_root = Path(__file__).resolve().parent.parent
    test_page = repo_root / "tests" / "test_page.html"
    assert test_page.exists(), f"Test page not found: {test_page}"

    out_dir = repo_root / "docs" / "screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)

    desktop_png = out_dir / "shortcodes_desktop_1280.png"
    mobile_png = out_dir / "shortcodes_mobile_390.png"

    file_url = f"file:///{test_page.as_posix()}"
    print(f"Loading test page: {file_url}")

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        
        # 1. Desktop Test (1280x900)
        context_desktop = await browser.new_context(viewport={"width": 1280, "height": 900})
        page_desktop = await context_desktop.new_page()

        desktop_errors = []
        page_desktop.on("pageerror", lambda err: desktop_errors.append(f"PageError: {err}"))
        page_desktop.on("console", lambda msg: desktop_errors.append(f"Console {msg.type}: {msg.text}") if msg.type == "error" else None)

        await page_desktop.goto(file_url, wait_until="networkidle")
        await page_desktop.screenshot(path=str(desktop_png), full_page=True)
        print(f"Captured desktop screenshot: {desktop_png} (Size: {os.path.getsize(desktop_png)} bytes)")

        # Verify console errors
        assert len(desktop_errors) == 0, f"Desktop had errors: {desktop_errors}"
        print("Desktop console verified: 0 errors.")

        # 2. Mobile Test (390x844 - iPhone size)
        context_mobile = await browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True
        )
        page_mobile = await context_mobile.new_page()

        mobile_errors = []
        page_mobile.on("pageerror", lambda err: mobile_errors.append(f"PageError: {err}"))
        page_mobile.on("console", lambda msg: mobile_errors.append(f"Console {msg.type}: {msg.text}") if msg.type == "error" else None)

        await page_mobile.goto(file_url, wait_until="networkidle")
        await page_mobile.screenshot(path=str(mobile_png), full_page=True)
        print(f"Captured mobile screenshot: {mobile_png} (Size: {os.path.getsize(mobile_png)} bytes)")

        # Verify console errors
        assert len(mobile_errors) == 0, f"Mobile had errors: {mobile_errors}"
        print("Mobile console verified: 0 errors.")

        # Check mobile responsiveness: table wrapper should have overflow-x auto and scrollWidth > clientWidth
        table_wrap = await page_mobile.query_selector(".ipob-table-responsive")
        is_scrollable = await table_wrap.evaluate("el => el.scrollWidth > el.clientWidth")
        print(f"Mobile table responsive horizontal scroll active: {is_scrollable}")
        assert is_scrollable, "Expected table responsive wrapper to have horizontal scroll on 390px mobile view"

        await browser.close()
        print("Playwright screenshots and checks completed successfully!")

if __name__ == "__main__":
    asyncio.run(capture())
