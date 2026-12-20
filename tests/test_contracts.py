"""Contract resolution: shortcode -> rolling front-month (R1) leaf."""
import pytest

import shioaji_depth
from shioaji_depth import contracts
from shioaji_depth.contracts import resolve_contract


class _Leaf:
    def __init__(self, code):
        self.code = code


class _Group(dict):
    def __getattr__(self, k):
        return self[k]


def _fake_api():
    class A:
        pass

    api = A()
    api.Contracts = type("C", (), {})()
    api.Contracts.Futures = type("F", (), {})()
    api.Contracts.Futures.MXF = _Group(MXFR1=_Leaf("MXFR1"))
    api.Contracts.Futures.TXF = _Group(TXFR1=_Leaf("TXFR1"))
    api.Contracts.Futures.TMF = _Group(TMFR1=_Leaf("TMFR1"))
    return api


def test_resolve_shortcodes():
    api = _fake_api()
    assert resolve_contract(api, "MTX").code == "MXFR1"
    assert resolve_contract(api, "TXF").code == "TXFR1"
    assert resolve_contract(api, "TMF").code == "TMFR1"


def test_resolve_unknown_raises():
    api = _fake_api()
    try:
        resolve_contract(api, "NOPE")
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown contract")


class _TypedView:
    """Shape of the shioaji >= 1.7 contract views.

    An unknown name raises KeyError (not AttributeError) from attribute access,
    so ``hasattr`` on it raises instead of returning False. No dict API.
    """

    def __init__(self, **members):
        self._members = members

    def __getattr__(self, name):
        return self._members[name]

    def __getitem__(self, code):
        return self._members[code]


def _typed_view_api():
    api = _fake_api()
    api.Contracts.Futures = _TypedView(
        MXF=_TypedView(MXFR1=_Leaf("MXFR1"), MXFM4=_Leaf("MXFM4")),
        TXF=_TypedView(TXFR1=_Leaf("TXFR1")),
        TMF=_TypedView(TMFR1=_Leaf("TMFR1")),
    )
    return api


def test_typed_view_resolves_shortcodes():
    api = _typed_view_api()
    assert resolve_contract(api, "MTX").code == "MXFR1"
    assert resolve_contract(api, "TXF").code == "TXFR1"
    assert resolve_contract(api, "TMF").code == "TMFR1"


def test_typed_view_resolves_explicit_codes():
    api = _typed_view_api()
    assert resolve_contract(api, "MXFR1").code == "MXFR1"  # explicit rolling key
    assert resolve_contract(api, "MXFM4").code == "MXFM4"  # delivery month


def test_typed_view_unknown_raises_value_error():
    api = _typed_view_api()
    with pytest.raises(ValueError):
        resolve_contract(api, "NOPE")
    with pytest.raises(ValueError):
        resolve_contract(api, "MXFZ9")  # known group, unknown contract


def test_typed_view_missing_shortcode_group_raises_value_error():
    api = _typed_view_api()
    api.Contracts.Futures = _TypedView(TXF=_TypedView(TXFR1=_Leaf("TXFR1")))
    with pytest.raises(ValueError):
        resolve_contract(api, "MTX")


def test_plain_dict_groups_resolve_by_item():
    api = _fake_api()
    api.Contracts.Futures.MXF = {"MXFR1": _Leaf("MXFR1"), "MXFM4": _Leaf("MXFM4")}
    assert resolve_contract(api, "MTX").code == "MXFR1"
    assert resolve_contract(api, "MXFM4").code == "MXFM4"


def test_dict_group_without_rolling_key_falls_back_to_first_value():
    api = _fake_api()
    api.Contracts.Futures.MXF = {"MXFM4": _Leaf("MXFM4")}
    assert resolve_contract(api, "MTX").code == "MXFM4"


def test_public_shortcode_map():
    assert contracts.FUT_SHORTCODE_MAP == {"MTX": "MXF", "TXF": "TXF", "TMF": "TMF"}
    assert shioaji_depth.FUT_SHORTCODE_MAP is contracts.FUT_SHORTCODE_MAP
    assert contracts._FUT_SHORTCODE_MAP is contracts.FUT_SHORTCODE_MAP  # legacy alias
