"""Shioaji session login/logout helpers.

Each credential is looked up in order: explicit args, then environment
variables, then ``~/.shioaji/.env``. Accepted names (first non-empty wins):
- ``SHIOAJI_API_KEY``
- ``SHIOAJI_SECRET`` or ``SHIOAJI_SECRET_KEY`` (the latter matches shioaji's
  official documentation convention)

The file is read inside ``login()`` — never at import time — and only when the
args and environment leave a credential unset. It is not loaded into
``os.environ``. A ``.env`` in the working directory is NOT read.
Credentials are NEVER hard-coded here.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from dotenv import dotenv_values

import shioaji

logger = logging.getLogger(__name__)


class ShioajiAuthError(Exception):
    """Credentials missing or login failed."""


def _credentials_file() -> Path:
    return Path.home() / ".shioaji" / ".env"


def _read_credentials(source: Mapping[str, str | None]) -> tuple[str | None, str | None]:
    """Return (api_key, secret) from an env-style mapping."""
    # Accept both secret names — SHIOAJI_SECRET_KEY matches the shioaji-doc convention.
    return (
        source.get("SHIOAJI_API_KEY"),
        source.get("SHIOAJI_SECRET") or source.get("SHIOAJI_SECRET_KEY"),
    )


def login(
    api_key: str | None = None,
    secret: str | None = None,
) -> Any:
    """Create + log into a shioaji.Shioaji() session.

    Args:
        api_key: defaults to SHIOAJI_API_KEY from the environment, then from
            ``~/.shioaji/.env``
        secret: defaults to SHIOAJI_SECRET (or SHIOAJI_SECRET_KEY) from the
            environment, then from ``~/.shioaji/.env``

    Returns:
        Logged-in shioaji.Shioaji() instance (caller closes via ``logout``).

    Raises:
        ShioajiAuthError: if credentials are missing.
    """
    env_key, env_secret = _read_credentials(os.environ)
    api_key = api_key or env_key
    secret = secret or env_secret
    if not api_key or not secret:
        file_key, file_secret = _read_credentials(dotenv_values(_credentials_file()))
        api_key = api_key or file_key
        secret = secret or file_secret
    if not api_key or not secret:
        raise ShioajiAuthError(
            "SHIOAJI_API_KEY + SHIOAJI_SECRET (or SHIOAJI_SECRET_KEY) required "
            "(pass args, set env vars, or put them in ~/.shioaji/.env)"
        )
    api = shioaji.Shioaji()
    api.login(api_key=api_key, secret_key=secret)
    logger.info("[shioaji-depth] logged in")
    return api


def logout(api: Any) -> None:
    """Log out of a shioaji session."""
    api.logout()
    logger.info("[shioaji-depth] logged out")
