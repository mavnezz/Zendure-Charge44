"""Setup and options dialogs: the tariff step leads to the fixed-price step or
the Tibber step, and only that one asks for its field."""
from __future__ import annotations

import asyncio
import sys
import types
from unittest.mock import MagicMock

import pytest


class _Flow:
    """Just enough of HA's flow base for the steps: forms and entries as dicts."""

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()

    def async_show_form(self, *, step_id, data_schema=None, errors=None, **_):
        return {"type": "form", "step_id": step_id, "errors": errors or {}}

    def async_create_entry(self, *, title, data, **_):
        return {"type": "create_entry", "title": title, "data": data}

    def async_abort(self, *, reason):
        return {"type": "abort", "reason": reason}

    def _async_current_entries(self):
        return []


sys.modules["homeassistant.config_entries"].ConfigFlow = _Flow
sys.modules["homeassistant.config_entries"].OptionsFlow = type("OptionsFlow", (_Flow,), {})
selector = sys.modules.get("homeassistant.helpers.selector") or types.ModuleType(
    "homeassistant.helpers.selector"
)
for name in (
    "EntitySelector", "EntitySelectorConfig", "NumberSelector", "NumberSelectorConfig",
    "NumberSelectorMode", "SelectOptionDict", "SelectSelector", "SelectSelectorConfig",
    "SelectSelectorMode",
):
    setattr(selector, name, MagicMock())
sys.modules["homeassistant.helpers.selector"] = selector

from charge44 import config_flow  # noqa: E402
from charge44.const import (  # noqa: E402
    CONF_FIXED_PRICE,
    CONF_FORECAST_ENTITY,
    CONF_TARIFF,
    CONF_TIBBER_HOME_ID,
    CONF_TIBBER_TOKEN,
    TARIFF_FIXED,
    TARIFF_TIBBER,
)

DEVICES = {"zendure_sn": "HUB", "shelly_id": "shellypro3em-1", "zendure_battery_sns": []}


@pytest.fixture(autouse=True)
def tibber(monkeypatch):
    class _Client:
        def __init__(self, session, token, home_id=None):
            self.token = token

        async def async_get_homes(self):
            return [{"id": "home-1"}] if self.token == "good" else []

    monkeypatch.setattr(config_flow, "TibberApiClient", _Client)


def _run(coro):
    return asyncio.run(coro)


def _setup():
    flow = config_flow.Charge44ConfigFlow()
    flow.hass = MagicMock()
    flow._devices = dict(DEVICES)
    return flow


def _options(data, options=None):
    entry = MagicMock()
    entry.data, entry.options = data, options or {}
    flow = config_flow.Charge44OptionsFlow(entry)
    flow.hass = MagicMock()
    return flow


def test_setup_fixed_price_asks_only_for_the_price():
    flow = _setup()
    r = _run(flow.async_step_tariff({CONF_TARIFF: TARIFF_FIXED, CONF_FORECAST_ENTITY: "sensor.pv"}))
    assert r == {"type": "form", "step_id": "fixed_price", "errors": {}}
    r = _run(flow.async_step_fixed_price({CONF_FIXED_PRICE: 31.5}))
    assert r["type"] == "create_entry"
    assert r["data"] == {
        **DEVICES,
        CONF_FORECAST_ENTITY: "sensor.pv",
        CONF_TARIFF: TARIFF_FIXED,
        CONF_FIXED_PRICE: 31.5,
    }


def test_setup_fixed_price_needs_a_price():
    flow = _setup()
    _run(flow.async_step_tariff({CONF_TARIFF: TARIFF_FIXED}))
    r = _run(flow.async_step_fixed_price({CONF_FIXED_PRICE: 0}))
    assert r["step_id"] == "fixed_price"
    assert r["errors"] == {CONF_FIXED_PRICE: "fixed_price_required"}


def test_setup_tibber_asks_only_for_the_token():
    flow = _setup()
    r = _run(flow.async_step_tariff({CONF_TARIFF: TARIFF_TIBBER}))
    assert r["step_id"] == "tibber"
    r = _run(flow.async_step_tibber({CONF_TIBBER_TOKEN: "bad"}))
    assert r["errors"] == {"base": "invalid_token"}
    r = _run(flow.async_step_tibber({CONF_TIBBER_TOKEN: " good "}))
    assert r["type"] == "create_entry"
    assert r["data"][CONF_TIBBER_TOKEN] == "good"
    assert r["data"][CONF_TIBBER_HOME_ID] == "home-1"


def test_setup_tibber_without_token_runs_without_prices():
    flow = _setup()
    _run(flow.async_step_tariff({CONF_TARIFF: TARIFF_TIBBER}))
    r = _run(flow.async_step_tibber({CONF_TIBBER_TOKEN: ""}))
    assert r["type"] == "create_entry"
    assert r["data"] == DEVICES


def test_options_to_fixed_price_and_back_keep_the_other_setting():
    tibber_entry = {**DEVICES, CONF_TIBBER_TOKEN: "good", CONF_TIBBER_HOME_ID: "home-1"}
    flow = _options(tibber_entry)
    r = _run(flow.async_step_init({CONF_TARIFF: TARIFF_FIXED}))
    assert r["step_id"] == "fixed_price"
    r = _run(flow.async_step_fixed_price({CONF_FIXED_PRICE: 29.9}))
    opts = r["data"]
    assert opts == {CONF_TARIFF: TARIFF_FIXED, CONF_FIXED_PRICE: 29.9}  # token stays in data

    flow = _options(tibber_entry, opts)
    r = _run(flow.async_step_init({CONF_TARIFF: TARIFF_TIBBER}))
    assert r["step_id"] == "tibber"
    r = _run(flow.async_step_tibber({CONF_TIBBER_TOKEN: "good"}))
    assert r["data"] == {
        CONF_TARIFF: TARIFF_TIBBER,
        CONF_FIXED_PRICE: 29.9,  # remembered for the next switch
        CONF_TIBBER_TOKEN: "good",
        CONF_TIBBER_HOME_ID: "home-1",
    }


def test_options_tibber_with_empty_token_drops_it():
    flow = _options({**DEVICES}, {CONF_TIBBER_TOKEN: "good", CONF_TIBBER_HOME_ID: "home-1"})
    _run(flow.async_step_init({CONF_TARIFF: TARIFF_TIBBER}))
    r = _run(flow.async_step_tibber({CONF_TIBBER_TOKEN: ""}))
    assert r["data"] == {CONF_TARIFF: TARIFF_TIBBER}
