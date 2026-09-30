import io, json, sys, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from PIL import Image

import media.branding as B
import media.logo_policy as LP
import media.scene_image_engine as S

W, H = 1200, 675
LABEL = "AI-generated illustration"


def _png(size, color):
    b = io.BytesIO()
    Image.new("RGBA", size, color).save(b, "PNG")
    return b.getvalue()


def _jpeg(size=(1344, 768), color=(120, 120, 120)):
    b = io.BytesIO()
    Image.new("RGB", size, color).save(b, "PNG")
    return b.getvalue()


def _disjoint(a, b):
    return not B.boxes_overlap(a, b)


@pytest.fixture(autouse=True)
def logo_files(tmp_path, monkeypatch):
    monkeypatch.setattr(LP, "SOURCES_FILE", tmp_path / "logo_sources.json")
    monkeypatch.setattr(LP, "BLOCKLIST_FILE", tmp_path / "logo_blocklist.json")
    monkeypatch.setattr(S, "HISTORY_FILE", tmp_path / "hist.json")
    monkeypatch.delenv("WATERMARK_TILE_OPACITY", raising=False)
    return tmp_path


# ---------------------------------------------------------------- watermark placement
def test_pill_bottom_right_and_clear_of_ai_label():
    img, lay = B.apply_branding(Image.new("RGB", (W, H), (128, 128, 128)), ai_label=LABEL)
    assert lay["pill_corner"] == "bottom-right"
    assert lay["label"][0] < W / 2 and lay["pill"][2] > W / 2
    assert _disjoint(lay["pill"], lay["label"])
    # opaque white text on a ~55% black background
    assert all(hi >= 250 for _, hi in img.crop(lay["pill"]).getextrema())
    x0, y0, x1, y1 = lay["pill"]
    bg = img.getpixel((x0 + 4, (y0 + y1) // 2))
    assert 45 <= bg[0] <= 70          # 128 * (1 - 140/255) ~ 58


@pytest.mark.parametrize("size", [(1200, 675), (1200, 630), (800, 450)])
def test_label_and_pill_never_overlap_at_any_size(size):
    _, lay = B.apply_branding(Image.new("RGB", size, (90, 90, 90)), ai_label=LABEL)
    assert lay["pill"] and _disjoint(lay["pill"], lay["label"])
    assert lay["pill"][2] <= size[0] and lay["pill"][3] <= size[1]


def test_pill_moves_away_from_logo_and_tile_is_skipped():
    base = Image.new("RGB", (W, H), (30, 60, 90))
    logo_box = (900, 560, 1180, 660)                      # logo sitting in the bottom-right corner
    base.paste((250, 10, 10), logo_box)
    img, lay = B.apply_branding(base, ai_label=LABEL, logo_boxes=[logo_box])
    assert lay["pill_corner"] != "bottom-right"
    assert _disjoint(lay["pill"], logo_box) and _disjoint(lay["pill"], lay["label"])
    assert lay["tile"] is False
    assert img.crop(logo_box).tobytes() == base.crop(logo_box).tobytes()   # logo untouched


def test_pill_skipped_rather_than_drawn_on_a_logo():
    everywhere = [(0, 0, W, 80), (0, H - 80, W, H)]
    img, lay = B.apply_branding(Image.new("RGB", (W, H)), ai_label=None, logo_boxes=everywhere)
    assert lay["pill"] is None


def test_tile_opacity_default_and_disable(monkeypatch):
    base = Image.new("RGB", (W, H), (0, 0, 0))
    img, lay = B.apply_branding(base, ai_label=None)
    assert B.tile_opacity() == pytest.approx(0.06) and lay["tile"] is True
    top = img.crop((0, 0, W, 300))
    assert 0 < top.getextrema()[0][1] <= 30    # faint
    monkeypatch.setenv("WATERMARK_TILE_OPACITY", "0")
    img0, lay0 = B.apply_branding(base, ai_label=None)
    assert lay0["tile"] is False
    assert img0.crop((0, 0, W, 300)).getextrema()[0][1] == 0


# ---------------------------------------------------------------- scene logo inset
def _record(name="SRIT India Limited", license_name="CC BY-SA 4.0"):
    assert LP.record_logo_source(name, "wikimedia_commons", "https://commons.wikimedia.org/wiki/File:SRIT_logo.png",
                                 "https://upload.wikimedia.org/SRIT_logo.png", license_name)


def test_scene_logo_inset_top_left_clear_of_label_and_pill():
    logo = _png((100, 40), (200, 30, 30, 255))
    jpeg, _, lay = S.finish_image_with_layout(_jpeg(), LABEL, "desc", logo_bytes=logo)
    img = Image.open(io.BytesIO(jpeg)).convert("RGB")
    box = lay["logo"]
    assert box[0] < W * 0.1 and box[1] < H * 0.1                     # top-left corner
    assert box[2] - box[0] <= W * 0.14 + 1                            # max ~14% of width
    assert _disjoint(box, lay["label"]) and _disjoint(box, lay["pill"])
    assert lay["tile"] is False
    # white card around the unmodified (unscaled, same colour) logo
    pad = (box[2] - box[0] - 100) // 2
    assert img.getpixel((box[0] + 2, (box[1] + box[3]) // 2))[0] > 240
    r, g, b = img.getpixel((box[0] + pad + 50, box[1] + pad + 20))
    assert abs(r - 200) < 15 and abs(g - 30) < 15 and abs(b - 30) < 15


def test_large_logo_is_scaled_down_not_dominant():
    jpeg, _, lay = S.finish_image_with_layout(_jpeg(), LABEL, "d", logo_bytes=_png((2000, 800), (0, 0, 255, 255)))
    x0, y0, x1, y1 = lay["logo"]
    assert (x1 - x0) <= W * 0.14 + 1 and (x1 - x0) * (y1 - y0) < W * H * 0.03


def test_scene_uses_recorded_logo_and_never_sends_name_to_model(monkeypatch, tmp_path):
    _record()
    monkeypatch.setattr(LP, "download", lambda url: _png((120, 48), (10, 120, 10, 255)))
    prompts = []
    def gen(p):
        prompts.append(p)
        return _jpeg(), "fake-model"
    r = S.generate_scene_image("SRIT India IPO opens: price band and GMP", slug="srit", out_dir=tmp_path,
                               generator=gen, company_name="SRIT India Limited")
    assert r and r["logo"]["license"] == "CC BY-SA 4.0"
    assert all("SRIT" not in p and "srit" not in p.lower() for p in prompts)
    assert "Logo: SRIT India Limited" in r["caption"]


@pytest.mark.parametrize("setup", ["unknown_license", "blocked", "not_recorded"])
def test_scene_skips_logo_when_not_allowed(monkeypatch, tmp_path, setup):
    if setup == "unknown_license":
        assert not LP.record_logo_source("SRIT India", "wikimedia_commons", "u", "f", "unknown")
    elif setup == "blocked":
        _record()
        LP.BLOCKLIST_FILE.write_text(json.dumps({"blocked": [{"company": "SRIT India Ltd", "reason": "takedown"}]}))
    monkeypatch.setattr(LP, "download", lambda url: pytest.fail("logo must not be downloaded"))
    r = S.generate_scene_image("SRIT India IPO opens", slug="x", out_dir=tmp_path,
                               generator=lambda p: (_jpeg(), "fake-model"), company_name="SRIT India Limited")
    assert r and r["logo"] is None


# ---------------------------------------------------------------- logo composites
def test_identity_card_logo_small_and_pill_clear(monkeypatch):
    import media.ai_image_generator as A
    lay = {}
    out = A.compose_identity_card("SRIT India IPO opens", "SRIT India", "general_retail",
                                  logo_bytes=_png((600, 300), (0, 0, 200, 255)), layout_out=lay)
    Image.open(io.BytesIO(out)).verify()
    assert lay["logo"] and lay["tile"] is False
    lw = lay["logo"][2] - lay["logo"][0]
    assert lw <= A.TARGET_W * 0.14
    assert _disjoint(lay["pill"], lay["logo"]) and _disjoint(lay["pill"], lay["label"])


def test_plinth_pill_avoids_every_logo(monkeypatch):
    import media.ndtv_plinth_engine as N
    monkeypatch.setattr(N, "generate_pollinations_image", lambda p: _jpeg((1200, 630), (70, 90, 110)))
    monkeypatch.setattr(N, "fetch_company_logo", lambda c: (_png((400, 160), (200, 0, 0, 255)), "https://x/logo.png"))
    lay = {}
    out, _, _ = N.generate_ndtv_plinth_composite("NTPC", "Power sector stocks rally: NTPC, Tata Power", "power_steel",
                                                 layout_out=lay)
    assert out and lay["logos"] and lay["tile"] is False
    for lb in lay["logos"]:
        assert _disjoint(lay["pill"], lb)
        assert (lb[2] - lb[0]) <= N.TARGET_W * 0.14 + 1


# ---------------------------------------------------------------- metadata
NS = {"dc": "http://purl.org/dc/elements/1.1/", "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
      "photoshop": "http://ns.adobe.com/photoshop/1.0/", "xmpRights": "http://ns.adobe.com/xap/1.0/rights/",
      "Iptc4xmpExt": "http://iptc.org/std/Iptc4xmpExt/2008-02-29/"}


def _xmp(jpeg: bytes):
    start = jpeg.index(b"<x:xmpmeta")
    end = jpeg.index(b"</x:xmpmeta>") + len(b"</x:xmpmeta>")
    return ET.fromstring(jpeg[start:end].decode("utf-8")).find(".//rdf:Description", NS)


def test_xmp_brand_fields():
    jpeg, _ = S.finish_image(_jpeg(), LABEL, 'Theme: "IPO" & <market>')
    Image.open(io.BytesIO(jpeg)).verify()
    d = _xmp(jpeg)
    a = lambda ns, k: d.get(f"{{{NS[ns]}}}{k}")
    assert d.find("dc:creator/rdf:Seq/rdf:li", NS).text == "Team IPO Bulletin"
    assert a("photoshop", "Credit") == "IPO Bulletin (ipobulletin.com)"
    assert d.find("dc:rights/rdf:Alt/rdf:li", NS).text == (
        "(c) IPO Bulletin, ipobulletin.com. Reuse allowed only with credit and a link to the source article.")
    assert a("xmpRights", "WebStatement") == "https://ipobulletin.com/content-license/"
    assert a("Iptc4xmpExt", "DigitalSourceType").endswith("trainedAlgorithmicMedia")
    assert d.find("dc:description/rdf:Alt/rdf:li", NS).text == 'Theme: "IPO" & <market>'


def test_xmp_without_ai_source_type():
    b = io.BytesIO(); Image.new("RGB", (10, 10)).save(b, "JPEG")
    d = _xmp(S.embed_xmp(b.getvalue(), "x", ai_generated=False))
    assert d.get(f"{{{NS['Iptc4xmpExt']}}}DigitalSourceType") is None
    assert d.find("dc:creator/rdf:Seq/rdf:li", NS).text == "Team IPO Bulletin"


# ---------------------------------------------------------------- logo policy
def _commons(monkeypatch, license_name):
    import media.ai_image_generator as A
    api = {"query": {"pages": {"1": {"title": "File:SRIT India logo.png", "imageinfo": [{
        "url": "https://upload.wikimedia.org/srit_logo.png", "descriptionurl": "https://commons.wikimedia.org/wiki/File:SRIT_India_logo.png",
        "mime": "image/png", "width": 800, "height": 300,
        "extmetadata": {"LicenseShortName": {"value": license_name}}}]}}}}

    class R(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): return False
    monkeypatch.setattr(A.urllib.request, "urlopen", lambda req, timeout=0: R(json.dumps(api).encode()))
    monkeypatch.setattr(LP, "download", lambda url: b"PNGDATA")
    return A


def test_commons_logo_recorded_with_licence(monkeypatch):
    A = _commons(monkeypatch, "Public domain")
    assert A.fetch_company_logo("SRIT India") == (b"PNGDATA", "https://upload.wikimedia.org/srit_logo.png")
    entry = LP.load_sources()["companies"][LP.company_key("SRIT India")]
    assert entry["license"] == "Public domain" and entry["source_url"].startswith("https://commons.wikimedia.org/wiki/")


def test_commons_logo_with_unknown_licence_is_skipped(monkeypatch):
    A = _commons(monkeypatch, "")
    assert A.fetch_company_logo("SRIT India") is None
    assert LP.load_sources()["companies"] == {}


def test_blocklisted_company_never_fetched(monkeypatch):
    import media.ai_image_generator as A
    LP.BLOCKLIST_FILE.write_text(json.dumps({"blocked": [{"company": "SRIT India", "reason": "takedown request"}]}))
    monkeypatch.setattr(A.urllib.request, "urlopen", lambda *a, **k: pytest.fail("no network for blocked logos"))
    assert A.fetch_company_logo("SRIT India Limited") is None
