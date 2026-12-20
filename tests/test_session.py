"""Session login tests — credential lookup order; the SDK is always faked.

tests/conftest.py gives every test an empty home directory and no SHIOAJI_* env.
"""
import os

import pytest

from shioaji_depth import session
from shioaji_depth.session import ShioajiAuthError, login


@pytest.fixture
def sdk_calls(monkeypatch):
    """Replace shioaji.Shioaji with a fake; returns the kwargs its login() received."""
    calls = {}

    class FakeApi:
        def login(self, api_key, secret_key):
            calls.update(api_key=api_key, secret_key=secret_key)

    monkeypatch.setattr(session.shioaji, "Shioaji", lambda: FakeApi())
    return calls


def _write_credentials_file(home, text):
    directory = home / ".shioaji"
    directory.mkdir()
    (directory / ".env").write_text(text)


def test_login_missing_env_raises(monkeypatch):
    for k in ("SHIOAJI_API_KEY", "SHIOAJI_SECRET", "SHIOAJI_SECRET_KEY"):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(ShioajiAuthError):
        login()


def test_login_calls_sdk(monkeypatch):
    calls = {}

    class FakeApi:
        def login(self, api_key, secret_key):
            calls.update(api_key=api_key, secret_key=secret_key)

    import shioaji_depth.session as s

    monkeypatch.setattr(s.shioaji, "Shioaji", lambda: FakeApi())
    login(api_key="K", secret="S")
    assert calls == {"api_key": "K", "secret_key": "S"}


def test_login_accepts_secret_key_env(monkeypatch):
    calls = {}

    class FakeApi:
        def login(self, api_key, secret_key):
            calls.update(api_key=api_key, secret_key=secret_key)

    import shioaji_depth.session as s

    monkeypatch.delenv("SHIOAJI_SECRET", raising=False)
    monkeypatch.setenv("SHIOAJI_API_KEY", "EK")
    monkeypatch.setenv("SHIOAJI_SECRET_KEY", "ESK")  # doc-convention env name
    monkeypatch.setattr(s.shioaji, "Shioaji", lambda: FakeApi())
    login()
    assert calls == {"api_key": "EK", "secret_key": "ESK"}


def test_login_ignores_dotenv_in_cwd(tmp_path, monkeypatch, sdk_calls):
    (tmp_path / ".env").write_text("SHIOAJI_API_KEY=CWDK\nSHIOAJI_SECRET=CWDS\n")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ShioajiAuthError):
        login()
    assert sdk_calls == {}


def test_login_reads_home_credentials_file(fake_home, sdk_calls):
    _write_credentials_file(fake_home, "SHIOAJI_API_KEY=FK\nSHIOAJI_SECRET=FS\n")
    login()
    assert sdk_calls == {"api_key": "FK", "secret_key": "FS"}
    # The file is consulted, not exported into the process environment.
    assert "SHIOAJI_API_KEY" not in os.environ
    assert "SHIOAJI_SECRET" not in os.environ


def test_login_env_wins_over_file(fake_home, monkeypatch, sdk_calls):
    _write_credentials_file(fake_home, "SHIOAJI_API_KEY=FK\nSHIOAJI_SECRET=FS\n")
    monkeypatch.setenv("SHIOAJI_API_KEY", "EK")
    monkeypatch.setenv("SHIOAJI_SECRET_KEY", "ES")  # other accepted name than the file's
    login()
    assert sdk_calls == {"api_key": "EK", "secret_key": "ES"}


def test_login_file_fills_only_what_env_lacks(fake_home, monkeypatch, sdk_calls):
    _write_credentials_file(fake_home, "SHIOAJI_API_KEY=FK\nSHIOAJI_SECRET_KEY=FS\n")
    monkeypatch.setenv("SHIOAJI_API_KEY", "EK")
    login()
    assert sdk_calls == {"api_key": "EK", "secret_key": "FS"}


def test_login_args_win_over_env_and_file(fake_home, monkeypatch, sdk_calls):
    _write_credentials_file(fake_home, "SHIOAJI_API_KEY=FK\nSHIOAJI_SECRET=FS\n")
    monkeypatch.setenv("SHIOAJI_API_KEY", "EK")
    monkeypatch.setenv("SHIOAJI_SECRET", "ES")
    login(api_key="AK", secret="AS")
    assert sdk_calls == {"api_key": "AK", "secret_key": "AS"}
