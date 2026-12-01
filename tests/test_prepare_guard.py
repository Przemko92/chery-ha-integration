"""The write-then-poll ordering of preparation plans."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.chery_europe import coordinator as coordinator_module
from custom_components.chery_europe.const import PREPARE_WRITE_GUARD
from custom_components.chery_europe.coordinator import (
    CheryEuropeDataUpdateCoordinator,
)
from custom_components.chery_europe.data import CheryData
from custom_components.chery_europe.prepare_plan import build_plan

VIN = "TESTVIN0000000001"


def _bare_coordinator() -> CheryEuropeDataUpdateCoordinator:
    coordinator = object.__new__(CheryEuropeDataUpdateCoordinator)
    coordinator._prepare_polled_at = None
    coordinator._prepare_written_at = None
    return coordinator


@pytest.mark.asyncio
async def test_a_plan_just_written_survives_the_first_poll():
    """The car still reports the old plan until it wakes and applies the write."""
    coordinator = _bare_coordinator()
    query = AsyncMock(return_value=[])
    coordinator.api = SimpleNamespace(query_travel_appointment=query)

    written = [build_plan(name="Wyjazd", travel_time="07:00")]
    coordinator.mark_prepare_written()
    data = CheryData(vin=VIN, prepare_plans=written)

    updated = await coordinator._merge_travel_appointment(data)

    assert updated is data
    assert [plan["travel_time"] for plan in updated.prepare_plans] == ["07:00"]
    query.assert_not_awaited()
    # Nothing was read, so no read timestamp is recorded either.
    assert coordinator._prepare_polled_at is None


@pytest.mark.asyncio
async def test_the_guard_expires_and_the_next_poll_reconciles():
    coordinator = _bare_coordinator()
    query = AsyncMock(return_value=[])
    coordinator.api = SimpleNamespace(query_travel_appointment=query)

    coordinator.mark_prepare_written()
    coordinator._prepare_written_at = datetime.now(UTC) - PREPARE_WRITE_GUARD - timedelta(seconds=1)
    data = CheryData(
        vin=VIN, prepare_plans=[build_plan(name="Wyjazd", travel_time="07:00")]
    )

    updated = await coordinator._merge_travel_appointment(data)

    query.assert_awaited_once()
    assert updated.prepare_plans == []
    assert coordinator._prepare_written_at is None


@pytest.mark.asyncio
async def test_ensure_online_skips_the_wake_for_an_online_car():
    coordinator = _bare_coordinator()
    coordinator.data = CheryData(vin=VIN, online=True)
    coordinator.async_wake = AsyncMock()

    assert await coordinator.async_ensure_online() is True
    coordinator.async_wake.assert_not_awaited()


@pytest.mark.asyncio
async def test_ensure_online_waits_until_the_car_reports_online(monkeypatch):
    coordinator = _bare_coordinator()
    coordinator.data = CheryData(vin=VIN, online=False)
    monkeypatch.setattr(coordinator_module, "WAKE_POLL_SECONDS", 0.01)

    async def wake() -> None:
        coordinator.data = CheryData(vin=VIN, online=True)

    coordinator.async_wake = AsyncMock(side_effect=wake)

    assert await coordinator.async_ensure_online(timeout=1) is True
    coordinator.async_wake.assert_awaited_once()


@pytest.mark.asyncio
async def test_ensure_online_does_not_block_a_silent_car(monkeypatch):
    coordinator = _bare_coordinator()
    coordinator.data = CheryData(vin=VIN, online=False)
    monkeypatch.setattr(coordinator_module, "WAKE_POLL_SECONDS", 0.01)
    coordinator.async_wake = AsyncMock()

    assert await coordinator.async_ensure_online(timeout=0.02) is False


def _polled_ago(minutes: int) -> datetime:
    return datetime.now(UTC) - timedelta(minutes=minutes)


@pytest.mark.asyncio
async def test_travel_query_is_not_repeated_within_the_hour():
    """Without a departure near by the plan is reused for a full hour."""
    coordinator = _bare_coordinator()
    query = AsyncMock(return_value=[])
    coordinator.api = SimpleNamespace(query_travel_appointment=query)
    coordinator._prepare_polled_at = _polled_ago(20)

    data = CheryData(
        vin=VIN, prepare_plans=[build_plan(name="Wyjazd", travel_time="07:00")]
    )

    updated = await coordinator._merge_travel_appointment(data)

    assert updated is data
    query.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_departure_close_by_is_re_read_after_fifteen_minutes():
    """A plan running within the near window is re-read every 15 minutes."""
    coordinator = _bare_coordinator()
    query = AsyncMock(return_value=[])
    coordinator.api = SimpleNamespace(query_travel_appointment=query)
    coordinator._prepare_polled_at = _polled_ago(20)

    upcoming = datetime.now(UTC) + timedelta(hours=1)
    data = CheryData(vin=VIN, prepare_next_departure=upcoming.isoformat())

    await coordinator._merge_travel_appointment(data)

    query.assert_awaited_once()


@pytest.mark.asyncio
async def test_a_departure_far_away_keeps_the_hourly_interval():
    """Tomorrow's plan does not justify a faster poll today."""
    coordinator = _bare_coordinator()
    query = AsyncMock(return_value=[])
    coordinator.api = SimpleNamespace(query_travel_appointment=query)
    coordinator._prepare_polled_at = _polled_ago(20)

    upcoming = datetime.now(UTC) + timedelta(hours=20)
    data = CheryData(vin=VIN, prepare_next_departure=upcoming.isoformat())

    updated = await coordinator._merge_travel_appointment(data)

    assert updated is data
    query.assert_not_awaited()
