import pytest

from ada.stt.cli import DEFAULT_MODEL, main, pick_model
from ada.stt.inference import Result


def test_english_routes_to_stock_whisper():
    assert pick_model("en", None, "base") == "base"
    assert pick_model("en", None, "small") == "small"
    assert pick_model("ta", None, "base") == DEFAULT_MODEL
    assert pick_model(None, None, "base") == DEFAULT_MODEL      # auto-detect stays on ADA
    assert pick_model("en", "my/model", "base") == "my/model"  # explicit --model always wins


def test_cli_loads_the_routed_model(monkeypatch, tmp_path, capsys):
    loaded = []

    class Fake:
        def __init__(self, model, **kw):
            loaded.append(model)

        def transcribe(self, path, **kw):
            return Result("hello", kw["language"], audio_seconds=1, elapsed_seconds=0.1)

    monkeypatch.setattr("ada.stt.inference.Transcriber", Fake)
    assert main([str(tmp_path / "a.wav"), "--language", "en"]) == 0
    assert loaded == ["base"] and capsys.readouterr().out.strip() == "hello"


def test_cli_help_does_not_need_model(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    assert "ada-stt" in capsys.readouterr().out


def test_real_time_factor():
    assert Result("x", "en", audio_seconds=10, elapsed_seconds=2).real_time_factor == 0.2
