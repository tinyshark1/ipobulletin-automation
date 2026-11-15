import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import content.article_generator as AG
import content.text_spend_guard as TG

TOPIC = {"title": "SRIT India IPO opens", "entity": "SRIT India"}


def _write_spend(tmp_path, monkeypatch, usd):
    f = tmp_path / "text_spend.json"
    f.write_text(json.dumps({"spend_usd": {TG._month_key(): usd}, "calls": {}, "tokens": {}}), encoding="utf-8")
    monkeypatch.setattr(TG, "TEXT_SPEND_FILE", f)


def _fail_if_gemini_called(*a, **k):
    raise AssertionError("Gemini text must not be called when the budget cap is reached")


def test_budget_default_is_20(monkeypatch):
    monkeypatch.delenv("GEMINI_TEXT_MONTHLY_BUDGET_USD", raising=False)
    assert TG.get_monthly_text_budget() == 20.0


def test_cap_reached_skips_gemini_and_claude_only_when_enabled(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GEMINI_TEXT_MONTHLY_BUDGET_USD", "15")
    _write_spend(tmp_path, monkeypatch, 15.0)
    monkeypatch.setattr(AG, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(AG, "ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(AG.urllib.request, "urlopen", _fail_if_gemini_called)
    import google.genai
    monkeypatch.setattr(google.genai, "Client", _fail_if_gemini_called)
    claude_calls = []
    monkeypatch.setattr(AG, "generate_article_claude",
                        lambda t, dossier=None: claude_calls.append(t) or None)

    assert AG.generate_article_gemini(TOPIC) is None
    assert "[TEXT GUARD] Monthly Gemini text budget reached" in capsys.readouterr().out

    monkeypatch.delenv("ALLOW_CLAUDE_FALLBACK", raising=False)
    AG.generate_article(TOPIC)
    assert claude_calls == []                      # publishing is Gemini / Vertex only by default (owner, 9 Oct)
    monkeypatch.setenv("ALLOW_CLAUDE_FALLBACK", "on")
    AG.generate_article(TOPIC)
    assert claude_calls == [TOPIC]                 # optional extra fallback when explicitly enabled


def test_under_cap_still_tries_gemini(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_TEXT_MONTHLY_BUDGET_USD", "15")
    _write_spend(tmp_path, monkeypatch, 1.0)
    monkeypatch.setattr(AG, "GEMINI_API_KEY", "test-key")
    import google.genai
    monkeypatch.setattr(google.genai, "Client", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no network")))
    attempts = []
    monkeypatch.setattr(AG.urllib.request, "urlopen",
                        lambda *a, **k: attempts.append(1) or (_ for _ in ()).throw(RuntimeError("no network")))
    assert AG.generate_article_gemini(TOPIC) is None
    assert attempts, "Gemini REST path should be attempted while under budget"
