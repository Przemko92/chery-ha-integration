from __future__ import annotations

import ast
import json
import logging
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any

from homeassistant.util import dt as dt_util

from .types.vehicle_models import VehicleStatus
from .charge_schedule import format_minutes_as_hhmm, utc_minutes_to_local
from .prepare_plan import ALL_DAYS, DEPARTURE_PLAN_NAME, FEATURE_KEYS, normalize_travel_time
from .prepare_plan import next_departure as next_prepare_departure
from .prepare_plan import parse_plans as parse_prepare_plans
from .vehicle_commands import build_charge_plan

CHARGE_STATUS_MAP = {
    "0": "not_charging",
    "1": "charging",
    "2": "charge_complete",
}
APPOINTMENT_CHARGE_STATUS_MAP = {
    "0": "off",
    "1": "enabled",
    "2": "running",
}
ACTION_TO_POSITION = {"close": 0, "open": 100, "tilt": 50, "vent": 50}
SEAT_FIELD_TO_ATTR = {
    "mSeatHeating": "driver_seat_heating",
    "pSeatHeating": "passenger_seat_heating",
    "mSeatAiry": "driver_seat_ventilation",
    "pSeatAiry": "passenger_seat_ventilation",
    "blSeatHeating": "rear_left_seat_heating",
    "brSeatHeating": "rear_right_seat_heating",
    "blSeatAiry": "rear_left_seat_ventilation",
    "brSeatAiry": "rear_right_seat_ventilation",
}
# realtime seat level fields (0 = off, 1-3) per seat attribute
SEAT_LEVEL_FIELDS = {
    "driver_seat_heating": "dSeatHeatingState",
    "passenger_seat_heating": "pSeatHeatingState",
    "driver_seat_ventilation": "dSeatVentilateState",
    "passenger_seat_ventilation": "pSeatVentilateState",
    "rear_left_seat_heating": "lSeatHeatingState2",
    "rear_right_seat_heating": "rSeatHeatingState2",
    "rear_left_seat_ventilation": "lSeatVentilateState2",
    "rear_right_seat_ventilation": "rSeatVentilateState2",
}
SEAT_EXCLUSIVE_ATTR = {
    "driver_seat_heating": "driver_seat_ventilation",
    "driver_seat_ventilation": "driver_seat_heating",
    "passenger_seat_heating": "passenger_seat_ventilation",
    "passenger_seat_ventilation": "passenger_seat_heating",
    "rear_left_seat_heating": "rear_left_seat_ventilation",
    "rear_left_seat_ventilation": "rear_left_seat_heating",
    "rear_right_seat_heating": "rear_right_seat_ventilation",
    "rear_right_seat_ventilation": "rear_right_seat_heating",
}


_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class CheryData:
    """Normalized vehicle data from Chery Europe."""

    vin: str | None = None
    battery_level: float | None = None
    charging_power_kw: float | None = None
    battery_voltage_v: float | None = None
    battery_current_a: float | None = None
    fuel_level: float | None = None
    range_km: float | None = None
    electric_range_km: float | None = None
    electric_odometer_km: float | None = None
    fuel_range_km: float | None = None
    odometer_km: float | None = None
    power_consumption_kwh_100km: float | None = None
    average_fuel_consumption: float | None = None
    vehicle_full_name: str | None = None
    vehicle_color_name_en: str | None = None
    vehicle_picture_url: str | None = None
    vehicle_nickname: str | None = None
    min_temperature: float | None = None
    max_temperature: float | None = None
    tire_pressures: dict[str, float | None] | None = None
    tire_temperatures: dict[str, float | None] | None = None
    interior_temperature: float | None = None
    exterior_temperature: float | None = None
    is_locked: bool | None = None
    is_charging: bool | None = None
    appointment_charge: bool | None = None
    scheduled_charge_enabled: bool | None = None
    charge_appoint_plan: dict[str, Any] | None = None
    charge_gun_connected: bool | None = None
    fast_charge_gun_connected: bool | None = None
    engine_on: bool | None = None
    online: bool | None = None
    hv_high_voltage_on: bool | None = None
    latitude: float | None = None
    longitude: float | None = None
    gps_time: str | None = None
    gps_direction: float | None = None
    gps_speed: float | None = None
    last_updated: str | None = None
    front_windshield_heating: bool | None = None
    front_windshield_defrost: bool | None = None
    rear_window_defrost: bool | None = None
    steering_wheel_heating: bool | None = None
    air_purification: bool | None = None
    sunroof_open: bool | None = None
    sunroof_position: int | None = None
    hvac_enabled: bool | None = None
    hvac_mode: str | None = None
    target_temperature: float | None = None
    door_front_left_open: bool | None = None
    door_front_right_open: bool | None = None
    door_rear_left_open: bool | None = None
    door_rear_right_open: bool | None = None
    trunk_open: bool | None = None
    hood_open: bool | None = None
    window_front_left_open: bool | None = None
    window_front_right_open: bool | None = None
    window_rear_left_open: bool | None = None
    window_rear_right_open: bool | None = None
    window_front_left_position: int | None = None
    window_front_right_position: int | None = None
    window_rear_left_position: int | None = None
    window_rear_right_position: int | None = None
    # the car's own warning flags (``*Call`` fields of the status payload)
    alert_tire_front_left: bool | None = None
    alert_tire_front_right: bool | None = None
    alert_tire_rear_left: bool | None = None
    alert_tire_rear_right: bool | None = None
    alert_soc_low: bool | None = None
    alert_oil_service: bool | None = None
    alert_electricity: bool | None = None
    driver_seat_heating: bool | None = None
    passenger_seat_heating: bool | None = None
    driver_seat_ventilation: bool | None = None
    passenger_seat_ventilation: bool | None = None
    rear_left_seat_heating: bool | None = None
    rear_right_seat_heating: bool | None = None
    rear_left_seat_ventilation: bool | None = None
    rear_right_seat_ventilation: bool | None = None
    seat_levels: dict[str, int] | None = None
    remain_charge_time_min: float | None = None
    charge_status: str | None = None
    appointment_charge_status: str | None = None
    command_status: str | None = None
    # Last refused vehicle command: the tspconsole code and its readable text,
    # so a failure can be read from the diagnostics entities without the log.
    command_error_code: str | None = None
    command_error_text: str | None = None
    wake_status: str | None = None
    probe_status: str | None = None
    heat_everything: bool | None = None
    cool_everything: bool | None = None
    theft_alarm: bool | None = None
    # Scheduled cabin/battery preparation (travelAppointQuery). ``None`` means
    # "not read yet"; an empty list means the car really has no plans.
    prepare_plans: list[dict[str, Any]] | None = None
    prepare_next_departure: str | None = None
    prepare_polled_at: str | None = None
    # Vehicle message inbox (message centre). ``None`` means "not read yet".
    messages: list[dict[str, Any]] | None = None
    messages_total: int | None = None
    messages_unread: bool | None = None
    messages_unread_count: int | None = None
    messages_polled_at: str | None = None
    # When the complete inbox was imported for the first time.
    messages_backfilled_at: str | None = None
    # Diagnostics: the last frame seen on the MQTT message-centre topic. Frames
    # the integration does not act on still leave a trace here, so a reply the
    # car sends (e.g. service 301/1301) can be read without the debug log.
    mqtt_last_service: str | None = None
    mqtt_last_at: str | None = None
    mqtt_last_payload: str | None = None
    mqtt_frames_seen: int | None = None

    @classmethod
    def from_api_response(cls, response: dict[str, Any] | VehicleStatus | None) -> CheryData:
        """Build normalized data from an API response without requiring all fields."""
        if response is None:
            return cls()

        try:
            if isinstance(response, VehicleStatus):
                lat, lon = extract_coordinates(
                    {"lat": response.latitude, "lon": response.longitude}
                )
                return cls(
                    vin=response.vin,
                    battery_level=_as_float(response.battery_level),
                    fuel_level=_as_float(response.fuel_level),
                    range_km=_as_float(response.range_km),
                    tire_pressures=_normalize_tire_pressures(response.tire_pressures),
                    interior_temperature=_as_float(response.interior_temperature),
                    exterior_temperature=_as_float(response.exterior_temperature),
                    is_locked=_as_bool(response.is_locked),
                    is_charging=_as_bool(response.is_charging),
                    latitude=lat,
                    longitude=lon,
                    last_updated=response.last_updated,
                    front_windshield_heating=_as_bool(response.front_windshield_heating),
                    rear_window_defrost=_as_bool(response.rear_window_defrost),
                    hvac_enabled=_as_bool(response.hvac_enabled),
                    hvac_mode=response.hvac_mode,
                    target_temperature=_as_float(response.target_temperature),
                    vehicle_full_name=response.vehicle_full_name,
                    vehicle_color_name_en=response.vehicle_color_name_en,
                    vehicle_picture_url=response.vehicle_picture_url,
                    vehicle_nickname=response.vehicle_nickname,
                    min_temperature=_as_float(response.min_temperature),
                    max_temperature=_as_float(response.max_temperature),
                )

            if not isinstance(response, dict):
                return cls()

            lat, lon = extract_coordinates(response)
            return cls(
                vin=_first(response, "vin", "VIN", "vehicleVin"),
                battery_level=_as_float(_first(response, "battery_level", "batteryLevel", "soc")),
                fuel_level=_as_float(_first(response, "fuel_level", "fuelLevel")),
                range_km=_as_float(_first(response, "range_km", "rangeKm", "range", "drivingRange")),
                tire_pressures=_normalize_tire_pressures(
                    _first(response, "tire_pressures", "tirePressures", "tpms")
                ),
                interior_temperature=_as_float(
                    _first(response, "interior_temperature", "interiorTemperature", "insideTemperature")
                ),
                exterior_temperature=_as_float(
                    _first(response, "exterior_temperature", "exteriorTemperature", "outsideTemperature")
                ),
                is_locked=_as_bool(_first(response, "is_locked", "isLocked", "locked")),
                is_charging=_as_bool(_first(response, "is_charging", "isCharging", "charging")),
                latitude=lat,
                longitude=lon,
                last_updated=_format_timestamp(
                    _first(response, "resultTime", "last_updated", "lastUpdated", "timestamp", "updateTime")
                ),
                front_windshield_heating=_as_bool(
                    _first(
                        response,
                        "front_windshield_heating",
                        "frontWindshieldHeating",
                        "front_windshield_defrost",
                    )
                ),
                rear_window_defrost=_as_bool(
                    _first(
                        response,
                        "rear_window_defrost",
                        "rearWindowDefrost",
                        "rear_window_heating",
                        "rWinHeatingState",
                    )
                ),
                hvac_enabled=_as_bool(
                    _first(response, "hvac_enabled", "hvacEnabled", "climateEnabled")
                ),
                hvac_mode=_first(response, "hvac_mode", "hvacMode", "climateMode"),
                target_temperature=_as_float(
                    _first(response, "target_temperature", "targetTemperature", "targetTemp")
                ),
                vehicle_full_name=_first(response, "vehicle_full_name", "fullName"),
                vehicle_color_name_en=_first(
                    response, "vehicle_color_name_en", "colorNameEn", "colorName"
                ),
                vehicle_picture_url=_first(response, "vehicle_picture_url", "carPicture"),
                vehicle_nickname=_first(response, "vehicle_nickname", "nickname"),
                min_temperature=_as_float(_first(response, "min_temperature", "minTemperature")),
                max_temperature=_as_float(_first(response, "max_temperature", "maxTemperature")),
            )
        except (KeyError, TypeError, ValueError, AttributeError):
            return cls()

    @classmethod
    def from_realtime(
        cls,
        payload: dict[str, Any],
        vin: str | None = None,
    ) -> CheryData:
        """Build normalized data from a tspconsole realtime payload."""
        lat, lon = extract_coordinates(payload)
        battery_level = _as_float(payload.get("dumpEnergy"))
        electric_range = _as_float(
            _first(payload, "pureElectricRange", "dynamicPureElectricRange")
        )
        fuel_range = _as_float(payload.get("mileageSurplus"))
        range_km = None
        if electric_range is not None or fuel_range is not None:
            range_km = (electric_range or 0.0) + (fuel_range or 0.0)

        tire_pressures = {
            "front_left": _tire_pressure_bar(payload, "lFrontTyreKpa", "lFrontTyre"),
            "front_right": _tire_pressure_bar(payload, "rFrontTyreKpa", "rFrontTyre"),
            "rear_left": _tire_pressure_bar(payload, "lRearTyreKpa", "lRearTyre"),
            "rear_right": _tire_pressure_bar(payload, "rRearTyreKpa", "rRearTyre"),
        }
        if not any(value is not None for value in tire_pressures.values()):
            tire_pressures = None

        door_lock = payload.get("doorLock")
        is_locked = None
        if door_lock is not None:
            is_locked = str(door_lock) == "0"

        charge_state = payload.get("chargeState")
        is_charging = None
        charge_status = _map_code(charge_state, CHARGE_STATUS_MAP)
        if charge_state is not None:
            is_charging = str(charge_state) == "1"

        charge_plan = _parse_charge_appoint_plan(payload.get("chargeAppointPlans"))
        scheduled_charge_enabled = _plan_switch_on(charge_plan)

        hvac_enabled = None
        front_hvac = payload.get("frontHVACState")
        if front_hvac is not None:
            hvac_enabled = str(front_hvac) not in {"0", ""}

        tire_temperatures = {
            "front_left": _as_float(payload.get("lFrontTyreTemp")),
            "front_right": _as_float(payload.get("rFrontTyreTemp")),
            "rear_left": _as_float(payload.get("lRearTyreTemp")),
            "rear_right": _as_float(payload.get("rRearTyreTemp")),
        }
        if not any(value is not None for value in tire_temperatures.values()):
            tire_temperatures = None

        electric_range_km = _as_float(
            _first(payload, "pureElectricRange", "dynamicPureElectricRange")
        )
        fuel_range_km = _as_float(payload.get("mileageSurplus"))

        return cls(
            vin=vin,
            battery_level=battery_level,
            charging_power_kw=_charging_power_kw(payload),
            battery_voltage_v=_traction_voltage(payload.get("totalVoltage")),
            battery_current_a=_traction_current(payload.get("totalCurrent")),
            fuel_level=_as_float(payload.get("oilSurplus")),
            range_km=range_km,
            electric_range_km=electric_range_km,
            electric_odometer_km=_as_float(payload.get("electricRange")),
            fuel_range_km=fuel_range_km,
            odometer_km=_as_float(_first(payload, "odometer", "odometerMile")),
            power_consumption_kwh_100km=_as_float(
                _first(payload, "avgHkPowerKwh50km", "avgHkPowerWhkm")
            ),
            average_fuel_consumption=_as_float(payload.get("averageFuel")),
            tire_pressures=tire_pressures,
            tire_temperatures=tire_temperatures,
            interior_temperature=_as_float(
                _first(payload, "inCarTemperature", "insideTemperature")
            ),
            exterior_temperature=_as_float(
                _first(payload, "outsideTemperature", "outCarTemperature")
            ),
            is_locked=is_locked,
            is_charging=is_charging,
            appointment_charge=_state_on(payload.get("appointmentChargeState")),
            scheduled_charge_enabled=scheduled_charge_enabled,
            charge_appoint_plan=charge_plan,
            charge_gun_connected=_state_on(payload.get("chargeGunState")),
            fast_charge_gun_connected=_state_on(payload.get("fastChargingGunStatus")),
            remain_charge_time_min=_remain_charge_time(payload),
            charge_status=charge_status,
            appointment_charge_status=_map_code(
                payload.get("appointmentChargeState"), APPOINTMENT_CHARGE_STATUS_MAP
            ),
            engine_on=_state_on(payload.get("engineState")),
            online=_state_on(payload.get("onlineStatus")),
            hv_high_voltage_on=_state_on(payload.get("hVoltageState")),
            latitude=lat,
            longitude=lon,
            gps_time=_format_timestamp(_first(payload, "gpsTime", "positionTime")) if lat is not None else None,
            gps_direction=_as_float(_first(payload, "direction", "heading")),
            gps_speed=_as_float(_first(payload, "vehicleSpeed", "gpsSpeed", "speed")),
            last_updated=_format_timestamp(
                _first(payload, "resultTime", "lastUpdated", "timestamp")
            ),
            front_windshield_heating=_state_on(
                _first(payload, "frontWindshieldHeat", "fWinHeatingState", "frontWindHeatState")
            ),
            front_windshield_defrost=_state_on(payload.get("fWinHeatingState")),
            rear_window_defrost=_state_on(
                _first(
                    payload,
                    "rWinHeatingState",
                    "backDefrostingState",
                    "backDefrosting",
                )
            ),
            steering_wheel_heating=_state_on(payload.get("steerWheelHeating")),
            air_purification=_state_on(payload.get("airPurification")),
            sunroof_open=_is_open(payload.get("sunroofState")),
            sunroof_position=_sunroof_position(payload.get("sunroofState")),
            hvac_enabled=hvac_enabled,
            target_temperature=_as_float(
                _first(payload, "frontSetTempLeft", "frontSetTempRight", "targetTemp")
            ),
            door_front_left_open=_is_open(payload.get("frontLeftDoor")),
            door_front_right_open=_is_open(payload.get("frontRightDoor")),
            door_rear_left_open=_is_open(payload.get("backLeftDoor")),
            door_rear_right_open=_is_open(payload.get("backRightDoor")),
            trunk_open=_is_open(payload.get("trunkDoor")),
            hood_open=_is_open(payload.get("hood")),
            window_front_left_open=_is_open(payload.get("frontLeftWindowState")),
            window_front_right_open=_is_open(payload.get("frontRightWindowState")),
            window_rear_left_open=_is_open(payload.get("backLeftWindowState")),
            window_rear_right_open=_is_open(payload.get("backRightWindowState")),
            window_front_left_position=_window_position(payload.get("frontLeftWindowState")),
            window_front_right_position=_window_position(payload.get("frontRightWindowState")),
            window_rear_left_position=_window_position(payload.get("backLeftWindowState")),
            window_rear_right_position=_window_position(payload.get("backRightWindowState")),
            alert_tire_front_left=_alert_active(payload.get("lFrontTyreCall")),
            alert_tire_front_right=_alert_active(payload.get("rFrontTyreCall")),
            alert_tire_rear_left=_alert_active(payload.get("lRearTyreCall")),
            alert_tire_rear_right=_alert_active(payload.get("rRearTyreCall")),
            alert_soc_low=_alert_active(payload.get("socLowCall")),
            alert_oil_service=_alert_active(payload.get("oilCall")),
            alert_electricity=_alert_active(payload.get("electricityCall")),
            # seat states are levels (0 = off, 1-3); the remote seat command
            # switches them on at level 3
            driver_seat_heating=_level_on(payload.get("dSeatHeatingState")),
            passenger_seat_heating=_level_on(payload.get("pSeatHeatingState")),
            driver_seat_ventilation=_level_on(payload.get("dSeatVentilateState")),
            passenger_seat_ventilation=_level_on(payload.get("pSeatVentilateState")),
            rear_left_seat_heating=_level_on(payload.get("lSeatHeatingState2")),
            rear_right_seat_heating=_level_on(payload.get("rSeatHeatingState2")),
            rear_left_seat_ventilation=_level_on(payload.get("lSeatVentilateState2")),
            rear_right_seat_ventilation=_level_on(payload.get("rSeatVentilateState2")),
            seat_levels=_seat_levels(payload),
        )


def vehicle_display_name(data: CheryData) -> str:
    """Return the user-facing vehicle label, never the VIN."""
    for candidate in (data.vehicle_nickname, data.vehicle_full_name):
        if candidate and not (
            data.vin and candidate.strip().upper() == data.vin.strip().upper()
        ):
            return candidate
    return "Chery Vehicle"


def extract_coordinates(payload: dict[str, Any] | None) -> tuple[float | None, float | None]:
    """Read a whole map fix. Never mix datums or assume GCJ is WGS-84."""
    if not isinstance(payload, dict):
        return None, None
    for lat_key, lon_key in (
        ("wgsLat", "wgsLon"), ("lat", "lon"), ("lat", "lng"),
        ("latitude", "longitude"), ("latitude", "lon"), ("latitude", "lng"),
        ("lat", "longitude"),
    ):
        raw_lat, raw_lon = payload.get(lat_key), payload.get(lon_key)
        if raw_lat is None or raw_lon is None:
            continue
        if isinstance(raw_lat, bool) or isinstance(raw_lon, bool):
            continue
        try:
            lat, lon = float(raw_lat), float(raw_lon)
        except (TypeError, ValueError, OverflowError):
            continue
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return lat, lon
    return None, None


def is_command_ack(payload: dict[str, Any] | None) -> bool:
    """True when MQTT data is a command confirmation without telemetry or GPS."""
    if not isinstance(payload, dict):
        return False
    if payload.get("result") is None and payload.get("seq") is None:
        return False
    lat, lon = extract_coordinates(payload)
    if lat is not None and lon is not None:
        return False
    for key in ("dumpEnergy", "odometer", "doorLock", "chargeState", "hVoltageState"):
        if payload.get(key) not in (None, ""):
            return False
    return True


def apply_location(
    data: CheryData,
    payload: dict[str, Any] | None,
    *,
    ignore_older_than: str | None = None,
    prefer_status: bool = False,
) -> CheryData:
    """Merge GPS fields from a 1301 push or queryVehicleLocation payload.

    ``ignore_older_than`` is the clock of a fix already on ``data`` (the status
    frame's ``resultTime``, or ``gps_time``). queryVehicleLocation often repeats
    the last parked position with an older ``gpsTime``/``resultTime``. Applying
    that fix replaces live status coordinates while leaving ``vehicleSpeed``
    untouched, so the tracker keeps moving its speed and freezes the pin.
    """
    lat, lon = extract_coordinates(payload)
    if lat is None or lon is None or not isinstance(payload, dict):
        return data
    fix_time = _format_timestamp(_first(payload, "gpsTime", "positionTime", "resultTime"))
    # An untimed or tied repeat cannot displace a changing status fix.
    ref = _parse_timestamp(ignore_older_than)
    candidate = _parse_timestamp(fix_time)
    order = "unknown"
    if ref is not None and candidate is not None:
        order = "older" if candidate < ref else "newer" if candidate > ref else "equal"
    keep = (prefer_status and order != "newer") or (
        order == "older" and data.latitude is not None and data.longitude is not None
    )
    _LOGGER.debug(
        "GPS comparison: incoming=%s selected=%s",
        order, "existing" if keep else "incoming",
    )
    if keep:
        return data
    updates: dict[str, Any] = {"latitude": lat, "longitude": lon}
    gps_time = _format_timestamp(_first(payload, "gpsTime", "positionTime"))
    if (lat, lon) != (data.latitude, data.longitude):
        updates["gps_time"] = gps_time
    elif gps_time:
        # Equivalent UTC and local offsets are the same fix.
        updates["gps_time"] = _newer_timestamp(data.gps_time, gps_time)
    # Location resultTime is the age of the GPS fix. It is often hours older
    # than the vehicle-status frame and must not drive "last data update".
    direction = _as_float(_first(payload, "direction", "heading"))
    if direction is not None:
        updates["gps_direction"] = direction
    speed = _as_float(_first(payload, "vehicleSpeed", "gpsSpeed", "speed"))
    if speed is not None:
        updates["gps_speed"] = speed
    return replace(data, **updates)


def _format_timestamp(value: Any) -> str | None:
    """Convert epoch millis/seconds or ISO strings to an ISO-8601 UTC timestamp."""
    if value in (None, ""):
        return None
    if isinstance(value, str) and "T" in value:
        return value if _parse_timestamp(value) is not None else None
    try:
        stamp = float(value)
    except (TypeError, ValueError):
        return None
    if stamp > 10_000_000_000:
        stamp /= 1000
    try:
        return datetime.fromtimestamp(stamp, tz=timezone.utc).isoformat()
    except (OSError, OverflowError, ValueError):
        return None


# Clocks and GPS are not vehicle telemetry. A location poll and a status poll
# carry different resultTime values; comparing them would look like new data.
_FRESHNESS_IGNORE = frozenset(
    {
        "last_updated",
        "latitude",
        "longitude",
        "gps_time",
        "gps_direction",
        "gps_speed",
        "command_status",
        "command_error_code",
        "command_error_text",
        "wake_status",
        "probe_status",
        "vin",
        "vehicle_full_name",
        "vehicle_color_name_en",
        "vehicle_picture_url",
        "vehicle_nickname",
        "min_temperature",
        "max_temperature",
        "charge_appoint_plan",
        "prepare_plans",
        "prepare_next_departure",
        "prepare_polled_at",
        "messages",
        "messages_total",
        "messages_unread",
        "messages_unread_count",
        "messages_polled_at",
        "messages_backfilled_at",
        "mqtt_last_service",
        "mqtt_last_at",
        "mqtt_last_payload",
        "mqtt_frames_seen",
    }
)


def telemetry_fingerprint(data: CheryData) -> str:
    """Canonical telemetry content, without clocks and without the GPS fix."""
    payload = {
        name: getattr(data, name)
        for name in CheryData.__dataclass_fields__
        if name not in _FRESHNESS_IGNORE and getattr(data, name) is not None
    }
    if not payload:
        return ""
    return json.dumps(payload, sort_keys=True, default=str)


def apply_data_freshness(previous: CheryData | None, updated: CheryData) -> CheryData:
    """Move last_updated only when vehicle telemetry actually changes.

    Omoda/Jaecoo keep this clock separate from the GPS fix. ``resultTime`` on
    the status frame can lag behind a real change, and the location frame's
    ``resultTime`` is often much older, so the two must not be written into the
    same sensor. The first frame keeps the car's own timestamp. Later frames
    stay put while the content is unchanged, and jump to now when it changes.
    The value never moves backwards.
    """
    if previous is None:
        return updated
    previous_fp = telemetry_fingerprint(previous)
    updated_fp = telemetry_fingerprint(updated)
    if not previous_fp or not updated_fp or previous_fp == updated_fp:
        chosen = _newer_timestamp(previous.last_updated, updated.last_updated)
    else:
        chosen = _newer_timestamp(
            previous.last_updated, datetime.now(timezone.utc).isoformat()
        )
    if chosen == updated.last_updated:
        return updated
    return replace(updated, last_updated=chosen)


def _parse_timestamp(value: str | None) -> datetime | None:
    """Parse an ISO-8601 timestamp produced by ``_format_timestamp``."""
    if not value or not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _newer_timestamp(current: str | None, candidate: str | None) -> str | None:
    """Return the later of two timestamps, keeping ``current`` when tied."""
    current_dt = _parse_timestamp(current)
    candidate_dt = _parse_timestamp(candidate)
    if candidate_dt is None:
        return current
    if current_dt is None or candidate_dt > current_dt:
        return candidate
    return current


def is_older_fix(candidate: str | None, reference: str | None) -> bool:
    """Return True when ``candidate`` is strictly earlier than ``reference``."""
    candidate_dt = _parse_timestamp(candidate)
    reference_dt = _parse_timestamp(reference)
    if candidate_dt is None or reference_dt is None:
        return False
    return candidate_dt < reference_dt


def merge_chery_data(base: CheryData, update: CheryData) -> CheryData:
    """Merge realtime values into a base vehicle record."""
    # Poll, drive-watch and MQTT updates must never blend two different fixes.
    if (
        is_older_fix(update.gps_time, base.gps_time)
        or update.latitude is None or not -90 <= update.latitude <= 90
        or update.longitude is None or not -180 <= update.longitude <= 180
    ):
        update = replace(update, latitude=None, longitude=None, gps_time=None)
    elif (update.latitude, update.longitude) != (base.latitude, base.longitude):
        # An untimed new fix must not inherit the timestamp of the previous pin.
        base = replace(base, gps_time=None)
    merged = base
    for field_name in CheryData.__dataclass_fields__:
        value = getattr(update, field_name)
        if value is not None:
            merged = replace(merged, **{field_name: value})
    return merged


def apply_command_feedback(data: CheryData, command_id: str, **kwargs: Any) -> CheryData:
    """Optimistically update coordinator data after a successful remote command."""
    if command_id == "ve_1104":
        enabled = kwargs.get("enabled")
        if enabled is True:
            return replace(data, hvac_enabled=True)
        if enabled is False:
            return replace(data, hvac_enabled=False)
    if command_id == "ve_1105":
        action = str(kwargs.get("action", "lock")).lower()
        return replace(data, is_locked=action != "unlock")
    if command_id == "ve_1103":
        enabled = kwargs.get("enabled")
        if enabled is not None:
            return replace(data, front_windshield_heating=enabled)
    if command_id == "ve_1135":
        enabled = kwargs.get("enabled")
        if enabled is not None:
            return replace(data, rear_window_defrost=enabled)
    if command_id == "ve_1108":
        enabled = kwargs.get("enabled")
        if enabled is not None:
            return replace(data, front_windshield_defrost=enabled, hvac_enabled=enabled)
    if command_id == "ve_1109":
        enabled = kwargs.get("enabled")
        if enabled is True:
            return replace(data, air_purification=True, hvac_enabled=True)
        if enabled is False:
            return replace(data, air_purification=False)
    if command_id == "ve_1201":
        enabled = kwargs.get("enabled")
        if enabled is True:
            return replace(data, is_charging=True)
        if enabled is False:
            return replace(data, is_charging=False)
    if command_id == "ve_1202":
        enabled = kwargs.get("enabled")
        start_minutes = kwargs.get("start_minutes")
        duration_hours = kwargs.get("duration_hours")
        if enabled is not None:
            plan = build_charge_plan(
                switch_status=1 if enabled else 0,
                start_minutes=int(start_minutes or 480),
                duration_hours=float(duration_hours or 6),
            )
            return replace(
                data,
                scheduled_charge_enabled=enabled,
                charge_appoint_plan=plan,
            )
    if command_id == "ve_1203":
        enabled = kwargs.get("enabled")
        if enabled is not None:
            return replace(data, steering_wheel_heating=enabled)
    if command_id == "ve_1204":
        return _apply_seat_feedback(data, kwargs)
    if command_id == "ve_1205":
        return replace(data, trunk_open=str(kwargs.get("action", "open")).lower() == "open")
    if command_id == "ve_1206":
        action = str(kwargs.get("action", "open")).lower()
        opened = action != "close"
        position = ACTION_TO_POSITION.get(action, 100 if opened else 0)
        return replace(
            data,
            window_front_left_open=opened,
            window_front_right_open=opened,
            window_rear_left_open=opened,
            window_rear_right_open=opened,
            window_front_left_position=position,
            window_front_right_position=position,
            window_rear_left_position=position,
            window_rear_right_position=position,
        )
    if command_id == "ve_1207":
        action = str(kwargs.get("action", "open")).lower()
        opened = action != "close"
        return replace(
            data,
            sunroof_open=opened,
            sunroof_position=ACTION_TO_POSITION.get(action, 100 if opened else 0),
        )
    if command_id == "ve_1301":
        return _apply_comfort_macro(data, enabled=bool(kwargs.get("enabled", True)), heat=True)
    if command_id == "ve_1302":
        return _apply_comfort_macro(data, enabled=bool(kwargs.get("enabled", True)), heat=False)
    if command_id == "ve_1303":
        return replace(data, theft_alarm=bool(kwargs.get("enabled", True)))
    return data


HI_SETPOINT = 31.0
LO_SETPOINT = 15.0


def climate_at_hi(data: CheryData) -> bool | None:
    """True when climate is running at the HI setpoint."""
    return _climate_at_extreme(data, hi=True)


def climate_at_lo(data: CheryData) -> bool | None:
    """True when climate is running at the LO setpoint."""
    return _climate_at_extreme(data, hi=False)


def _climate_at_extreme(data: CheryData, *, hi: bool) -> bool | None:
    if data.hvac_enabled is False:
        return False
    if data.target_temperature is None:
        return None
    if hi:
        at_extreme = data.target_temperature >= HI_SETPOINT - 0.5
    else:
        at_extreme = data.target_temperature <= LO_SETPOINT + 0.5
    if data.hvac_enabled is None:
        return at_extreme
    return bool(data.hvac_enabled) and at_extreme


def _apply_comfort_macro(data: CheryData, *, enabled: bool, heat: bool) -> CheryData:
    """Reflect a climate HI or LO command. Seats and the wheel stay untouched."""
    temperature = HI_SETPOINT if heat else LO_SETPOINT
    return replace(
        data,
        hvac_enabled=enabled,
        target_temperature=temperature if enabled else data.target_temperature,
        heat_everything=enabled and heat,
        cool_everything=enabled and not heat,
    )


def parse_theft_alarm(response: Any) -> bool | None:
    """Return the theft-alarm switch from a querySwitch payload."""
    value = _find_key(response, "theftAlarmSwitch")
    if value is None:
        return None
    return str(value).strip() not in {"0", "false", "False"}


def vehicle_choices(vehicles: list[Any]) -> list[tuple[str, str]]:
    """Return ``(vin, label)`` rows for the setup picker.

    Labels prefer nickname, model and colour. The full VIN is not shown.
    Identical labels gain the last four VIN characters so two cars stay distinct.
    """
    rows: list[tuple[str, str]] = []
    for item in vehicles:
        data = CheryData.from_api_response(item)
        vin = data.vin
        if not vin:
            continue
        rows.append((vin, _vehicle_choice_label(data, vin)))
    counts: dict[str, int] = {}
    for _vin, label in rows:
        counts[label] = counts.get(label, 0) + 1
    labeled: list[tuple[str, str]] = []
    for vin, label in rows:
        if counts[label] > 1:
            label = f"{label} ({vin[-4:]})"
        labeled.append((vin, label))
    return labeled


def _vehicle_choice_label(data: CheryData, vin: str) -> str:
    parts: list[str] = []
    name = vehicle_display_name(data)
    if name and name != "Chery Vehicle":
        parts.append(name)
    model = data.vehicle_full_name
    if model and model not in parts and not _contains_same(model, vin):
        parts.append(model)
    color = data.vehicle_color_name_en
    if color and color not in parts:
        parts.append(color)
    if not parts:
        return f"…{vin[-4:]}"
    return " · ".join(parts)


def _contains_same(value: str, vin: str) -> bool:
    return value.strip().upper() == vin.strip().upper()


def _find_key(payload: Any, key: str) -> Any:
    if not isinstance(payload, dict):
        return None
    if payload.get(key) not in (None, ""):
        return payload.get(key)
    for nested in ("body", "data"):
        found = _find_key(payload.get(nested), key)
        if found is not None:
            return found
    return None


def _first(data: dict[str, Any], *keys: str) -> Any:
    """Return the first present, non-empty value for possible API keys."""
    for key in keys:
        value = data.get(key)
        if value not in (None, ""):
            return value
    return None


def _as_float(value: Any) -> float | None:
    """Convert numeric API values to float, preserving missing/malformed as None."""
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


# Parked vehicles send these instead of a live high-voltage reading.
_HV_VOLTAGE_OFF = 0.0
_HV_CURRENT_OFF = -1000.0


def _traction_voltage(value: Any) -> float | None:
    """Return pack voltage, ignoring the 0 V placeholder sent with HV off."""
    voltage = _as_float(value)
    if voltage is None or voltage == _HV_VOLTAGE_OFF:
        return None
    return voltage


def _traction_current(value: Any) -> float | None:
    """Return pack current, ignoring the -1000 A placeholder sent with HV off."""
    current = _as_float(value)
    if current is None or current == _HV_CURRENT_OFF:
        return None
    return current


def _is_numeric_code(value: Any, expected: float) -> bool:
    """Return True when an API code equals ``expected``, including ``"1.0"``."""
    if value in (None, ""):
        return False
    try:
        return float(value) == expected
    except (TypeError, ValueError):
        return False


def _charging_power_kw(payload: dict[str, Any]) -> float | None:
    """Return charging power in kW.

    BEVs send ``chargingPower``. PHEV head units on this same realtime API omit
    it, so while ``chargeState`` is charging the pack power ``|V × I| / 1000``
    is used. Any other known charge state is 0 kW.
    """
    reported = _as_float(payload.get("chargingPower"))
    if reported is not None:
        return reported
    if not _is_numeric_code(payload.get("chargeState"), 1):
        if payload.get("chargeState") in (None, ""):
            return None
        return 0.0
    voltage = _traction_voltage(payload.get("totalVoltage"))
    current = _traction_current(payload.get("totalCurrent"))
    if voltage is None or current is None:
        return None
    return round(abs(voltage * current) / 1000.0, 2)


def _as_bool(value: Any) -> bool | None:
    """Convert common API boolean representations to bool."""
    if isinstance(value, bool):
        return value
    if value in (None, ""):
        return None
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes", "on", "locked", "charging"}:
            return True
        if normalized in {"false", "0", "no", "off", "unlocked", "not_charging"}:
            return False
    if isinstance(value, int | float):
        return bool(value)
    return None


def _normalize_tire_pressures(value: Any) -> dict[str, float | None] | None:
    """Normalize tire pressures to a string-keyed dict in bar."""
    if not isinstance(value, dict):
        return None
    return {str(key): _as_float(pressure) for key, pressure in value.items()}


def _kpa_to_bar(value: Any) -> float | None:
    """Convert tire pressure from kPa to bar."""
    kpa = _as_float(value)
    if kpa is None:
        return None
    return kpa * 0.01


def _tire_pressure_bar(payload: dict[str, Any], kpa_key: str, bar_key: str) -> float | None:
    """Return tire pressure in bar from kPa or a direct bar field."""
    return _kpa_to_bar(payload.get(kpa_key)) or _as_float(payload.get(bar_key))


def _state_on(value: Any) -> bool | None:
    """Return True when a realtime flag uses 1 for active."""
    if value in (None, ""):
        return None
    return str(value) == "1"


def _seat_levels(payload: dict[str, Any]) -> dict[str, int] | None:
    """Return the reported seat heating/ventilation levels (0 = off, 1-3)."""
    levels: dict[str, int] = {}
    for attr, field in SEAT_LEVEL_FIELDS.items():
        try:
            levels[attr] = int(float(payload[field]))
        except (KeyError, TypeError, ValueError):
            continue
    return levels or None


def _level_on(value: Any) -> bool | None:
    """Return True when a realtime level field (0 = off, 1..n = level) is active."""
    if value in (None, ""):
        return None
    try:
        return float(value) > 0
    except (TypeError, ValueError):
        return str(value).lower() not in ("0", "false", "off", "none")


def _alert_active(value: Any) -> bool | None:
    """Return True when a ``*Call`` warning flag reports an active alert."""
    if value in (None, ""):
        return None
    return str(value) != "0"


def _is_open(value: Any) -> bool | None:
    """Return True when a realtime door/window/trunk flag is not closed (0)."""
    if value in (None, ""):
        return None
    return str(value) != "0"


WINDOW_STATE_TO_POSITION = {"0": 0, "1": 50, "3": 100}
SUNROOF_STATE_TO_POSITION = {"0": 0, "2": 50, "3": 100}


def _window_position(value: Any) -> int | None:
    """Map a window's 3-way state (0=closed, 1=vent, 3=open) to a cover position."""
    if value in (None, ""):
        return None
    return WINDOW_STATE_TO_POSITION.get(str(value))


def _sunroof_position(value: Any) -> int | None:
    """Map the sunroof's 3-way state (0=closed, 2=tilt, 3=open) to a cover position."""
    if value in (None, ""):
        return None
    return SUNROOF_STATE_TO_POSITION.get(str(value))


def apply_charge_appointment(
    data: CheryData,
    result: tuple[bool | None, dict[str, Any] | None] | None,
) -> CheryData:
    """Overlay a chargeAppointQuery result without clearing a missing plan."""
    if result is None:
        return data
    enabled, plan = result
    updates: dict[str, Any] = {}
    if enabled is not None:
        updates["scheduled_charge_enabled"] = enabled
    if plan is not None:
        updates["charge_appoint_plan"] = plan
    if not updates:
        return data
    return replace(data, **updates)


# Keys the TSP uses for the departure-appointment list. ``appointmentTravelSetVOS``
# is what ``/asd/travelManage/travelQuery`` answers (the list the app shows);
# ``preparePlans`` from ``/asd/prepareManage/prepareQuery`` is a different feature.
APPOINTMENT_PLAN_KEYS: tuple[str, ...] = (
    "appointmentTravelSetVOS",
    "appointmentTravelAOS",
)


def _switch_on(value: Any, *, default: bool = False) -> bool:
    """Return whether a TSP switch field means on (``"1"``/``1``/``True``)."""
    if value in (None, ""):
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip() in {"1", "true", "True"}


def _appointment_body(payload: Any) -> dict[str, Any] | None:
    """Return the dict that carries the departure-plan list, or None."""
    if not isinstance(payload, dict):
        return None
    data: Any = payload
    for wrapper in ("body", "data"):
        nested = data.get(wrapper)
        if isinstance(nested, dict):
            data = nested
            break
    return data if isinstance(data, dict) else None


def parse_appointment_plans(payload: Any) -> list[dict[str, Any]] | None:
    """Return the departure plans from a ``travelQuery`` payload, or None.

    The answer looks like ``{"code": "000000", "body": {"appointmentTravelSetVOS":
    [...], "mainSwitcher": "1", "vin": ...}}`` and the entries use the same field
    names as the ``appointmentTravel`` write: ``travelTime``, ``travelDate``,
    ``switcher``, ``id``, ``travelAppointMainId``.

    ``travelTime`` is minutes from midnight in UTC, not local: a plan the app
    shows as 08:55 answers 475 while Poland is on CET, the same shift the
    charging plan uses for ``startTime``. The normalised ``travel_time`` here is
    local wall-clock, so reading and writing stay symmetric with
    :func:`~.vehicle_commands.build_travel_appoint_body`.

    The appointment model carries no plan names, so the first plan is named
    after the managed departure plan and the rest ``Plan N``. That is what the
    time and switch entities match on.
    """
    data = _appointment_body(payload)
    if data is None:
        return None
    entries: Any = None
    for key in APPOINTMENT_PLAN_KEYS:
        if key in data:
            entries = data[key]
            break
    if entries is None:
        return None
    if isinstance(entries, dict):
        entries = [entries]
    if not isinstance(entries, list):
        return None
    main_switch = _switch_on(data.get("mainSwitcher"), default=True)
    plans: list[dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        raw_time = entry.get("travelTime", entry.get("travel_time"))
        if raw_time in (None, ""):
            continue
        text = str(raw_time).strip()
        if ":" in text:
            try:
                travel_time = normalize_travel_time(text)
            except ValueError:
                continue
        else:
            try:
                minutes = int(float(text))
            except (TypeError, ValueError):
                continue
            travel_time = format_minutes_as_hhmm(utc_minutes_to_local(minutes))
        raw_days = entry.get("travelDate") or entry.get("days") or ()
        days: list[int] = []
        for item in raw_days if isinstance(raw_days, (list, tuple, set)) else ():
            try:
                day = int(item)
            except (TypeError, ValueError):
                continue
            if 1 <= day <= 7 and day not in days:
                days.append(day)
        plans.append(
            {
                "plan_id": str(
                    entry.get("id")
                    or entry.get("planId")
                    or entry.get("travelAppointMainId")
                    or ""
                ).strip()
                or None,
                "name": DEPARTURE_PLAN_NAME if not plans else f"Plan {len(plans) + 1}",
                "travel_time": travel_time,
                "days": sorted(days) or list(ALL_DAYS),
                "enabled": main_switch and _switch_on(entry.get("switcher"), default=True),
                "temperature": None,
                "features": {key: False for key in FEATURE_KEYS},
            }
        )
    return plans


def parse_travel_appointment(payload: Any) -> list[dict[str, Any]] | None:
    """Return the departure plans from a travel appointment query.

    ``None`` means the payload carried no recognisable plan list, so the
    coordinator keeps the last known plans instead of clearing them. The app
    reads the departure appointment first; ``preparePlans`` is the older
    prepare-car list and stays as the fallback for cars that answer it.
    """
    plans = parse_appointment_plans(payload)
    if plans is not None:
        return plans
    return parse_prepare_plans(payload)


def apply_travel_appointment(
    data: CheryData,
    plans: list[dict[str, Any]] | None,
    *,
    polled_at: str | None = None,
) -> CheryData:
    """Overlay a travelAppointQuery result without clearing missing plans."""
    if plans is None:
        return data
    # travel_time is a local wall clock. Home Assistant's configured timezone
    # is the one the owner set, which is not always the container's UTC clock.
    now = dt_util.now()
    upcoming = next_prepare_departure(plans, now)
    updates: dict[str, Any] = {
        "prepare_plans": plans,
        "prepare_next_departure": upcoming.isoformat() if upcoming else None,
    }
    if polled_at is not None:
        updates["prepare_polled_at"] = polled_at
    return replace(data, **updates)


def apply_messages(
    data: CheryData,
    messages: list[dict[str, Any]] | None,
    *,
    total: int | None = None,
    unread: bool | None = None,
    unread_count: int | None = None,
    polled_at: str | None = None,
    backfilled_at: str | None = None,
) -> CheryData:
    """Overlay the stored message history; ``None`` keeps what is known."""
    if messages is None:
        return data
    updates: dict[str, Any] = {"messages": messages}
    if total is not None:
        updates["messages_total"] = total
    if unread is not None:
        updates["messages_unread"] = unread
    if unread_count is not None:
        updates["messages_unread_count"] = unread_count
    if polled_at is not None:
        updates["messages_polled_at"] = polled_at
    if backfilled_at is not None:
        updates["messages_backfilled_at"] = backfilled_at
    return replace(data, **updates)


def parse_charge_appointment(
    payload: Any,
) -> tuple[bool | None, dict[str, Any] | None] | None:
    """Read mainSwitch and the first chargeAppointPlans entry.

    Returns None when the payload has neither, so a failed parse does not
    wipe the last known plan.
    """
    if not isinstance(payload, dict):
        return None
    # tspconsole wraps query results in "body" (chargeAppointQuery answers
    # {"code": ..., "body": {"chargeAppointPlans": [...]}}); looking only at the
    # top level left every plan unread. Unwrap first, like the travel parser.
    data: Any = payload
    for wrapper in ("body", "data"):
        nested = data.get(wrapper)
        if isinstance(nested, (dict, list)):
            data = nested
            break
    if isinstance(data, list):
        plan = _parse_charge_appoint_plan(data)
        enabled = _plan_switch_on(plan)
        if enabled is None and plan is None:
            return None
        return enabled, plan
    if not isinstance(data, dict):
        return None
    plan = _parse_charge_appoint_plan(
        _first(data, "chargeAppointPlans", "charge_appoint_plans")
    )
    if plan is None and any(
        key in data for key in ("startTime", "timeConsuming", "switchStatus")
    ):
        plan = data
    main = _first(data, "mainSwitch", "mainSwitcher")
    if main not in (None, ""):
        enabled: bool | None = str(main) not in {"0", "false", "False"}
    else:
        enabled = _plan_switch_on(plan)
    if enabled is None and plan is None:
        return None
    return enabled, plan


def _parse_charge_appoint_plan(raw: Any) -> dict[str, Any] | None:
    """Return the first chargeAppointPlans entry when present."""
    if raw in (None, ""):
        return None
    if isinstance(raw, str):
        try:
            raw = ast.literal_eval(raw)
        except (SyntaxError, ValueError):
            try:
                raw = json.loads(raw)
            except (json.JSONDecodeError, ValueError):
                return None
    if not isinstance(raw, list) or not raw:
        return None
    first = raw[0]
    return first if isinstance(first, dict) else None


def _plan_switch_on(plan: dict[str, Any] | None) -> bool | None:
    """Return whether the scheduled charge plan is enabled on the vehicle."""
    if plan is None:
        return None
    status = plan.get("switchStatus")
    if status in (None, ""):
        return None
    return str(status) == "1"


def _map_code(value: Any, mapping: dict[str, str]) -> str | None:
    if value in (None, ""):
        return None
    code = str(value)
    return mapping.get(code)


def _remain_charge_time(payload: dict[str, Any]) -> float | None:
    """Return remaining charge minutes, or 0 once charging is no longer active.

    The realtime payload often keeps the last few minutes, or drops
    ``remainChargeTime`` entirely, after charging stops. ``None`` would leave
    that stale value in place.
    """
    charge_state = payload.get("chargeState")
    if charge_state not in (None, "") and not _is_numeric_code(charge_state, 1):
        return 0.0
    minutes = _as_float(payload.get("remainChargeTime"))
    if minutes is None:
        return None
    if minutes <= 0:
        return 0.0
    return minutes


def _command_level(value: Any) -> int:
    """Seat command level: 1-3, default 3 (what the plain switch sends)."""
    try:
        return min(3, max(1, int(value)))
    except (TypeError, ValueError):
        return 3


def _apply_seat_feedback(data: CheryData, kwargs: dict[str, Any]) -> CheryData:
    field = str(kwargs.get("seat_field", ""))
    enabled = kwargs.get("enabled")
    attr = SEAT_FIELD_TO_ATTR.get(field)
    if attr is None or enabled is None:
        return data
    updates: dict[str, Any] = {attr: enabled}
    if data.seat_levels is not None:
        levels = dict(data.seat_levels)
        levels[attr] = _command_level(kwargs.get("level")) if enabled else 0
        updates["seat_levels"] = levels
    exclusive = SEAT_EXCLUSIVE_ATTR.get(attr)
    if enabled and exclusive:
        updates[exclusive] = False
    return replace(data, **updates)
