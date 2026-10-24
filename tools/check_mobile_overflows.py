"""
Diagnose horizontal overflow on all Theme 4.0 mockups at 360px and 390px.
Finds any element whose bounding rect right edge > viewport width or scrollWidth > clientWidth.
"""
import subprocess
import json
import html as _html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOCKUPS_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "theme4" / "v4_pages"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

JS_CHECK = """
(function() {
    const iw = window.innerWidth;
    const sw = document.documentElement.scrollWidth;
    const overflowing = [];
    document.querySelectorAll('*').forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.right > iw + 1) {
            overflowing.push({
                tag: el.tagName,
                cls: el.className,
                id: el.id,
                right: Math.round(r.right),
                width: Math.round(r.width),
                text: el.innerText ? el.innerText.slice(0, 30).replace(/\\n/g, ' ') : ''
            });
        }
    });
    return JSON.stringify({ sw, iw, count: overflowing.length, items: overflowing.slice(0, 10) });
})();
"""

def check():
    for f in sorted(MOCKUPS_DIR.glob("*.html")):
        for w in (390, 360):
            # Inject check into a temp copy or check title
            content = f.read_text(encoding="utf-8")
            inject = """
            <script>
            (function() {
                const iw = window.innerWidth;
                const sw = document.documentElement.scrollWidth;
                const bad = [];
                document.querySelectorAll('*').forEach(el => {
                    const r = el.getBoundingClientRect();
                    if (r.right > iw + 1) {
                        bad.push(el.tagName + '.' + el.className + ' (w=' + Math.round(r.width) + ', r=' + Math.round(r.right) + ')');
                    }
                });
                const tag = document.createElement('div');
                tag.id = 'overflow-debug-box';
                tag.setAttribute('data-sw', sw);
                tag.setAttribute('data-iw', iw);
                tag.setAttribute('data-bad', JSON.stringify(bad.slice(0, 8)));
                document.body.appendChild(tag);
            })();
            </script>
            """
            temp_html = f.parent / f"_temp_{f.name}"
            temp_html.write_text(content.replace("</body>", inject + "</body>"), encoding="utf-8")
            cmd = [
                CHROME_EXE,
                "--headless=new",
                "--disable-gpu",
                "--force-device-scale-factor=1",
                f"--window-size={w},844",
                "--dump-dom",
                temp_html.as_uri()
            ]
            res = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=15)
            temp_html.unlink(missing_ok=True)
            if res.stdout and 'id="overflow-debug-box"' in res.stdout:
                line = [l for l in res.stdout.splitlines() if 'id="overflow-debug-box"' in l][0]
                import re
                m_sw = re.search(r'data-sw="(\d+)"', line)
                m_iw = re.search(r'data-iw="(\d+)"', line)
                m_bad = re.search(r'data-bad="([^"]*)"', line)
                if m_sw and m_iw:
                    sw = int(m_sw.group(1))
                    iw = int(m_iw.group(1))
                    bad = json.loads(_html.unescape(m_bad.group(1))) if m_bad else []
                    status = "PASS" if sw <= iw else "FAIL"
                    print(f"[{status}] {f.name} at {w}px: sw={sw}, iw={iw}")
                    if status == "FAIL":
                        for b in bad:
                            print(f"   -> {b}")
            if res.stdout:
                for line in res.stdout.splitlines():
                    if "OVERFLOW_RESULT:" in line:
                        raw = line.split("OVERFLOW_RESULT:", 1)[1].split("</pre>")[0]
                        try:
                            data = json.loads(_html.unescape(raw))
                            status = "PASS" if data["sw"] <= data["iw"] else "FAIL"
                            print(f"[{status}] {f.name} at {w}px: sw={data['sw']}, iw={data['iw']}")
                            if status == "FAIL":
                                for b in data["bad"]:
                                    print(f"   -> {b}")
                        except Exception as e:
                            print(f"[PARSE ERROR] {f.name} at {w}px: {e}, raw={raw[:100]}")

if __name__ == "__main__":
    check()
