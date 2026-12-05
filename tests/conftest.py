"""Stubs so the plugin can be imported and exercised outside Home Assistant.

The coordinator pulls in `homeassistant.*` and `aiohttp` at import time. We
don't want HA installed for unit tests, so we replace those modules with
lightweight stand-ins before any plugin code is imported.
"""
from __future__ import annotations

import datetime
import sys
import types
from unittest.mock import MagicMock


def _make_module(name: str) -> types.ModuleType:
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    return mod


# --- homeassistant package tree ---
for name in (
    "homeassistant",
    "homeassistant.components",
    "homeassistant.components.mqtt",
    "homeassistant.config_entries",
    "homeassistant.core",
    "homeassistant.helpers",
    "homeassistant.helpers.aiohttp_client",
    "homeassistant.helpers.dispatcher",
    "homeassistant.helpers.entity_registry",
    "homeassistant.helpers.event",
    "homeassistant.helpers.storage",
    "homeassistant.util",
    "homeassistant.util.dt",
):
    if name not in sys.modules:
        _make_module(name)

sys.modules["homeassistant.config_entries"].ConfigEntry = MagicMock
sys.modules["homeassistant.core"].HomeAssistant = MagicMock
sys.modules["homeassistant.core"].ServiceCall = MagicMock
sys.modules["homeassistant.core"].callback = lambda f: f

# `homeassistant.const.Platform` and `homeassistant.helpers.config_validation`
# are only used by __init__.py for HA setup wiring; tests don't load __init__.
for extra in ("homeassistant.const", "homeassistant.helpers.config_validation"):
    if extra not in sys.modules:
        _make_module(extra)
sys.modules["homeassistant.const"].Platform = MagicMock()
sys.modules["homeassistant.helpers.dispatcher"].async_dispatcher_send = MagicMock()
sys.modules["homeassistant.helpers.event"].async_track_time_interval = MagicMock(
    return_value=lambda: None
)
sys.modules["homeassistant.helpers.aiohttp_client"].async_get_clientsession = (
    MagicMock()
)
sys.modules["homeassistant.components.mqtt"].async_publish = MagicMock()
sys.modules["homeassistant.helpers.storage"].Store = MagicMock


def _now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _parse_datetime(value: str) -> datetime.datetime | None:
    if not value:
        return None
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _as_local(value: datetime.datetime) -> datetime.datetime:
    return value.astimezone(datetime.timezone.utc)


sys.modules["homeassistant.util.dt"].now = _now
sys.modules["homeassistant.util.dt"].parse_datetime = _parse_datetime
sys.modules["homeassistant.util.dt"].utcnow = _now
sys.modules["homeassistant.util.dt"].as_local = _as_local
sys.modules["homeassistant.util.dt"].utc_from_timestamp = (
    lambda ts: datetime.datetime.fromtimestamp(ts, datetime.timezone.utc)
)

# --- aiohttp (only TibberApiClient touches it; we don't exercise that path) ---
if "aiohttp" not in sys.modules:
    aiohttp_stub = _make_module("aiohttp")
    aiohttp_stub.ClientSession = MagicMock
    aiohttp_stub.ClientError = Exception

# --- voluptuous (only used by __init__.py for service schemas, not by tests) ---
if "voluptuous" not in sys.modules:
    vol_stub = _make_module("voluptuous")
    vol_stub.Schema = MagicMock
    vol_stub.Required = MagicMock
    vol_stub.Optional = MagicMock

# --- expose plugin path on PYTHONPATH ---
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "custom_components"))


# --- shared fixtures ---
import pytest


@pytest.fixture
def coord():
    """Build a Charge44Coordinator with __new__ — no HA setup, fresh State."""
    from charge44.coordinator import Charge44Coordinator, State
    from charge44.load_profile import LoadProfile
    from charge44.standby import StandbyMeter

    obj = Charge44Coordinator.__new__(Charge44Coordinator)
    obj.state = State()
    obj.hass = MagicMock()
    obj.entry = MagicMock()
    obj.zendure_sn = "TESTSN"
    obj._battery_sns = []
    obj._forecast_entity = None
    obj._forecast_tomorrow_entity = None
    obj._tibber = None
    obj._fixed_price = None
    obj._last_published = None
    obj._last_publish_ts = 0.0
    obj._last_energy_ts = 0.0
    obj._last_acmode_ts = 0.0
    obj._acmode_forced = None
    obj._acmode_reconciled = False
    obj._charge_suppressed = False
    obj._reserve_active = False
    obj._stall_watch_since = None
    obj._charge_seen_ts = None
    obj._load = LoadProfile()
    obj._coverable = LoadProfile()
    obj._store = MagicMock()
    obj._standby = StandbyMeter()
    obj._eff_conv = None
    obj._standby_balance = None
    obj._plan_steps = []
    obj._plan_slot = None
    obj._plan_soc = None
    obj._plan_horizon = None
    obj._planning = False
    obj._replan_requested = False
    obj._has_current_price = False
    obj._last_price_ok_ts = 0.0
    # Planning runs in an executor task in HA; tests call plan_now() instead.
    obj._request_plan = lambda *args: None
    obj._publish_calls = []
    return obj
