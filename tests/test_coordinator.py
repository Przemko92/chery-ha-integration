# pyright: reportMissingImports=false
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

pytest.importorskip("homeassistant")

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.chery_europe.const import POST_COMMAND_REFRESH_DELAYS
from custom_components.chery_europe.coordinator import CheryEuropeDataUpdateCoordinator
from custom_components.chery_europe.data import CheryData
from custom_components.chery_europe.exceptions import CheryEuropeAuthError, CheryEuropeTimeoutError


DEMO_VEHICLE = {
    "vin": "DEMO1234567890",
    "fullName": "Tiggo 9 PHEV",
    "colorNameEn": "EXEED White",
    "carPicture": "https://example.com/car.png",
    "nickname": "Tiggo 9",
    "minTemperature": 16.0,
    "maxTemperature": 30.0,
}
DEMO_STATUS = {
    "dumpEnergy": "88",
    "pureElectricRange": "60",
    "mileageSurplus": "250",
    "averageFuel": "6.2",
}


def _coordinator(api):
    hass = Mock()
    hass.config_entries = Mock(async_update_entry=Mock())
    entry = SimpleNamespace(options={}, title="Chery Europe")
    with patch("custom_components.chery_europe.coordinator.DataUpdateCoordinator.__init__", return_value=None):
        coordinator = CheryEuropeDataUpdateCoordinator(hass, api, entry, timedelta(minutes=15))
    coordinator.hass = hass
    return coordinator


@pytest.mark.asyncio
async def test_coordinator_update_fetches_vehicle_status_for_first_vehicle():
    api = SimpleNamespace(
        get_vehicle_list=AsyncMock(return_value=[DEMO_VEHICLE]),
        get_vehicle_status=AsyncMock(return_value=DEMO_STATUS),
        get_vehicle_location=AsyncMock(
            return_value={"lat": "50.06", "lon": "19.93"}
        ),
        get_vehicle_authority=AsyncMock(return_value={}),
    )
    coordinator = _coordinator(api)
    device_registry = Mock(async_get_device=Mock(return_value=None))

    with patch("custom_components.chery_europe.coordinator.dr.async_get", return_value=device_registry):
        data = await coordinator._async_update_data()

    assert data.vin == "DEMO1234567890"
    assert data.battery_level == 88.0
    assert data.range_km == 310.0
    assert data.vehicle_full_name == "Tiggo 9 PHEV"
    assert data.vehicle_color_name_en == "EXEED White"
    assert data.average_fuel_consumption == 6.2
    assert data.min_temperature == 16.0
    assert data.max_temperature == 30.0
    assert data.latitude == pytest.approx(50.06)
    assert data.longitude == pytest.approx(19.93)
    api.get_vehicle_status.assert_awaited_once_with("DEMO1234567890")
    api.get_vehicle_location.assert_awaited_once_with("DEMO1234567890")


@pytest.mark.asyncio
async def test_last_data_update_does_not_flip_to_older_gps_time():
    """Status and location frames carry different resultTimes.

    Drive-watch reads status every 3 minutes and the full poll also reads
    location. Writing both clocks into one sensor made it jump between
    yesterday's GPS fix and today's vehicle frame.
    """
    status_at = datetime(2026, 11, 17, 10, 9, tzinfo=timezone.utc)
    location_at = datetime(2026, 11, 16, 18, 15, tzinfo=timezone.utc)
    status = {
        **DEMO_STATUS,
        "resultTime": str(int(status_at.timestamp() * 1000)),
    }
    location = {
        "lat": "50.06",
        "lon": "19.93",
        "resultTime": str(int(location_at.timestamp() * 1000)),
        "gpsTime": str(int(location_at.timestamp() * 1000)),
    }
    api = SimpleNamespace(
        get_vehicle_list=AsyncMock(return_value=[DEMO_VEHICLE]),
        get_vehicle_status=AsyncMock(return_value=status),
        get_vehicle_location=AsyncMock(return_value=location),
        get_vehicle_authority=AsyncMock(return_value={}),
    )
    coordinator = _coordinator(api)
    coordinator.async_set_updated_data = Mock(
        side_effect=lambda data: setattr(coordinator, "data", data)
    )
    device_registry = Mock(async_get_device=Mock(return_value=None))

    with patch(
        "custom_components.chery_europe.coordinator.dr.async_get",
        return_value=device_registry,
    ):
        first = await coordinator._async_update_data()
        coordinator.data = first
        second = await coordinator._async_update_data()
        coordinator.data = second
        await coordinator._async_drive_watch(None)

    assert first.last_updated.startswith("2026-11-17T10:09:00")
    assert second.last_updated == first.last_updated
    assert coordinator.data.last_updated == first.last_updated
    assert coordinator.data.gps_time.startswith("2026-11-16T18:15:00")


@pytest.mark.asyncio
async def test_poll_keeps_status_position_when_location_fix_is_older():
    """Driving: status lat/speed are live, queryVehicleLocation is still home.

    The location fix is the age of the last parked position. Painting it over
    the status frame leaves speed moving and the device tracker stuck.
    """
    driving = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)
    parked = datetime(2026, 12, 9, 8, 0, tzinfo=timezone.utc)
    status = {
        **DEMO_STATUS,
        "lat": "51.50",
        "lon": "-0.12",
        "vehicleSpeed": "113",
        "odometer": "4100",
        "resultTime": str(int(driving.timestamp() * 1000)),
    }
    location = {
        "lat": "51.40",
        "lon": "-0.10",
        "gpsTime": str(int(parked.timestamp() * 1000)),
        "resultTime": str(int(parked.timestamp() * 1000)),
    }
    api = SimpleNamespace(
        get_vehicle_list=AsyncMock(return_value=[DEMO_VEHICLE]),
        get_vehicle_status=AsyncMock(return_value=status),
        get_vehicle_location=AsyncMock(return_value=location),
        get_vehicle_authority=AsyncMock(return_value={}),
    )
    coordinator = _coordinator(api)
    device_registry = Mock(async_get_device=Mock(return_value=None))

    with patch(
        "custom_components.chery_europe.coordinator.dr.async_get",
        return_value=device_registry,
    ):
        data = await coordinator._async_update_data()

    assert data.latitude == pytest.approx(51.50)
    assert data.longitude == pytest.approx(-0.12)
    assert data.gps_speed == 113.0
    assert data.odometer_km == 4100.0


@pytest.mark.asyncio
async def test_coordinator_follows_the_selected_vehicle():
    other = {**DEMO_VEHICLE, "vin": "OTHERVIN1234567", "nickname": "Other"}
    api = SimpleNamespace(
        get_vehicle_list=AsyncMock(return_value=[DEMO_VEHICLE, other]),
        get_vehicle_status=AsyncMock(return_value=DEMO_STATUS),
        get_vehicle_location=AsyncMock(return_value=None),
        get_vehicle_authority=AsyncMock(return_value={209: 1}),
    )
    coordinator = _coordinator(api)
    coordinator.vin_filter = "OTHERVIN1234567"
    device_registry = Mock(async_get_device=Mock(return_value=None))

    with patch(
        "custom_components.chery_europe.coordinator.dr.async_get",
        return_value=device_registry,
    ):
        data = await coordinator._async_update_data()

    assert data.vin == "OTHERVIN1234567"
    assert data.vehicle_nickname == "Other"
    api.get_vehicle_status.assert_awaited_once_with("OTHERVIN1234567")
    assert coordinator.permissions == {209: 1}
    assert coordinator._permissions_loaded is True


@pytest.mark.asyncio
async def test_coordinator_overlays_charge_appointment_query():
    api = SimpleNamespace(
        get_vehicle_list=AsyncMock(return_value=[DEMO_VEHICLE]),
        get_vehicle_status=AsyncMock(return_value=DEMO_STATUS),
        get_vehicle_location=AsyncMock(return_value=None),
        get_vehicle_authority=AsyncMock(return_value={}),
        query_charge_appointment=AsyncMock(
            return_value=(
                True,
                {
                    "startTime": 1320,
                    "timeConsuming": 240,
                    "switchStatus": 1,
                    "cycleData": [1, 2, 3, 4, 5, 6, 7],
                },
            )
        ),
    )
    coordinator = _coordinator(api)
    device_registry = Mock(async_get_device=Mock(return_value=None))

    with patch(
        "custom_components.chery_europe.coordinator.dr.async_get",
        return_value=device_registry,
    ):
        data = await coordinator._async_update_data()

    assert data.scheduled_charge_enabled is True
    assert data.charge_appoint_plan["startTime"] == 1320
    api.query_charge_appointment.assert_awaited_once_with("DEMO1234567890")


@pytest.mark.asyncio
async def test_coordinator_keeps_plan_when_charge_query_fails():
    api = SimpleNamespace(
        get_vehicle_list=AsyncMock(return_value=[DEMO_VEHICLE]),
        get_vehicle_status=AsyncMock(return_value=DEMO_STATUS),
        get_vehicle_location=AsyncMock(return_value=None),
        get_vehicle_authority=AsyncMock(return_value={}),
        query_charge_appointment=AsyncMock(return_value=None),
    )
    coordinator = _coordinator(api)
    coordinator.data = CheryData(
        vin="DEMO1234567890",
        scheduled_charge_enabled=True,
        charge_appoint_plan={"startTime": 600, "timeConsuming": 120, "switchStatus": 1},
    )
    device_registry = Mock(async_get_device=Mock(return_value=None))

    with patch(
        "custom_components.chery_europe.coordinator.dr.async_get",
        return_value=device_registry,
    ):
        data = await coordinator._async_update_data()

    assert data.scheduled_charge_enabled is True
    assert data.charge_appoint_plan["startTime"] == 600


@pytest.mark.asyncio
async def test_coordinator_timeout_raises_update_failed():
    api = SimpleNamespace(
        get_vehicle_list=AsyncMock(side_effect=CheryEuropeTimeoutError("timeout")),
        get_vehicle_status=AsyncMock(),
    )
    coordinator = _coordinator(api)

    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()


@pytest.mark.asyncio
async def test_coordinator_auth_failure_requests_reauth():
    api = SimpleNamespace(
        get_vehicle_list=AsyncMock(side_effect=CheryEuropeAuthError("expired")),
        get_vehicle_status=AsyncMock(),
    )
    coordinator = _coordinator(api)

    with pytest.raises(ConfigEntryAuthFailed):
        await coordinator._async_update_data()


@pytest.mark.asyncio
async def test_post_command_refresh_waits_before_first_poll():
    """Stale telemetry must not overwrite optimistic state immediately."""
    coordinator = _coordinator(SimpleNamespace())
    events: list[tuple[str, float | None]] = []

    async def sleep(delay):
        events.append(("sleep", delay))

    async def refresh():
        events.append(("refresh", None))

    coordinator.async_request_refresh = AsyncMock(side_effect=refresh)

    with patch("custom_components.chery_europe.coordinator.asyncio.sleep", sleep):
        await coordinator._refresh_after_command_safe()

    assert events[0] == ("sleep", 5)
    assert events == [
        item
        for delay in POST_COMMAND_REFRESH_DELAYS
        for item in (("sleep", delay), ("refresh", None))
    ]


@pytest.mark.asyncio
async def test_keepalive_refreshes_near_expiry_token():
    api = SimpleNamespace(ensure_fresh_token=AsyncMock(return_value=True))
    coordinator = _coordinator(api)

    await coordinator._async_keepalive(None)

    api.ensure_fresh_token.assert_awaited_once()


@pytest.mark.asyncio
async def test_keepalive_auth_error_does_not_raise():
    api = SimpleNamespace(
        ensure_fresh_token=AsyncMock(side_effect=CheryEuropeAuthError("revoked"))
    )
    coordinator = _coordinator(api)

    await coordinator._async_keepalive(None)


@pytest.mark.asyncio
async def test_start_and_stop_keepalive_registers_timer():
    api = SimpleNamespace()
    coordinator = _coordinator(api)
    unsub = Mock()

    with patch(
        "custom_components.chery_europe.coordinator.async_track_time_interval",
        return_value=unsub,
    ) as track:
        coordinator.async_start_keepalive()
        coordinator.async_start_keepalive()  # idempotent

    track.assert_called_once()
    assert coordinator._keepalive_unsub is unsub

    await coordinator.async_stop_live_updates()
    unsub.assert_called_once()
    assert coordinator._keepalive_unsub is None
