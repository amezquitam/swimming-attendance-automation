"""
conftest.py — shared fixtures for all test modules.
Pytest loads this automatically before running any test.
"""

import json
import os
import pytest
from unittest.mock import MagicMock, patch


# ── Environment ───────────────────────────────────────────────────────────────

VALID_ENV = {
    "FORM_URL":           "https://forms.office.com/test",
    "NTFY_URL":           "https://ntfy.sh",
    "NTFY_TOPIC":         "test-topic",
    "HEADLESS":           "True",
    "LOGS_DIR":           "logs",
    "DEFAULT_TIMEOUT":    "1000",
    "EXECUTION_TIMEOUT":  "240",
}


@pytest.fixture(scope="session")
def valid_env() -> dict:
    """Full set of valid environment variables."""
    return VALID_ENV.copy()


@pytest.fixture(autouse=True)
def patch_env(monkeypatch):
    """
    Automatically inject valid env vars for every test so no real .env is needed.
    Individual tests can override specific keys with monkeypatch.setenv().
    """
    for key, value in VALID_ENV.items():
        monkeypatch.setenv(key, value)


# ── Module loader ─────────────────────────────────────────────────────────────

@pytest.fixture
def sf(monkeypatch, tmp_path):
    """
    Return a freshly imported swimming_form module with:
    - valid settings loaded
    - logger mocked (no real log files written)
    - working directory set to tmp_path (safe file I/O)
    """
    import importlib
    import sys

    monkeypatch.chdir(tmp_path)

    if "swimming_form" in sys.modules:
        del sys.modules["swimming_form"]

    import main as module
    module.settings = module.load_settings()
    module.logger   = MagicMock()
    return module


# ── User data ─────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_data() -> dict:
    """Minimal valid user data dict."""
    return {
        "full_name":    "Gino Pickard",
        "student_code": "2021114056",
        "week_topic":   "Freestyle stroke",
    }


@pytest.fixture
def data_file(tmp_path, sample_data) -> str:
    """
    Write sample_data to user_data.json inside tmp_path.
    Returns the full path to the file.
    """
    path = tmp_path / "user_data.json"
    path.write_text(json.dumps(sample_data))
    return str(path)


@pytest.fixture
def empty_data_file(tmp_path) -> str:
    """Write an empty JSON object to user_data.json."""
    path = tmp_path / "user_data.json"
    path.write_text("{}")
    return str(path)


# ── Logging ───────────────────────────────────────────────────────────────────

@pytest.fixture
def logs_dir(tmp_path) -> str:
    """Temporary logs directory that gets cleaned up automatically."""
    d = tmp_path / "logs"
    d.mkdir()
    return str(d)


# ── Notifications ─────────────────────────────────────────────────────────────

@pytest.fixture
def mock_notification(sf):
    """
    Patch send_notification so tests don't make real HTTP calls.
    Yields the MagicMock so tests can assert on calls.
    """
    with patch.object(sf, "send_notification") as mock:
        yield mock


@pytest.fixture
def mock_urlopen_success():
    """
    Patch urllib.request.urlopen to return a fake HTTP 200 response.
    Use when testing send_notification directly.
    """
    mock_response = MagicMock()
    mock_response.status = 200
    mock_response.__enter__ = lambda s: mock_response
    mock_response.__exit__ = MagicMock(return_value=False)

    with patch("urllib.request.urlopen", return_value=mock_response) as mock:
        yield mock


@pytest.fixture
def mock_urlopen_failure():
    """Patch urllib.request.urlopen to raise a network error."""
    with patch("urllib.request.urlopen", side_effect=Exception("Network error")) as mock:
        yield mock


# ── Playwright ────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_page():
    """
    A MagicMock that mimics a Playwright Page object.
    Async methods are set up with AsyncMock automatically via spec-less mocking.
    """
    from unittest.mock import AsyncMock

    page = MagicMock()
    page.goto               = AsyncMock()
    page.wait_for_load_state= AsyncMock()
    page.wait_for_timeout   = AsyncMock()
    page.query_selector     = AsyncMock(return_value=MagicMock())
    page.query_selector_all = AsyncMock(return_value=[])
    page.get_by_role        = MagicMock(return_value=MagicMock(
        count=AsyncMock(return_value=0)
    ))
    return page


@pytest.fixture
def mock_browser(mock_page):
    """A MagicMock that mimics a Playwright Browser + context chain."""
    from unittest.mock import AsyncMock

    context = MagicMock()
    context.new_page = AsyncMock(return_value=mock_page)

    browser = MagicMock()
    browser.new_context = AsyncMock(return_value=context)
    browser.close       = AsyncMock()
    return browser


@pytest.fixture
def mock_playwright(mock_browser):
    """
    Full async_playwright context manager mock.
    Patches playwright.async_api.async_playwright for the duration of a test.
    """
    from unittest.mock import AsyncMock

    chromium = MagicMock()
    chromium.launch = AsyncMock(return_value=mock_browser)

    playwright_instance      = MagicMock()
    playwright_instance.chromium = chromium

    async_ctx = MagicMock()
    async_ctx.__aenter__ = AsyncMock(return_value=playwright_instance)
    async_ctx.__aexit__  = AsyncMock(return_value=False)

    with patch("playwright.async_api.async_playwright", return_value=async_ctx):
        yield playwright_instance


# ── Question block builder ────────────────────────────────────────────────────

def make_question(input_el=None, radio_el=None):
    """
    Helper to build a fake Playwright question block element.

    Args:
        input_el:  element returned by query_selector for text inputs
        radio_el:  element returned by query_selector for radio inputs
    """
    from unittest.mock import AsyncMock, MagicMock

    question = MagicMock()

    async def selector(css):
        if "textInput" in css or 'type="text"' in css:
            return input_el or AsyncMock()
        return radio_el or AsyncMock()

    question.query_selector     = selector
    question.query_selector_all = AsyncMock(return_value=[AsyncMock()])
    return question


@pytest.fixture
def mock_questions(sample_data):
    """
    9 fake question blocks matching the form structure.
    Each has a pre-wired input or radio element.
    """
    from unittest.mock import AsyncMock

    inputs  = [AsyncMock() for _ in range(9)]
    radios  = [AsyncMock() for _ in range(9)]
    questions = [make_question(inputs[i], radios[i]) for i in range(9)]
    return questions, inputs, radios
