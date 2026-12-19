"""End-to-end tracker attributes using synthetic European positions."""

from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant")

from homeassistant.const import UnitOfLength, UnitOfSpeed
from homeassistant.util.unit_conversion import DistanceConverter, SpeedConverter

from custom_components.chery_europe.data import (
    CheryData,
    apply_location,
    extract_coordinates,
    merge_chery_data,
)
from custom_components.chery_europe.device_tracker import CheryEuropeDeviceTracker
from custom_components.chery_europe.sensor import SENSOR_DESCRIPTIONS


@pytest.mark.parametrize("frame, expected", [
    ({"latitude": "51.50", "longitude": "-0.125"}, (51.5, -0.125)),
    ({"lat": 51.48, "lng": 0}, (51.48, 0.0)),
    ({"lat": 52.2, "lon": 21.0}, (52.2, 21.0)),
    ({"lat": 52, "wgsLat": "51.25", "wgsLon": "-1.1"}, (51.25, -1.1)),
    ({"wgsLat": 50.1, "wgsLon": 17, "lat": 52, "lon": 20}, (50.1, 17)),
])
def test_map_pair_is_consistent_on_all_paths(frame, expected):
    status = CheryData.from_realtime(frame, vin="TEST")
    for data in (status, CheryData.from_api_response(frame), apply_location(CheryData(), frame)):
        tracker = CheryEuropeDeviceTracker(
            SimpleNamespace(data=data), SimpleNamespace(entry_id="demo")
        )
        attrs = tracker.state_attributes
        assert (attrs["latitude"], attrs["longitude"]) == expected


@pytest.mark.parametrize("frame", [
    {"wgsLat": 52, "gcjLon": 20},
    {"gcjLat": 52, "gcjLon": 20},
    {"lat": 52, "wgsLon": 20},
    {"latitude": True, "longitude": 21},
    {"lat": 51, "lon": "NaN"},
    {"lat": "inf", "lon": 20},
    {"lat": 91, "lon": 20},
    {"lat": 51, "lon": -181},
    {"lat": "51,215", "lon": "19,234"},
])
def test_unusable_map_fixes_do_not_move_pin(frame):
    saved = CheryData(latitude=50, longitude=-0.1)
    assert extract_coordinates(frame) == (None, None)
    assert apply_location(saved, frame) is saved
    assert CheryData.from_api_response(frame).latitude is None
    merged = merge_chery_data(saved, CheryData.from_realtime(frame))
    assert (merged.latitude, merged.longitude) == (50, -0.1)


def test_speed_and_distance_conversions_are_separate_from_the_map():
    status = CheryData.from_realtime({
        "vehicleSpeed": 80.4672, "odometer": 160.9344, "lat": 51.5, "lon": -0.1,
    })
    sensors = {d.key: d for d in SENSOR_DESCRIPTIONS}
    speed, distance = sensors["vehicle_speed"], sensors["odometer"]
    assert speed.native_unit_of_measurement == UnitOfSpeed.KILOMETERS_PER_HOUR
    assert distance.native_unit_of_measurement == UnitOfLength.KILOMETERS
    assert SpeedConverter.convert(
        speed.value_fn(status), speed.native_unit_of_measurement, UnitOfSpeed.MILES_PER_HOUR
    ) == pytest.approx(50)
    assert DistanceConverter.convert(
        distance.value_fn(status), distance.native_unit_of_measurement, UnitOfLength.MILES
    ) == pytest.approx(100)
    tracker = CheryEuropeDeviceTracker(SimpleNamespace(data=status), SimpleNamespace(entry_id="t"))
    assert tracker.extra_state_attributes["speed"] == 80.4672
    assert (tracker.latitude, tracker.longitude) == (51.5, -0.1)


def test_clock_reversal_at_european_dst_boundary():
    saved = CheryData(latitude=50, longitude=11, gps_time="2026-10-25T02:30:00+02:00")
    later = {"lat": 51, "lon": 12, "gpsTime": "2026-10-25T02:15:00+01:00"}
    result = apply_location(saved, later, ignore_older_than=saved.gps_time)
    assert result.latitude == 51
    older = {"lat": 50, "lon": 11, "gpsTime": "2026-10-25T00:30:00Z"}
    assert apply_location(result, older, ignore_older_than=result.gps_time) is result


def test_untimed_position_never_inherits_the_last_gps_time():
    saved = CheryData(latitude=51, longitude=11, gps_time="2026-10-25T00:30:00Z")
    assert merge_chery_data(saved, CheryData(latitude=52, longitude=12)).gps_time is None
    assert apply_location(saved, {"lat": 52, "lon": 12, "gpsTime": "NOT-A-TIME"}).gps_time is None


@pytest.mark.asyncio
async def test_top_level_wgs_fix_reaches_the_tracker_parser():
    from unittest.mock import AsyncMock

    from custom_components.chery_europe.api import CheryEuropeApi

    response = {"code": "000000", "wgsLat": 51.5, "wgsLon": -0.125}
    api = SimpleNamespace(
        _user_token="demo",
        _ensure_tsp_session=AsyncMock(),
        _tsp_signed_post=AsyncMock(return_value=response),
    )
    payload = await CheryEuropeApi._tsp_query_payload(api, "/test", "TEST")
    assert extract_coordinates(payload) == (51.5, -0.125)
