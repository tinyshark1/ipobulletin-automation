import io, random, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import media.scene_image_engine as S
from PIL import Image

TMP = Path(tempfile.mkdtemp())
S.HISTORY_FILE = TMP / "hist.json"


def fake(prompt):
    r = random.Random(prompt)
    im = Image.new("RGB", (1344, 768), tuple(r.randint(0, 255) for _ in range(3)))
    for _ in range(40):
        x, y = r.randint(0, 1300), r.randint(0, 700)
        im.paste(tuple(r.randint(0, 255) for _ in range(3)), (x, y, x + r.randint(20, 300), y + r.randint(20, 300)))
    b = io.BytesIO(); im.save(b, "PNG")
    return b.getvalue(), "fake-model"


def test_classify():
    assert S.classify_story("XYZ IPO allotment status out") == "allotment"
    assert S.classify_story("ABC lists at 20% premium on debut") == "listing_day"
    assert S.classify_story("DEF IPO GMP rises to Rs 40") == "gmp"
    assert S.classify_story("GHI IPO opens today, price band Rs 100-110") == "ipo_open"
    assert S.detect_sector("Sai Urja SME IPO subscribed 45x") is None          # no 'ai' false positive
    assert S.detect_sector("Nifty closes higher; Sensex up") is None             # no 'nse' inside 'sensex'
    assert S.detect_sector("Himalayan Solar IPO") == "renewable"


def test_prompt_rules():
    p, c = S.build_scene_prompt("Tata Motors shares jump after Q2 results", "", "slug")
    assert "Tata" not in p                                  # company names never reach the model
    assert "no words" in p and "anonymous" in p


def test_variety_and_output():
    titles = ["A IPO opens today price band", "B IPO GMP", "C allotment status", "D lists at premium",
              "E SME IPO subscribed", "Sensex closing bell", "SEBI new rules", "F pharma Q2 results"]
    seen = set()
    for i, t in enumerate(titles):
        r = S.generate_scene_image(t, slug=f"s{i}", out_dir=TMP, generator=fake)
        assert r and Path(r["path"]).exists()
        seen.add(r["combo"]["scene_id"])
        data = Path(r["path"]).read_bytes()
        assert data[:2] == b"\xff\xd8" and b"trainedAlgorithmicMedia" in data
        assert Image.open(r["path"]).size == (1200, 675)
    assert len(seen) == len(titles)


def test_failure_returns_none():
    assert S.generate_scene_image("x", slug="fail", out_dir=TMP, generator=lambda p: (None, "boom")) is None


def test_daily_cap(monkeypatch=None):
    import os
    os.environ["SCENE_MAX_PER_DAY"] = "0"
    try:
        assert S.generate_scene_image("x", slug="cap", out_dir=TMP, generator=fake) is None
    finally:
        os.environ.pop("SCENE_MAX_PER_DAY")


def test_monthly_budget_cap():
    import os, json
    old = S.HISTORY_FILE
    S.HISTORY_FILE = TMP / "budget_hist.json"
    os.environ["SCENE_MONTHLY_BUDGET_USD"] = "0.1"   # room for one cheap image, not two
    try:
        calls = []
        def cheap(p):
            calls.append(p)
            data, _ = fake(p)
            return data, "gemini-2.5-flash-image"
        assert S.generate_scene_image("Alpha IPO opens", slug="b1", out_dir=TMP, generator=cheap)
        spent = json.loads(S.HISTORY_FILE.read_text())["spend_usd"]
        assert abs(sum(spent.values()) - 0.039) < 1e-6
        assert S.generate_scene_image("Beta IPO GMP", slug="b2", out_dir=TMP, generator=cheap) is None
        assert len(calls) == 1                        # the second call never reached the paid API
    finally:
        os.environ.pop("SCENE_MONTHLY_BUDGET_USD")
        S.HISTORY_FILE = old


def test_alternates_between_gemini_and_pollinations():
    import os
    old = (S.HISTORY_FILE, S._gemini_generate, S._pollinations_generate)
    S.HISTORY_FILE = TMP / "alt_hist.json"
    os.environ["POLLINATIONS_API_KEY"] = "test"
    used = []
    def g(p):
        used.append("gemini"); d, _ = fake(p + "g"); return d, "gemini-2.5-flash-image"
    def pol(p):
        used.append("pollinations"); d, _ = fake(p + "p"); return d, "pollinations/zimage"
    S._gemini_generate, S._pollinations_generate = g, pol
    try:
        for i, t in enumerate(["A IPO opens today", "B IPO GMP rises", "C allotment status", "D lists at premium"]):
            r = S.generate_scene_image(t, slug=f"alt{i}", out_dir=TMP)
            assert r
        assert used == ["gemini", "pollinations", "gemini", "pollinations"]
        import json
        spend = json.loads(S.HISTORY_FILE.read_text())["spend_usd"]
        assert abs(sum(spend.values()) - 2 * 0.039) < 1e-6        # Pollinations not charged to the Gemini budget
    finally:
        os.environ.pop("POLLINATIONS_API_KEY")
        S.HISTORY_FILE, S._gemini_generate, S._pollinations_generate = old


def test_falls_back_to_other_provider():
    import os
    old = (S.HISTORY_FILE, S._gemini_generate, S._pollinations_generate)
    S.HISTORY_FILE = TMP / "fb_hist.json"
    os.environ["POLLINATIONS_API_KEY"] = "test"
    S._gemini_generate = lambda p: (None, "402 Payment Required")
    S._pollinations_generate = lambda p: (fake(p)[0], "pollinations/zimage")
    try:
        r = S.generate_scene_image("E IPO opens", slug="fb", out_dir=TMP)
        assert r and r["model"] == "pollinations/zimage"
    finally:
        os.environ.pop("POLLINATIONS_API_KEY")
        S.HISTORY_FILE, S._gemini_generate, S._pollinations_generate = old
