"""Suite-wide isolation: no test may see real shioaji credentials."""
import pytest

_CREDENTIAL_VARS = ("SHIOAJI_API_KEY", "SHIOAJI_SECRET", "SHIOAJI_SECRET_KEY")


@pytest.fixture(autouse=True)
def fake_home(tmp_path_factory, monkeypatch):
    """Point the home directory at an empty tmp dir and clear SHIOAJI_* env vars.

    Returns the fake home, so a test can create ``.shioaji/.env`` inside it.
    """
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))  # Path.home() on Windows
    for name in _CREDENTIAL_VARS:
        monkeypatch.delenv(name, raising=False)
    return home
