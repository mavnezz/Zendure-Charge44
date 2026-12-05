"""Fixed tariff: the price timeline it feeds the plan, the coordinator side
(fetch, health, what the plan may do)."""
from __future__ import annotations

import asyncio
import datetime
from zoneinfo import ZoneInfo

import pytest

from charge44.fixed_price import fixed_prices
from charge44.optimizer import ACTIONS, NORMAL

BERLIN = ZoneInfo("Europe/Berlin")


@pytest.mark.parametrize(
    "day, today_slots",
    [
        (datetime.date(2026, 12, 18), 96),
        (datetime.date(2026, 3, 29), 92),  # clocks forward: 23 h
        (datetime.date(2026, 10, 25), 100),  # clocks back: 25 h
    ],
)
def test_one_price_in_every_quarter_of_today_and_tomorrow(day, today_slots):
    now = datetime.datetime(day.year, day.month, day.day, 14, 37, tzinfo=BERLIN)
    prices = fixed_prices(now, 0.3123)
    today, tomorrow = prices["today"], prices["tomorrow"]
    assert len(today) == today_slots
    assert len(tomorrow) == 96
    starts = [datetime.datetime.fromisoformat(p["startsAt"]) for p in today + tomorrow]
    assert starts[0] == datetime.datetime(day.year, day.month, day.day, tzinfo=BERLIN)
    assert all(b - a == datetime.timedelta(minutes=15) for a, b in zip(starts, starts[1:]))
    assert {p["total"] for p in today + tomorrow} == {0.3123}
    assert prices["current"] == {
        "startsAt": datetime.datetime(day.year, day.month, day.day, 14, 30, tzinfo=BERLIN).isoformat(),
        "total": 0.3123,
    }


def test_fetch_on_fixed_tariff_fills_the_timeline(coord):
    coord._fixed_price = 0.30
    coord._evaluate = lambda: None
    asyncio.run(coord._fetch_prices())
    assert len(coord.state.today_prices) >= 92
    assert len(coord.state.tomorrow_prices) >= 92
    assert coord.state.current_price == 0.30
    assert coord.state.slot_minutes == 15
    assert coord._replan_requested is True
    coord._replan_requested = False
    asyncio.run(coord._fetch_prices())
    assert coord._replan_requested is False  # same day, same prices


def test_fixed_tariff_never_reports_tibber_offline(coord):
    coord._fixed_price = 0.30
    coord._update_health()
    assert coord.state.health == "ok"


def test_plan_holds_and_charges_only_on_tibber(coord):
    assert coord._plan_actions() == ACTIONS
    coord._fixed_price = 0.30
    assert coord._plan_actions() == (NORMAL,)


@pytest.mark.parametrize("soc", [60, 8])
def test_fixed_tariff_plan_always_covers_the_house(coord, soc):
    """One price around the clock: without the limit the plan would hold (or
    charge, which holds too) to feed the hub's own draw. The battery covers the
    house; below SOC Min the reserve top-up takes over, as on Tibber."""
    coord.state.optimizer_enabled = True
    coord.state.min_soc = 10
    coord.state.target_soc = 100
    coord.state.battery_capacity = 3.84
    coord.state.temperature_guard = "ok"
    coord._fixed_price = 0.30
    coord._evaluate = lambda: None
    asyncio.run(coord._fetch_prices())
    coord.state.soc = soc
    coord.plan_now()
    assert len(coord.state.plan) >= 92
    assert {s["action"] for s in coord.state.plan} == {NORMAL}
    assert coord.state.next_charge_start is None
