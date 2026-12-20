"""Resolve user-given TAIFEX futures shortcodes to shioaji.Contract instances.

Maps common short symbols (MTX / TXF / TMF) to the rolling front-month contract
in ``api.Contracts.Futures.{group}.{group}R1`` (the shioaji standard rolling key).

Generic: no orchestration policy, no fixed symbol universe — callers pass the
shortcodes they want.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Short symbol -> primary contract group in api.Contracts.Futures.
FUT_SHORTCODE_MAP = {
    "MTX": "MXF",   # 小台 (Mini-TAIEX)
    "TXF": "TXF",   # 大台 (TAIEX)
    "TMF": "TMF",   # 微台 (Micro-TAIEX)
}
_FUT_SHORTCODE_MAP = FUT_SHORTCODE_MAP  # pre-0.1.4 name, kept for existing importers


def _attr(node: Any, name: str) -> Any:
    """Return ``node.<name>``, or None if the node has no such member.

    Never probe a contracts node with ``hasattr``: from shioaji 1.7 the groups
    are typed views whose attribute access raises ``KeyError`` for an unknown
    name, and ``hasattr`` only swallows ``AttributeError``.
    """
    try:
        return getattr(node, name)
    except (AttributeError, KeyError):
        return None


def _member(group: Any, name: str) -> Any:
    """Return ``group.<name>``, else ``group[<name>]``, else None."""
    found = _attr(group, name)
    if found is not None:
        return found
    try:
        return group[name]
    except (KeyError, TypeError, AttributeError):
        return None


def resolve_contract(api: Any, contract: str) -> Any:
    """Resolve a contract string to a shioaji.Contract instance.

    Strategy:
    - Shortcode (MTX/TXF/TMF): pick the rolling front-month from
      ``api.Contracts.Futures.{MXF/TXF/TMF}``. Prefers the explicit rolling key
      ``{group}R1`` (MXFR1/TXFR1/TMFR1 — shioaji standard).
    - Explicit delivery code (e.g. MXFM4): nested lookup by the 3-char prefix.

    Groups may be attr-accessors, dict-like, or typed views — each lookup tries
    attribute access first, then item access.

    Raises:
        ValueError: if the contract cannot be resolved.
    """
    fut = getattr(api.Contracts, "Futures", None)
    if fut is not None:
        if contract in FUT_SHORTCODE_MAP:
            group_key = FUT_SHORTCODE_MAP[contract]
            group = _attr(fut, group_key)
            if group is not None:
                # Prefer explicit rolling key (R1 = front-month rolling).
                leaf = _member(group, group_key + "R1")
                if leaf is not None:
                    return leaf
                # Fallback for dict-like groups: first value (dict iteration
                # unordered — last resort).
                items = _attr(group, "items")
                if items is not None:
                    for _k, v in items():
                        return v
                return group
        # Try explicit delivery code (e.g. MXFM4).
        group = _attr(fut, contract[:3])
        if group is not None:
            leaf = _member(group, contract)
            if leaf is not None:
                return leaf

    raise ValueError(f"could not resolve contract: {contract!r}")
