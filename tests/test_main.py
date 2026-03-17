"""
Unit tests for Swimming Assistance Form Automation.
Run with: pytest tests/ -v
"""

import json
import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, mock_open


# ── Helpers to bootstrap the module under test ────────────────────────────────

def _load_module(env: dict):
    """
    Import swimming_form with a fake environment so tests never need a real .env.
    Each call reloads the module to get a clean state.
    """
    import importlib
    import sys

    with patch.dict(os.environ, env, clear=False):
        if "main" in sys.modules:
            del sys.modules["main"]
        import main as sf
        sf.settings = sf.load_settings()
        sf.logger = MagicMock()
    return sf


VALID_ENV = {
    "FORM_URL": "https://forms.office.com/test",
    "NTFY_URL": "https://ntfy.sh",
    "NTFY_TOPIC": "test-topic",
}


# ── Settings tests ────────────────────────────────────────────────────────────

class TestLoadSettings:
    def test_loads_required_settings(self):
        sf = _load_module(VALID_ENV)
        assert sf.settings["FORM_URL"] == "https://forms.office.com/test"
        assert sf.settings["NTFY_URL"] == "https://ntfy.sh"
        assert sf.settings["NTFY_TOPIC"] == "test-topic"

    def test_defaults_are_applied(self):
        sf = _load_module(VALID_ENV)
        assert sf.settings["LOGS_DIR"] == "logs"
        assert sf.settings["DEFAULT_TIMEOUT"] == "1000"
        assert sf.settings["EXECUTION_TIMEOUT"] == "240"
        assert sf.settings["HEADLESS"] == "True"

    def test_missing_required_setting_raises(self, monkeypatch):
        monkeypatch.delenv("FORM_URL", raising=False) 
        from main import SettingRequiredError, load_env_setting
        with pytest.raises(SettingRequiredError):
            load_env_setting("FORM_URL", required=True, or_="")

    def test_optional_setting_returns_default(self):
        from main import load_env_setting
        result = load_env_setting("NON_EXISTENT_KEY", required=False, or_="fallback")
        assert result == "fallback"

    def test_env_value_overrides_default(self):
        sf = _load_module({**VALID_ENV, "DEFAULT_TIMEOUT": "2000"})
        assert sf.settings["DEFAULT_TIMEOUT"] == "2000"


# ── Data helpers tests ────────────────────────────────────────────────────────

class TestDataHelpers:
    def test_load_data_returns_empty_dict_when_no_file(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        from main import load_data
        assert load_data() == {}

    def test_save_and_load_roundtrip(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        from main import save_data, load_data
        data = {"full_name": "Gino Pickard", "student_code": "2021114056"}
        save_data(data)
        assert load_data() == data

    def test_save_data_creates_file(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        from main import save_data
        save_data({"full_name": "Test"})
        assert (tmp_path / "user_data.json").exists()

    def test_load_data_parses_json_correctly(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        payload = {"full_name": "Ana", "student_code": "999", "week_topic": "Freestyle"}
        (tmp_path / "user_data.json").write_text(json.dumps(payload))
        from main import load_data
        assert load_data() == payload

    def test_save_data_overwrites_existing(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        from main import save_data, load_data
        save_data({"full_name": "Old"})
        save_data({"full_name": "New"})
        assert load_data()["full_name"] == "New"


# ── check_nullity tests ───────────────────────────────────────────────────────

class TestCheckNullity:
    def test_returns_object_when_not_none(self):
        from main import check_nullity
        obj = {"key": "value"}
        assert check_nullity(obj) is obj

    def test_raises_type_error_when_none(self):
        from main import check_nullity
        with pytest.raises(TypeError):
            check_nullity(None)

    def test_works_with_falsy_non_none_values(self):
        from main import check_nullity
        assert check_nullity(0) == 0
        assert check_nullity("") == ""
        assert check_nullity([]) == []


# ── Notification tests ────────────────────────────────────────────────────────

class TestSendNotification:
    def test_sends_correct_payload(self):
        sf = _load_module(VALID_ENV)
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.__enter__ = lambda s: mock_response
        mock_response.__exit__ = MagicMock(return_value=False)

        with patch("urllib.request.urlopen", return_value=mock_response) as mock_open:
            result = sf.send_notification("Test message", "✅")
            assert result == 200
            mock_open.assert_called_once()

    def test_handles_network_error_gracefully(self):
        sf = _load_module(VALID_ENV)
        with patch("urllib.request.urlopen", side_effect=Exception("Network error")):
            result = sf.send_notification("Test")
            assert result is None  # should not raise

    def test_notification_contains_correct_topic(self):
        sf = _load_module(VALID_ENV)
        captured = {}

        def fake_urlopen(req):
            captured["data"] = json.loads(req.data.decode())
            mock_resp = MagicMock()
            mock_resp.status = 200
            mock_resp.__enter__ = lambda s: mock_resp
            mock_resp.__exit__ = MagicMock(return_value=False)
            return mock_resp

        with patch("urllib.request.urlopen", fake_urlopen):
            sf.send_notification("Hello")

        assert captured["data"]["topic"] == "test-topic"
        assert "Hello" in captured["data"]["message"]


# ── Automation flow tests ─────────────────────────────────────────────────────

class TestRunAutomation:
    @pytest.mark.asyncio
    async def test_run_automation_calls_fill_form(self):
        sf = _load_module(VALID_ENV)
        config = {"full_name": "Gino", "student_code": "123", "week_topic": "Backstroke"}

        with patch.object(sf, "fill_form", new=AsyncMock()) as mock_fill:
            await sf.run_automation(config)
            mock_fill.assert_called_once_with(config)

    @pytest.mark.asyncio
    async def test_run_automation_handles_timeout(self):
        sf = _load_module({**VALID_ENV, "EXECUTION_TIMEOUT": "1"})
        config = {"full_name": "Gino", "student_code": "123", "week_topic": "Backstroke"}

        async def slow_fill(_):
            import asyncio
            await asyncio.sleep(999)

        with patch.object(sf, "fill_form", new=slow_fill):
            with patch.object(sf, "send_notification"):
                with pytest.raises(Exception):
                    await sf.run_automation(config)

    @pytest.mark.asyncio
    async def test_run_automation_handles_unexpected_error(self):
        sf = _load_module(VALID_ENV)
        config = {"full_name": "Gino", "student_code": "123", "week_topic": "Backstroke"}

        with patch.object(sf, "fill_form", new=AsyncMock(side_effect=RuntimeError("boom"))):
            with patch.object(sf, "send_notification") as mock_notif:
                with pytest.raises(RuntimeError):
                    await sf.run_automation(config)
                mock_notif.assert_called_once()


# ── Setup logging tests ───────────────────────────────────────────────────────

class TestSetupLogging:
    def test_creates_logs_directory(self, tmp_path):
        logs_dir = str(tmp_path / "logs")
        from main import setup_logging
        setup_logging(logs_dir)
        assert os.path.isdir(logs_dir)

    def test_returns_logger_instance(self, tmp_path):
        import logging
        logs_dir = str(tmp_path / "logs")
        from main import setup_logging
        log = setup_logging(logs_dir)
        assert isinstance(log, logging.Logger)
