# pyright: reportIncompatibleVariableOverride=false

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfLength,
    UnitOfPower,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

from .alerts import alerts_content, collect_alerts
from .const import (
    MESSAGES_CONTENT_ITEMS,
    NO_COMMAND_ERROR,
)
from .coordinator import CheryEuropeDataUpdateCoordinator
from .data import CheryData
from .departure import departure_days, departure_state
from .entity import CheryEuropeEntity, iter_entry_coordinators, stable_unique_id
from .messages import (
    message_line,
    messages_attributes,
    messages_content,
    unread_messages,
)
from .prepare_plan import next_run

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class CheryEuropeSensorEntityDescription(SensorEntityDescription):
    """Describes a Chery Europe vehicle sensor."""

    value_fn: Callable[[CheryData], StateType]


SENSOR_DESCRIPTIONS: tuple[CheryEuropeSensorEntityDescription, ...] = (
    CheryEuropeSensorEntityDescription(
        key="charging_power_kw",
        name="Charging power",
        translation_key="charging_power_kw",
        device_class=SensorDeviceClass.POWER,
        icon="mdi:ev-station",
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.charging_power_kw,
    ),
    CheryEuropeSensorEntityDescription(
        key="battery_voltage_v",
        name="Traction battery voltage",
        translation_key="battery_voltage_v",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.battery_voltage_v,
    ),
    CheryEuropeSensorEntityDescription(
        key="battery_current_a",
        name="Traction battery current",
        translation_key="battery_current_a",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.battery_current_a,
    ),
    CheryEuropeSensorEntityDescription(
        key="battery_power_kw",
        name="Traction battery power",
        translation_key="battery_power_kw",
        device_class=SensorDeviceClass.POWER,
        icon="mdi:battery-sync",
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.battery_power_kw,
    ),
    CheryEuropeSensorEntityDescription(
        key="battery_level",
        name="Battery level",
        translation_key="battery_level",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.battery_level,
    ),
    CheryEuropeSensorEntityDescription(
        key="fuel_level",
        name="Fuel remaining",
        translation_key="fuel_level",
        icon="mdi:fuel",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.fuel_level,
    ),
    CheryEuropeSensorEntityDescription(
        key="range",
        name="Range",
        translation_key="range",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.range_km,
    ),
    CheryEuropeSensorEntityDescription(
        key="tire_pressure_front_left",
        name="Front left tire pressure",
        translation_key="tire_pressure_front_left",
        icon="mdi:car-tire-alert",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _tire_pressure(data, "front_left"),
    ),
    CheryEuropeSensorEntityDescription(
        key="tire_pressure_front_right",
        name="Front right tire pressure",
        translation_key="tire_pressure_front_right",
        icon="mdi:car-tire-alert",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _tire_pressure(data, "front_right"),
    ),
    CheryEuropeSensorEntityDescription(
        key="tire_pressure_rear_left",
        name="Rear left tire pressure",
        translation_key="tire_pressure_rear_left",
        icon="mdi:car-tire-alert",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _tire_pressure(data, "rear_left"),
    ),
    CheryEuropeSensorEntityDescription(
        key="tire_pressure_rear_right",
        name="Rear right tire pressure",
        translation_key="tire_pressure_rear_right",
        icon="mdi:car-tire-alert",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _tire_pressure(data, "rear_right"),
    ),
    CheryEuropeSensorEntityDescription(
        key="odometer",
        name="Odometer",
        translation_key="odometer",
        device_class=SensorDeviceClass.DISTANCE,
        icon="mdi:counter",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.odometer_km,
    ),
    CheryEuropeSensorEntityDescription(
        key="electric_range",
        name="Electric range",
        translation_key="electric_range",
        device_class=SensorDeviceClass.DISTANCE,
        icon="mdi:car-electric",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.electric_range_km,
    ),
    CheryEuropeSensorEntityDescription(
        key="electric_odometer",
        name="Electric odometer",
        translation_key="electric_odometer",
        device_class=SensorDeviceClass.DISTANCE,
        icon="mdi:car-electric-outline",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.electric_odometer_km,
    ),
    CheryEuropeSensorEntityDescription(
        key="vehicle_speed",
        name="Vehicle speed",
        translation_key="vehicle_speed",
        device_class=SensorDeviceClass.SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:speedometer",
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        value_fn=lambda data: data.gps_speed,
    ),
    CheryEuropeSensorEntityDescription(
        key="fuel_range",
        name="Fuel range",
        translation_key="fuel_range",
        device_class=SensorDeviceClass.DISTANCE,
        icon="mdi:gas-station",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.fuel_range_km,
    ),
    CheryEuropeSensorEntityDescription(
        key="power_consumption",
        name="Power consumption",
        translation_key="power_consumption",
        icon="mdi:flash",
        native_unit_of_measurement="kWh/100km",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.power_consumption_kwh_100km,
    ),
    CheryEuropeSensorEntityDescription(
        key="fuel_consumption",
        name="Fuel consumption",
        translation_key="fuel_consumption",
        icon="mdi:gas-station",
        native_unit_of_measurement="L/100km",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.average_fuel_consumption,
    ),
    CheryEuropeSensorEntityDescription(
        key="remain_charge_time",
        name="Remaining charge time",
        translation_key="remain_charge_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        icon="mdi:timer-sand",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.remain_charge_time_min,
    ),
    CheryEuropeSensorEntityDescription(
        key="charge_status",
        name="Charge status",
        translation_key="charge_status",
        device_class=SensorDeviceClass.ENUM,
        options=["not_charging", "charging", "charge_complete"],
        icon="mdi:ev-station",
        value_fn=lambda data: data.charge_status,
    ),
    CheryEuropeSensorEntityDescription(
        key="appointment_charge_status",
        name="Scheduled charging status",
        translation_key="appointment_charge_status",
        device_class=SensorDeviceClass.ENUM,
        options=["off", "enabled", "running"],
        icon="mdi:calendar-clock",
        value_fn=lambda data: data.appointment_charge_status,
    ),
    CheryEuropeSensorEntityDescription(
        key="vehicle_nickname",
        name="Vehicle nickname",
        translation_key="vehicle_nickname",
        icon="mdi:car-key",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.vehicle_nickname,
    ),
    CheryEuropeSensorEntityDescription(
        key="vehicle_full_name",
        name="Vehicle model",
        translation_key="vehicle_full_name",
        icon="mdi:car-info",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.vehicle_full_name,
    ),
    CheryEuropeSensorEntityDescription(
        key="vehicle_color",
        name="Vehicle color",
        translation_key="vehicle_color",
        icon="mdi:palette",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.vehicle_color_name_en,
    ),
    CheryEuropeSensorEntityDescription(
        key="vehicle_picture",
        name="Vehicle picture",
        translation_key="vehicle_picture",
        icon="mdi:car",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.vehicle_picture_url,
    ),
    CheryEuropeSensorEntityDescription(
        key="climate_min_temperature",
        name="Minimum climate temperature",
        translation_key="climate_min_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.min_temperature,
    ),
    CheryEuropeSensorEntityDescription(
        key="climate_max_temperature",
        name="Maximum climate temperature",
        translation_key="climate_max_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.max_temperature,
    ),
    # The cabin temperature the car reports (the same field the climate entity
    # uses for its current_temperature); exposed on its own so automations can
    # read it without going through the thermostat. Off by default: the value
    # already shows on the climate card, so the sensor is opt-in.
    CheryEuropeSensorEntityDescription(
        key="interior_temperature",
        name="Inside temperature",
        translation_key="interior_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        icon="mdi:thermometer",
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.interior_temperature,
    ),
    # Disabled by default: the Chery Europe API does not return any outside /
    # ambient temperature field (verified against a live 88-field status
    # payload: only inCarTemperature, frontSetTemp* and tyre temperatures are
    # sent), so this entity would stay unknown forever. Kept for models whose
    # backend does send the field -- enable it manually if yours does.
    CheryEuropeSensorEntityDescription(
        key="exterior_temperature",
        name="Outside temperature",
        translation_key="exterior_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.exterior_temperature,
    ),
    CheryEuropeSensorEntityDescription(
        key="tire_temperature_front_left",
        name="Front left tire temperature",
        translation_key="tire_temperature_front_left",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _tire_temperature(data, "front_left"),
    ),
    CheryEuropeSensorEntityDescription(
        key="tire_temperature_front_right",
        name="Front right tire temperature",
        translation_key="tire_temperature_front_right",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _tire_temperature(data, "front_right"),
    ),
    CheryEuropeSensorEntityDescription(
        key="tire_temperature_rear_left",
        name="Rear left tire temperature",
        translation_key="tire_temperature_rear_left",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _tire_temperature(data, "rear_left"),
    ),
    CheryEuropeSensorEntityDescription(
        key="tire_temperature_rear_right",
        name="Rear right tire temperature",
        translation_key="tire_temperature_rear_right",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _tire_temperature(data, "rear_right"),
    ),
)

TIMESTAMP_SENSOR_DESCRIPTIONS: tuple[CheryEuropeSensorEntityDescription, ...] = (
    CheryEuropeSensorEntityDescription(
        key="last_data_update",
        name="Last data update",
        translation_key="last_data_update",
        icon="mdi:database-clock",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.last_updated,
    ),
)

PREPARE_SENSOR_DESCRIPTIONS: tuple[CheryEuropeSensorEntityDescription, ...] = (
    CheryEuropeSensorEntityDescription(
        key="prepare_plans",
        name="Scheduled preparation",
        translation_key="prepare_plans",
        icon="mdi:car-clock",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: (
            None
            if data.prepare_plans is None
            else sum(
                1 for plan in data.prepare_plans if plan.get("enabled", True)
            )
        ),
    ),
    CheryEuropeSensorEntityDescription(
        key="prepare_next_departure",
        name="Next departure",
        translation_key="prepare_next_departure",
        device_class=SensorDeviceClass.TIMESTAMP,
        icon="mdi:clock-outline",
        value_fn=lambda data: data.prepare_next_departure,
    ),
)

ALERT_SENSOR_DESCRIPTIONS: tuple[CheryEuropeSensorEntityDescription, ...] = (
    CheryEuropeSensorEntityDescription(
        key="alerts",
        name="Alerts",
        translation_key="alerts",
        icon="mdi:alert-circle-outline",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: len(collect_alerts(data)),
    ),
    CheryEuropeSensorEntityDescription(
        key="alerts_content",
        name="Alert details",
        translation_key="alerts_content",
        icon="mdi:alert-decagram-outline",
        value_fn=lambda data: alerts_content(collect_alerts(data)),
    ),
)

MESSAGE_SENSOR_DESCRIPTIONS: tuple[CheryEuropeSensorEntityDescription, ...] = (
    CheryEuropeSensorEntityDescription(
        key="messages",
        name="Messages",
        translation_key="messages",
        icon="mdi:message-text-outline",
        value_fn=lambda data: messages_content((data.messages or [])[:1]),
    ),
    CheryEuropeSensorEntityDescription(
        key="messages_unread",
        name="Unread messages",
        translation_key="messages_unread",
        icon="mdi:email-badge",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: (
            None
            if data.messages is None and data.messages_unread_count is None
            else data.messages_unread_count or 0
        ),
    ),
)

STATUS_SENSOR_DESCRIPTIONS: tuple[CheryEuropeSensorEntityDescription, ...] = (
    CheryEuropeSensorEntityDescription(
        key="command_status",
        name="Command result",
        translation_key="command_status",
        icon="mdi:car-cog",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.command_status,
    ),
    CheryEuropeSensorEntityDescription(
        key="command_error_code",
        name="Command error code",
        translation_key="command_error_code",
        icon="mdi:alert-circle-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.command_error_code or NO_COMMAND_ERROR,
    ),
    CheryEuropeSensorEntityDescription(
        key="command_error_text",
        name="Command error",
        translation_key="command_error_text",
        icon="mdi:alert-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.command_error_text or NO_COMMAND_ERROR,
    ),
    CheryEuropeSensorEntityDescription(
        key="wake_status",
        name="Wake result",
        translation_key="wake_status",
        icon="mdi:car-connected",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.wake_status,
    ),
    CheryEuropeSensorEntityDescription(
        key="probe_status",
        name="Position result",
        translation_key="probe_status",
        icon="mdi:crosshairs-gps",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.probe_status,
    ),
)

# What the car pushes on the MQTT message-centre topic last: the service code
# (e.g. 301, 1301) is the state, the frame itself is an attribute. This is how
# a reply the integration does not act on can still be read from Home
# Assistant.
MQTT_REPLY_SENSOR_DESCRIPTIONS: tuple[CheryEuropeSensorEntityDescription, ...] = (
    CheryEuropeSensorEntityDescription(
        key="mqtt_last_reply",
        name="MQTT reply",
        translation_key="mqtt_last_reply",
        icon="mdi:message-badge-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        # A debug aid, not a reading: registered off so it stays invisible (and
        # records no history) until it is enabled by hand.
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.mqtt_last_service or NO_COMMAND_ERROR,
    ),
)


def _tire_pressure(data: CheryData, key: str) -> float | None:
    """Return a tire pressure by normalized tire position key."""
    if data.tire_pressures is None:
        return None
    return data.tire_pressures.get(key)


def _tire_temperature(data: CheryData, key: str) -> float | None:
    """Return a tire temperature by normalized tire position key."""
    if data.tire_temperatures is None:
        return None
    return data.tire_temperatures.get(key)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Chery Europe sensors from a config entry."""
    entities = []
    for coordinator in iter_entry_coordinators(entry):
        entities.extend(
            CheryEuropeSensor(coordinator, description, entry)
            for description in SENSOR_DESCRIPTIONS
        )
        entities.extend(
            CheryEuropeStatusSensor(coordinator, description, entry)
            for description in STATUS_SENSOR_DESCRIPTIONS
        )
        entities.extend(
            CheryEuropeMqttReplySensor(coordinator, description, entry)
            for description in MQTT_REPLY_SENSOR_DESCRIPTIONS
        )
        entities.extend(
            CheryEuropeTimestampSensor(coordinator, description, entry)
            for description in TIMESTAMP_SENSOR_DESCRIPTIONS
        )
        entities.extend(
            CheryEuropePrepareSensor(coordinator, description, entry)
            for description in PREPARE_SENSOR_DESCRIPTIONS
        )
        entities.extend(
            CheryEuropeAlertSensor(coordinator, description, entry)
            for description in ALERT_SENSOR_DESCRIPTIONS
        )
        entities.extend(
            CheryEuropeMessageSensor(coordinator, description, entry)
            for description in MESSAGE_SENSOR_DESCRIPTIONS
        )
    async_add_entities(entities)


class _CheryEuropeRestoreSensor(CheryEuropeEntity, RestoreSensor):
    """Sensor that keeps the last known value across HA restarts."""

    entity_description: CheryEuropeSensorEntityDescription
    _restored: StateType = None
    _last_known: StateType = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_sensor_data()
        if last is not None:
            self._restored = last.native_value

    def _live_value(self) -> StateType:
        if self.coordinator.data is None:
            return None
        try:
            return self.entity_description.value_fn(self.chery_data)
        except (KeyError, TypeError, ValueError, AttributeError):
            return None

    @property
    def native_value(self) -> StateType:
        live = self._live_value()
        if live is not None:
            self._last_known = live
            return live
        if self._last_known is not None:
            return self._last_known
        return self._restored


class CheryEuropeSensor(_CheryEuropeRestoreSensor):
    """Representation of a Chery Europe vehicle sensor."""

    def __init__(
        self,
        coordinator: CheryEuropeDataUpdateCoordinator,
        description: CheryEuropeSensorEntityDescription,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description, entry)
        self._attr_translation_key = description.translation_key
        self._attr_unique_id = stable_unique_id(entry, description.key, coordinator)

    @property
    def native_value(self) -> StateType:
        """Return the sensor value from coordinator data."""
        value = super().native_value
        if value is None:
            return None
        if isinstance(value, str):
            return value
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @property
    def entity_picture(self) -> str | None:
        """Return the vehicle picture URL for the diagnostic picture sensor."""
        if self.entity_description.key != "vehicle_picture":
            return None
        return self.chery_data.vehicle_picture_url

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return vehicle metadata for this sensor."""
        return {
            "last_updated": self.chery_data.last_updated,
        }

    @property
    def available(self) -> bool:
        """Return if entity data is available."""
        return self.coordinator.data is not None and super().available


class CheryEuropePrepareSensor(CheryEuropeEntity, SensorEntity):
    """Scheduled cabin/battery preparation: plan count and next departure."""

    entity_description: CheryEuropeSensorEntityDescription

    def __init__(
        self,
        coordinator: CheryEuropeDataUpdateCoordinator,
        description: CheryEuropeSensorEntityDescription,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the preparation sensor."""
        super().__init__(coordinator, description, entry)
        self._attr_translation_key = description.translation_key
        self._attr_unique_id = stable_unique_id(entry, description.key, coordinator)

    @property
    def native_value(self) -> StateType:
        """Return the enabled plan count or the next departure timestamp.

        The TSP answers ``preparePlans: []`` for this car — the newer
        ``appointmentTravel`` plans are write-only — so when the poll reports
        no plans the managed departure plan Home Assistant commanded is the
        only real schedule there is.
        """
        if self.coordinator.data is None:
            return None
        data = self.chery_data
        travel_time, armed = departure_state(self.coordinator)
        if self.entity_description.key == "prepare_plans":
            plans = data.prepare_plans
            if plans is None:
                return None
            if plans:
                return sum(1 for plan in plans if plan.get("enabled", True))
            return 1 if armed else 0
        raw = data.prepare_next_departure
        if raw:
            return dt_util.parse_datetime(raw)
        if not armed:
            return None
        plan = {"travel_time": travel_time, "days": departure_days(self.coordinator)}
        return next_run(plan, dt_util.now())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the plan details so automations can read them."""
        data = self.chery_data
        if self.entity_description.key != "prepare_plans":
            return {"last_updated": data.last_updated}
        plans = data.prepare_plans
        return {
            "last_updated": data.last_updated,
            "polled_at": data.prepare_polled_at,
            "plans": [
                {
                    "plan_id": plan.get("plan_id"),
                    "name": plan.get("name"),
                    "travel_time": plan.get("travel_time"),
                    "days": plan.get("days"),
                    "enabled": plan.get("enabled"),
                    "temperature": plan.get("temperature"),
                    **{
                        key: value
                        for key, value in (plan.get("features") or {}).items()
                        if value
                    },
                }
                for plan in plans or []
            ],
        }


class CheryEuropeStatusSensor(_CheryEuropeRestoreSensor):
    """Diagnostic text sensor for command/wake/probe results."""

    def __init__(
        self,
        coordinator: CheryEuropeDataUpdateCoordinator,
        description: CheryEuropeSensorEntityDescription,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator, description, entry)
        self._attr_translation_key = description.translation_key
        self._attr_unique_id = stable_unique_id(entry, description.key, coordinator)


class CheryEuropeMqttReplySensor(_CheryEuropeRestoreSensor):
    """Diagnostic: the last frame pushed on the message-centre topic."""

    def __init__(
        self,
        coordinator: CheryEuropeDataUpdateCoordinator,
        description: CheryEuropeSensorEntityDescription,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator, description, entry)
        self._attr_translation_key = description.translation_key
        self._attr_unique_id = stable_unique_id(entry, description.key, coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        if data is None:
            return {}
        return {
            "received_at": data.mqtt_last_at,
            "frames_seen": data.mqtt_frames_seen,
            "payload": data.mqtt_last_payload,
        }


class CheryEuropeTimestampSensor(_CheryEuropeRestoreSensor):
    """When the vehicle telemetry last changed, not the age of the GPS fix."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _last_known_dt: datetime | None = None

    def __init__(
        self,
        coordinator: CheryEuropeDataUpdateCoordinator,
        description: CheryEuropeSensorEntityDescription,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator, description, entry)
        self._attr_translation_key = description.translation_key
        self._attr_unique_id = stable_unique_id(entry, description.key, coordinator)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        restored = self._restored
        if isinstance(restored, str):
            restored = dt_util.parse_datetime(restored)
        if not (isinstance(restored, datetime) and restored.tzinfo is not None):
            restored = None
        self._restored = restored

    def _parse_timestamp(self, value: StateType) -> datetime | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, str):
            parsed = dt_util.parse_datetime(value)
        else:
            return None
        if parsed is None or parsed.tzinfo is None:
            return None
        return parsed

    @property
    def native_value(self) -> datetime | None:
        live = self._parse_timestamp(self._live_value())
        if live is not None:
            self._last_known_dt = live
            return live
        if self._last_known_dt is not None:
            return self._last_known_dt
        return self._parse_timestamp(self._restored)


class CheryEuropeAlertSensor(CheryEuropeEntity, SensorEntity):
    """Active vehicle alerts: a count plus the alert texts."""

    entity_description: CheryEuropeSensorEntityDescription

    def __init__(
        self,
        coordinator: CheryEuropeDataUpdateCoordinator,
        description: CheryEuropeSensorEntityDescription,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the alert sensor."""
        super().__init__(coordinator, description, entry)
        self._attr_translation_key = description.translation_key
        self._attr_unique_id = stable_unique_id(entry, description.key, coordinator)

    def _language(self) -> str | None:
        """Return the Home Assistant UI language for the alert texts."""
        return getattr(self.hass.config, "language", None)

    def _alerts(self):
        if self.coordinator.data is None:
            return []
        return collect_alerts(self.chery_data, self._language())

    @property
    def native_value(self) -> StateType:
        """Return the alert count or the alert texts."""
        if self.coordinator.data is None:
            return None
        alerts = self._alerts()
        if self.entity_description.key == "alerts":
            return len(alerts)
        return alerts_content(alerts)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return every active alert so automations can read the texts."""
        data = self.chery_data
        alerts = self._alerts()
        return {
            "last_updated": data.last_updated,
            "count": len(alerts),
            "warnings": sum(1 for alert in alerts if alert.severity == "warning"),
            "categories": sorted({alert.category for alert in alerts}),
            "alerts": [alert.as_dict() for alert in alerts],
        }


class CheryEuropeMessageSensor(CheryEuropeEntity, SensorEntity):
    """Vehicle message inbox: the message count plus the message texts."""

    entity_description: CheryEuropeSensorEntityDescription

    def __init__(
        self,
        coordinator: CheryEuropeDataUpdateCoordinator,
        description: CheryEuropeSensorEntityDescription,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the message sensor."""
        super().__init__(coordinator, description, entry)
        self._attr_translation_key = description.translation_key
        self._attr_unique_id = stable_unique_id(entry, description.key, coordinator)

    def _messages(self) -> list[dict[str, Any]]:
        """Return the stored message history (empty until the first poll)."""
        if self.coordinator.data is None:
            return []
        return list(self.chery_data.messages or [])

    @property
    def native_value(self) -> StateType:
        """Return the inbox size, the unread count, the last title or the texts."""
        if self.coordinator.data is None:
            return None
        data = self.chery_data
        key = self.entity_description.key
        if key == "messages_unread":
            if data.messages is None and data.messages_unread_count is None:
                return None
            return data.messages_unread_count or 0
        # The newest message is the state; HA cuts states at 255 characters, so the
        # complete text and the growing list live in the attributes.
        return messages_content(self._messages()[:1]) or None

    @property
    def icon(self) -> str | None:
        """Return an inbox icon that reflects the unread counter."""
        if self.entity_description.key != "messages_unread":
            return self.entity_description.icon
        if self.coordinator.data is None:
            return "mdi:email-outline"
        return "mdi:email-alert" if self.chery_data.messages_unread_count else "mdi:email-outline"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the history summary, the unread list or the last message."""
        data = self.chery_data
        key = self.entity_description.key
        items = self._messages()
        if key == "messages_unread":
            return {
                "total": data.messages_total,
                "unread_count": data.messages_unread_count,
                "flag_set": data.messages_unread,
                "last_updated": data.messages_polled_at,
                "backfilled_at": data.messages_backfilled_at,
                "unread": [
                    line
                    for line in (
                        message_line(message) for message in unread_messages(items)
                    )
                    if line
                ][:MESSAGES_CONTENT_ITEMS],
            }
        if key != "messages":
            return {}
        return messages_attributes(
            items,
            total=data.messages_total,
            unread=data.messages_unread,
            polled_at=data.messages_polled_at,
            unread_total=data.messages_unread_count,
            backfilled_at=data.messages_backfilled_at,
        )


# Backwards compatibility alias for tests and external consumers
SENSOR_TYPES = SENSOR_DESCRIPTIONS
