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


def _gps_coordinator(location):
    api = SimpleNamespace(
        get_vehicle_list=AsyncMock(return_value=[DEMO_VEHICLE]),
        get_vehicle_status=AsyncMock(return_value=DEMO_STATUS),
        get_vehicle_location=AsyncMock(return_value=location),
        get_vehicle_authority=AsyncMock(return_value={}),
        send_command=AsyncMock(),
    )
    coordinator = _coordinator(api)
    coordinator.data = CheryData(vin=DEMO_VEHICLE["vin"])
    coordinator._sync_vehicle_identity = Mock()
    coordinator.async_set_updated_data = Mock(
        side_effect=lambda data: setattr(coordinator, "data", data)
    )
    return coordinator


@pytest.mark.asyncio
@pytest.mark.parametrize("clock", [{}, {"gpsTime": 1700000000}, {"resultTime": 1700000000}])
async def test_gps_repeated_parked_query_does_not_mask_drive(clock):
    c = _gps_coordinator({"lat": 50, "lon": 10, **clock})
    for lat, speed in [(50, 0), (51, 45), (52, 70), (52, 0)]:
        c.api.get_vehicle_status.return_value = {
            "lat": lat, "lon": 10, "vehicleSpeed": speed, **clock,
        }
        c.data = await c._async_update_data()
        assert (c.data.latitude, c.data.longitude, c.data.gps_speed) == (lat, 10, speed)
    c.api.get_vehicle_status.return_value = {"vehicleSpeed": 0}
    c.data = await c._async_update_data()
    assert c.data.latitude == 52
    assert c.api.get_vehicle_location.await_count == 5
    c.api.send_command.assert_not_called()


@pytest.mark.asyncio
async def test_gps_newer_query_still_wins():
    c = _gps_coordinator({"lat": 50, "lon": 10, "gpsTime": 1700000000})
    c.data = await c._async_update_data()
    c.api.get_vehicle_status.return_value = {
        "lat": 51, "lon": 11, "vehicleSpeed": 25, "gpsTime": 1700000001,
    }
    c.api.get_vehicle_location.return_value = {"lat": 50, "lon": 10, "gpsTime": 1700000002}
    result = await c._async_update_data()
    assert (result.latitude, result.longitude) == (50, 10)


@pytest.mark.asyncio
@pytest.mark.parametrize("location", [None, {}, {"lat": 20}, {"lat": 95, "lon": 11}])
async def test_gps_keeps_last_pair_without_fabricating_manual_success(location):
    c = _gps_coordinator(location)
    c.data = CheryData(vin=DEMO_VEHICLE["vin"], latitude=50, longitude=10)
    c.api.get_vehicle_status.return_value = {"vehicleSpeed": 40, "lon": 9}
    c.data = await c._async_update_data()
    assert (c.data.latitude, c.data.longitude, c.data.gps_speed) == (50, 10, 40)
    await c.async_probe()
    assert "No new GPS fix" in c.data.probe_status
    c.api.send_command.assert_not_called()
    assert c._publish_data(CheryData(vin="OTHER")).latitude is None


@pytest.mark.asyncio
async def test_gps_same_position_new_timestamp_is_a_valid_parked_fix():
    c = _gps_coordinator({"lat": 50, "lon": 10, "gpsTime": 1700000001})
    c.data = CheryData(vin=DEMO_VEHICLE["vin"], latitude=50, longitude=10)
    await c.async_probe()
    assert "Position updated" in c.data.probe_status
    await c.async_probe()
    assert "No new GPS fix" in c.data.probe_status
    c.api.send_command.assert_not_called()


@pytest.mark.asyncio
async def test_gps_wait_ends_without_fix():
    c = _gps_coordinator(None)
    c._update_status(probe_status="Locate sent — waiting for GPS fix… ⏳")
    with patch("asyncio.sleep", new=AsyncMock()):
        await c._async_refresh_location()
    assert c.api.get_vehicle_location.await_count == 4
    assert "No GPS fix received" in c.data.probe_status
    assert c.data.latitude is None


@pytest.mark.asyncio
async def test_gps_push_during_query_beats_delayed_response():
    c = _gps_coordinator(None)
    c._update_status(probe_status="Locate sent — waiting for GPS fix… ⏳")

    async def delayed(_vin):
        c._apply_mqtt_payload("1301", {"lat": 51, "lon": 11}, routed=True)
        return {"lat": 50, "lon": 10}

    c.api.get_vehicle_location.side_effect = delayed
    with patch("asyncio.sleep", new=AsyncMock()):
        await c._async_refresh_location()
    assert (c.data.latitude, c.data.longitude) == (51, 11)
    assert "Position updated" in c.data.probe_status


@pytest.mark.asyncio
async def test_gps_old_location_cannot_rewind_last_known_fix_on_speed_only_poll():
    c = _gps_coordinator({"lat": 50, "lon": 10, "gpsTime": 1700000000})
    c.data = CheryData(vin=DEMO_VEHICLE["vin"], latitude=51, longitude=11,
                       gps_time="2023-11-14T22:13:21+00:00")
    c.api.get_vehicle_status.return_value = {"vehicleSpeed": 45}
    updated = await c._async_update_data()
    assert (updated.latitude, updated.longitude, updated.gps_speed) == (51, 11, 45)


@pytest.mark.asyncio
async def test_gps_unchanged_status_with_speed_cannot_displace_query():
    c = _gps_coordinator({"lat": 51, "lon": 11})
    for speed in [20, 30, 40]:
        c.api.get_vehicle_status.return_value = {"lat": 50, "lon": 10, "vehicleSpeed": speed}
        c.data = await c._async_update_data()
        assert (c.data.latitude, c.data.longitude) == (51, 11)


@pytest.mark.asyncio
async def test_gps_speed_alone_never_creates_a_position():
    c = _gps_coordinator(None)
    c.api.get_vehicle_status.return_value = {"vehicleSpeed": 55}
    c.data = await c._async_update_data()
    assert c.data.latitude is None and c.data.longitude is None
    assert c.data.gps_speed == 55


@pytest.mark.asyncio
async def test_gps_equivalent_offset_is_not_a_new_parked_fix():
    c = _gps_coordinator({"lat": 51, "lon": 0, "gpsTime": "2026-10-25T02:30:00+02:00"})
    c.data = CheryData(vin=DEMO_VEHICLE["vin"], latitude=51, longitude=0,
                       gps_time="2026-10-25T00:30:00Z")
    await c.async_probe()
    assert "No new GPS fix" in c.data.probe_status


@pytest.mark.asyncio
async def test_gps_speed_and_last_known_pin_survive_stale_sources():
    c = _gps_coordinator({"lat": 51, "lon": -1, "gpsSpeed": 0})
    c.api.get_vehicle_status.return_value = {"vehicleSpeed": 55}
    c.data = await c._async_update_data()
    assert c.data.gps_speed == 55
    c.api.get_vehicle_list.return_value = [{**DEMO_VEHICLE, "lat": 50, "lon": 20}]
    c.api.get_vehicle_status.return_value = None
    c.api.get_vehicle_location.return_value = None
    c.data = await c._async_update_data()
    assert (c.data.latitude, c.data.longitude) == (51, -1)


@pytest.mark.asyncio
async def test_gps_push_beats_in_flight_poll_and_untimed_replay():
    c = _gps_coordinator(None)

    async def response(_vin):
        c._apply_mqtt_payload("1301", {"lat": 52, "lon": 21})
        return {"lat": 50, "lon": 20}

    c.api.get_vehicle_location.side_effect = response
    c.data = await c._async_update_data()
    c._apply_mqtt_payload("1301", {"lat": 50, "lon": 20})
    assert (c.data.latitude, c.data.longitude) == (52, 21)


@pytest.mark.asyncio
async def test_gps_debug_selection_does_not_print_telemetry(caplog):
    c = _gps_coordinator({"lat": 51.23456, "lon": -1.23456, "gpsTime": 1700000000})
    c.api.get_vehicle_status.return_value = {
        "wgsLat": 52.34567, "wgsLon": 20.34567, "gpsTime": 1700000001,
    }
    with caplog.at_level("DEBUG", logger="custom_components.chery_europe"):
        c.data = await c._async_update_data()
    messages = " ".join(r.message for r in caplog.records if r.message.startswith("GPS "))
    assert "status pair=True" in messages and "incoming=older" in messages
    assert "selected=frame" in messages
    for sensitive in ("51.23456", "-1.23456", "52.34567", "20.34567", "170000000", DEMO_VEHICLE["vin"]):
        assert sensitive not in messages


@pytest.mark.asyncio
async def test_gps_1301_ack_and_ten_identical_reads_never_claim_a_fresh_fix():
    c = _gps_coordinator({"lat": 52, "lon": 21})
    c.data = CheryData(vin=DEMO_VEHICLE["vin"], latitude=52, longitude=21)
    c.schedule_location_refresh = Mock()
    c._update_status(probe_status="Locate sent — waiting for GPS fix… ⏳")
    c._apply_mqtt_payload("1301", {
        "hasAsy": "0", "result": "2", "resultTime": 1700000000, "seq": "1",
    })
    c.schedule_location_refresh.assert_called_once()
    with patch("asyncio.sleep", new=AsyncMock()):
        await c._async_refresh_location()
    assert "No GPS fix received" in c.data.probe_status
    for _ in range(6):
        await c.async_probe()
        assert "No new GPS fix" in c.data.probe_status
    assert c.api.get_vehicle_location.await_count == 10
    assert (c.data.latitude, c.data.longitude, c.data.gps_time) == (52, 21, None)
    c.api.send_command.assert_not_called()


def test_gps_late_telemetry_cannot_rewind_a_newer_push():
    c = _gps_coordinator(None)
    c._apply_mqtt_payload("1301", {"lat": 52, "lon": 21, "gpsTime": 1700000001})
    c._apply_mqtt_payload("1001", {
        "lat": 50, "lon": 17, "gpsTime": 1700000000, "vehicleSpeed": 30,
    })
    assert (c.data.latitude, c.data.longitude, c.data.gps_speed) == (52, 21, 30)
