# pyright: reportArgumentType=false, reportOptionalMemberAccess=false
"""Issue #59: the cloud answers HTTP 200 but sends no coordinates.

Speed and odometer come from the status frame, which has no lat/lon on these
cars, while queryVehicleLocation answers A07900. The replies are replayed below
the API client, so its own parsing is covered too.
"""

import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

pytest.importorskip("homeassistant")

from custom_components.chery_europe.api import CheryEuropeApi
from custom_components.chery_europe.coordinator import (
    CheryEuropeDataUpdateCoordinator,
    CheryEuropeRuntime,
)
from custom_components.chery_europe.data import CheryData, reply_field_names
from custom_components.chery_europe.device_tracker import CheryEuropeDeviceTracker
from custom_components.chery_europe.diagnostics import async_get_config_entry_diagnostics

VIN = "TESTVIN0000000001"
BEFORE_RESTART = (50.0, 19.0)
FIX = {"code": "000000", "data": {"lat": "51.25", "lon": "20.75"}}
NO_FIX = {"code": "A07900"}


@pytest.fixture
def car():
    """Coordinator and tracker on a real API client with canned replies."""
    api = CheryEuropeApi(Mock(), Mock())
    api._t_user_id = "user"
    api._user_token = "token"
    api.get_vehicle_list = AsyncMock(return_value=[{"vin": VIN}])
    api.get_vehicle_authority = AsyncMock(return_value={})
    api.fetch_messages = AsyncMock(return_value=None)
    api.fetch_messages_unread = AsyncMock(return_value=None)
    api.send_command = AsyncMock(return_value={"ok": True})
    replies = {"location": NO_FIX, "speed": 46}

    async def _post(path, _params):
        if path.endswith("/realtime"):
            return {"code": "000000", "body": {"vehicleSpeed": str(replies["speed"])}}
        if path.endswith("/queryVehicleLocation"):
            return replies["location"]
        return NO_FIX

    api._tsp_signed_post = _post
    entry = SimpleNamespace(options={"pin": "1234"}, title="Car", entry_id="e1", data={})
    with patch(
        "custom_components.chery_europe.coordinator.DataUpdateCoordinator.__init__",
        return_value=None,
    ):
        coordinator = CheryEuropeDataUpdateCoordinator(
            Mock(), api, entry, timedelta(minutes=15)
        )
    coordinator.hass = Mock()
    coordinator.data = None
    coordinator.async_set_updated_data = lambda data: setattr(coordinator, "data", data)
    coordinator._sync_vehicle_identity = Mock()
    coordinator._merge_messages = AsyncMock(side_effect=lambda data: data)
    coordinator.schedule_location_refresh = Mock()
    tracker = CheryEuropeDeviceTracker(coordinator, entry)
    tracker._restored_lat, tracker._restored_lon = BEFORE_RESTART

    async def poll(**changes):
        replies.update(changes)
        coordinator.data = await coordinator._async_update_data()

    return SimpleNamespace(
        api=api, coordinator=coordinator, entry=entry, poll=poll, tracker=tracker
    )


def _pin(car):
    return (car.tracker.latitude, car.tracker.longitude)


async def test_restored_pin_is_marked_while_the_car_drives(car):
    await car.poll(speed=113)

    assert _pin(car) == BEFORE_RESTART
    assert car.tracker.extra_state_attributes == {
        "position_source": "restored",
        "speed": 113.0,
    }


async def test_poll_without_a_fix_does_not_rewind_to_the_restored_pin(car):
    await car.poll(location=FIX)
    assert car.tracker.extra_state_attributes["position_source"] == "live"

    await car.poll(location=NO_FIX, speed=70)
    assert _pin(car) == (51.25, 20.75)
    assert car.tracker.extra_state_attributes["position_source"] == "last_known"

    # An unrelated status update must not turn an old fix into a live one.
    car.coordinator._apply_mqtt_payload("5A02", {"vehicleSpeed": "80"})
    assert car.tracker.extra_state_attributes["position_source"] == "last_known"

    await car.poll(location={"code": "000000", "data": {"lat": "52", "lon": "21"}})
    assert _pin(car) == (52.0, 21.0)
    assert car.tracker.extra_state_attributes["position_source"] == "live"


async def test_last_fix_is_never_carried_to_another_vehicle(car):
    await car.poll(location=FIX)
    published = car.coordinator._publish_data(CheryData(vin="OTHERVIN000000001"))
    assert published.latitude is None
    assert published.position_source is None


async def test_refresh_position_does_not_report_success_without_a_fix(car):
    await car.poll(location=FIX)
    await car.poll(location=NO_FIX)

    await car.coordinator.async_probe()

    car.api.send_command.assert_awaited_once_with(VIN, "ve_1209", "1234")
    assert "waiting for GPS fix" in car.coordinator.data.probe_status


async def test_locate_retries_end_with_the_cloud_code(car):
    await car.poll()
    with patch("custom_components.chery_europe.coordinator.asyncio.sleep", new=AsyncMock()):
        await car.coordinator._async_refresh_location()
    assert "A07900" in car.coordinator.data.probe_status
    assert "✅" not in car.coordinator.data.probe_status


async def test_push_during_the_retries_counts_as_a_fix(car):
    await car.poll()

    async def _push(_delay):
        car.coordinator._apply_mqtt_payload("1301", {"lat": "51.5", "lon": "20.5"})

    with patch("custom_components.chery_europe.coordinator.asyncio.sleep", new=_push):
        await car.coordinator._async_refresh_location()
    assert _pin(car) == (51.5, 20.5)
    assert car.coordinator.data.probe_status == "Position updated ✅"


async def test_diagnostics_show_the_shape_of_the_reply_without_the_position(car):
    unexpected = {
        "code": "000000",
        "data": {"position": {"wgs84": {"x": "20.98765", "y": "51.12345"}}, VIN: "1"},
    }
    await car.poll(location=unexpected)
    car.coordinator._apply_mqtt_payload(
        "1301", {"result": "2", "seq": f"{VIN}-1", "lat": "51.12345", "lon": "20.98765"}
    )
    car.entry.runtime_data = CheryEuropeRuntime([car.coordinator])

    with patch("custom_components.chery_europe.diagnostics.er"):
        result = await async_get_config_entry_diagnostics(Mock(), car.entry)

    (report,) = result["position"]
    assert report["location_reply"] == {
        "result_code": "000000",
        "fields": ["code", "data.<vin>", "data.position.wgs84.x", "data.position.wgs84.y"],
    }
    assert report["status_reply"]["fields"] == ["body.vehicleSpeed", "code"]
    assert report["locate_push"] == {"result": "2", "fields": ["lat", "lon", "result", "seq"]}
    text = json.dumps(result, default=str)
    for private in (VIN, "51.12345", "20.98765"):
        assert private not in text


def test_reply_field_names_handles_lists_and_empty_replies():
    assert reply_field_names({"data": [{"lat": 1}, {"lat": 2}]}) == ["data[].lat"]
    assert reply_field_names({"data": {}}) == ["data"]
    assert reply_field_names(None) == []
