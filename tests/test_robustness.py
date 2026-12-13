import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest

import benchmark
import config
import evaluate_content


ROOT = Path(__file__).resolve().parents[1]


class FakeAPIError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


@pytest.fixture
def fake_sdk(monkeypatch):
    google = ModuleType("google")
    genai = ModuleType("google.genai")
    errors = ModuleType("google.genai.errors")
    errors.APIError = FakeAPIError
    genai.Client = Mock()
    google.genai = genai
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    monkeypatch.setitem(sys.modules, "google.genai.errors", errors)
    return genai


@pytest.mark.parametrize("key", [None, "", "   "])
def test_missing_key(monkeypatch, tmp_path, fake_sdk, key):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    if key is None:
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    else:
        monkeypatch.setenv("GEMINI_API_KEY", key)
    with pytest.raises(ValueError, match="GEMINI_API_KEY not found"):
        config.get_client()
    fake_sdk.Client.assert_not_called()


@pytest.mark.parametrize("source", ["environment", "dotenv"])
def test_configured_key(monkeypatch, tmp_path, fake_sdk, source):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "placeholder")
    monkeypatch.delenv("GEMINI_API_KEY")
    if source == "environment":
        monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    else:
        (tmp_path / ".env").write_text("GEMINI_API_KEY=test-only\n")
    assert config.get_client() is fake_sdk.Client.return_value
    fake_sdk.Client.assert_called_once_with(api_key="test-only")


@pytest.mark.parametrize("code", [429, 500, 502, 503, 504])
def test_retry_transient(monkeypatch, fake_sdk, code):
    sleep = Mock()
    monkeypatch.setattr(config.time, "sleep", sleep)
    call = Mock(side_effect=[FakeAPIError(code), FakeAPIError(code), "response"])
    client = SimpleNamespace(models=SimpleNamespace(generate_content=call))
    assert config.generate_content(client, model="test") == "response"
    assert call.call_count == 3
    assert [item.args for item in sleep.call_args_list] == [(1,), (2,)]
    assert all(item.kwargs == {"model": "test"} for item in call.call_args_list)


@pytest.mark.parametrize("error", [FakeAPIError(400), FakeAPIError(401), FakeAPIError(403), ValueError("schema")])
def test_no_retry(monkeypatch, fake_sdk, error):
    sleep = Mock()
    monkeypatch.setattr(config.time, "sleep", sleep)
    call = Mock(side_effect=error)
    client = SimpleNamespace(models=SimpleNamespace(generate_content=call))
    with pytest.raises(type(error)) as exc:
        config.generate_content(client)
    assert exc.value is error
    call.assert_called_once()
    sleep.assert_not_called()


def test_retry_exhausted(monkeypatch, fake_sdk):
    sleep = Mock()
    monkeypatch.setattr(config.time, "sleep", sleep)
    error = FakeAPIError(429)
    call = Mock(side_effect=error)
    client = SimpleNamespace(models=SimpleNamespace(generate_content=call))
    with pytest.raises(FakeAPIError) as exc:
        config.generate_content(client)
    assert exc.value is error
    assert call.call_count == 3
    assert sleep.call_count == 2


def test_app_missing_database(tmp_path):
    shutil.copy(ROOT / "app.py", tmp_path / "app.py")
    result = subprocess.run([sys.executable, str(tmp_path / "app.py")], capture_output=True, text=True)
    assert result.returncode != 0
    assert "python data/generate_data.py" in result.stderr
    assert "Traceback" not in result.stderr
    assert not (tmp_path / "data").exists()


@pytest.mark.parametrize("module", [benchmark, evaluate_content])
@pytest.mark.parametrize("args", [[], ["invalid"]])
def test_invalid_cli(module, args, capsys):
    with pytest.raises(SystemExit) as exc:
        module.main(args)
    assert exc.value.code == 2
    assert "usage:" in capsys.readouterr().err


@pytest.mark.parametrize("module,mode,action", [
    (benchmark, "auto", "automated_benchmark"),
    (benchmark, "manual", "manual_benchmark"),
    (benchmark, "compare", "compare"),
    (evaluate_content, "prepare", "prepare_samples"),
    (evaluate_content, "summarize", "summarize"),
])
def test_cli_dispatch(monkeypatch, module, mode, action):
    handler = Mock()
    monkeypatch.setattr(module, action, handler)
    module.main([mode])
    handler.assert_called_once_with()


@pytest.mark.parametrize("module", [benchmark, evaluate_content])
def test_import_no_output_directory(tmp_path, module):
    src = tmp_path / "src"
    src.mkdir()
    shutil.copy(module.__file__, src / Path(module.__file__).name)
    result = subprocess.run([sys.executable, "-c", f"import {module.__name__}"], cwd=src, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert not (tmp_path / "results").exists()


def test_benchmark_creates_output_on_save(monkeypatch, tmp_path):
    out = tmp_path / "results"
    monkeypatch.setattr(benchmark, "OUT", out)
    benchmark.save("test.json", {"ok": True})
    assert (out / "test.json").is_file()
