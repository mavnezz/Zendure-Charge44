"""Prices for a fixed tariff, in the shape the Tibber client delivers.

The plan, the price sensors and the EUR counters all run on a price timeline.
A fixed tariff feeds them the same timeline with one price in every slot:
today and tomorrow in 15-minute slots, so the horizon always reaches the end
of tomorrow. Pure Python, no Home Assistant imports.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

SLOT = timedelta(minutes=15)


def _day(start: datetime, price: float) -> list[dict[str, Any]]:
    """Slots from local midnight `start` to the next local midnight. Stepped in
    UTC, so DST days get their 92 or 100 slots."""
    end = (start + timedelta(days=1)).astimezone(timezone.utc)
    t = start.astimezone(timezone.utc)
    out = []
    while t < end:
        out.append({"startsAt": t.astimezone(start.tzinfo).isoformat(), "total": price})
        t += SLOT
    return out


def fixed_prices(now: datetime, price: float) -> dict[str, Any]:
    """Tibber-shaped {current, today, tomorrow} at `price` (EUR/kWh); `now`
    is local time and sets what today is."""
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today = _day(midnight, price)
    tomorrow = _day(midnight + timedelta(days=1), price)
    quarter = now.replace(minute=now.minute - now.minute % 15, second=0, microsecond=0)
    return {
        "current": {"startsAt": quarter.isoformat(), "total": price},
        "today": today,
        "tomorrow": tomorrow,
    }
