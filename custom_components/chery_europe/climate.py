from typing import Any

import voluptuous as vol
from homeassistant.components.climate import ClimateEntity, ClimateEntityDescription
from homeassistant.components.climate.const import ClimateEntityFeature, HVACMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.entity_platform import AddEntitiesCallback, async_get_current_platform

from .const import (
    ATTR_COMMAND_ID,
    ATTR_PIN,
    CLIMATE,
    DOMAIN,
    SERVICE_SEND_COMMAND,
)
from .coordinator import CheryEuropeDataUpdateCoordinator
from .entity import (
    CheryEuropeEntity,
    async_sync_unsupported,
    control_permissions,
    iter_entry_coordinators,
    keep_feature,
    stable_unique_id,
    vehicle_uid,
)
from .pin import resolve_pin
from .vehicle_commands import DEFAULT_AIR_DURATION

PARALLEL_UPDATES = 0

# HA 2026.11 renamed the climate temperatures to native_* (unit, current and
# target); the old names stay as deprecated aliases until 2027.11. Cores
# before that only know the old names, and hacs.json still allows 2026.5.
_NATIVE_TEMPERATURE_NAMES = hasattr(ClimateEntity, "native_current_temperature")

CLIMATE_COMMAND_ID = "ve_1104"
# 15 °C and 31 °C are the car's LO and HI setpoints. The vehicle list often
# reports a narrower everyday range (16–30); those two ends still work.
MIN_TEMPERATURE = 15
MAX_TEMPERATURE = 31
DEFAULT_TARGET_TEMPERATURE = 22

PIN_SCHEMA = cv.make_entity_service_schema(
    {vol.Optional(ATTR_PIN): vol.All(cv.string, vol.Length(min=1))}
)
TEMPERATURE_PIN_SCHEMA = cv.make_entity_service_schema(
    {
        vol.Optional(ATTR_PIN): vol.All(cv.string, vol.Length(min=1)),
        vol.Required(ATTR_TEMPERATURE): vol.All(
            vol.Coerce(float), vol.Range(min=MIN_TEMPERATURE, max=MAX_TEMPERATURE)
        ),
    }
)

CLIMATE_DESCRIPTION = ClimateEntityDescription(
    key="hvac",
    name="HVAC",
    translation_key="hvac",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Chery Europe climate entity from a config entry."""
    platform = async_get_current_platform()
    platform.async_register_entity_service(
        "set_temperature",
        TEMPERATURE_PIN_SCHEMA,
        "async_set_temperature",
        supports_response=SupportsResponse.NONE,
    )
    platform.async_register_entity_service(
        "turn_on",
        PIN_SCHEMA,
        "async_turn_on",
        supports_response=SupportsResponse.NONE,
    )
    platform.async_register_entity_service(
        "turn_off",
        PIN_SCHEMA,
        "async_turn_off",
        supports_response=SupportsResponse.NONE,
    )

    unsupported: list[str] = []
    entities = []
    for coordinator in iter_entry_coordinators(entry):
        perms = control_permissions(coordinator)
        vin = vehicle_uid(coordinator, entry)
        if keep_feature(perms, CLIMATE_DESCRIPTION.key, f"{vin}_hvac_climate", unsupported):
            entities.append(CheryEuropeClimate(coordinator, CLIMATE_DESCRIPTION, entry))
    async_add_entities(entities)
    async_sync_unsupported(
        hass,
        CLIMATE,
        entities,
        unsupported,
    )


class CheryEuropeClimate(CheryEuropeEntity, ClimateEntity):
    """Representation of Chery Europe vehicle HVAC."""

    entity_description: ClimateEntityDescription
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT, HVACMode.AUTO]
    _attr_min_temp = MIN_TEMPERATURE
    _attr_max_temp = MAX_TEMPERATURE
    # HA 2026.11 renamed the climate temperature family to native_* and turns
    # the old names into deprecation errors in 2027.11. Older cores only know
    # the old names, and hacs.json still allows 2026.5, so pick the names the
    # running core understands. Drop the branches once hacs.json requires
    # 2026.11.
    if _NATIVE_TEMPERATURE_NAMES:
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )

    def __init__(
        self,
        coordinator: CheryEuropeDataUpdateCoordinator,
        description: ClimateEntityDescription,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the climate entity."""
        super().__init__(coordinator, description, entry)
        self._attr_translation_key = description.translation_key
        self._attr_unique_id = stable_unique_id(entry, f"{description.key}_climate", coordinator)
        self._target_temperature = _api_value(self.chery_data, "target_temperature")
        self._hvac_mode = _initial_hvac_mode(self.chery_data)

    @property
    def min_temp(self) -> float:
        """Return LO, even when the vehicle list only advertises 16 °C."""
        value = _api_value(self.chery_data, "min_temperature")
        reported = float(value) if value is not None else MIN_TEMPERATURE
        return min(reported, float(MIN_TEMPERATURE))

    @property
    def max_temp(self) -> float:
        """Return HI, even when the vehicle list only advertises 30 °C."""
        value = _api_value(self.chery_data, "max_temperature")
        reported = float(value) if value is not None else MAX_TEMPERATURE
        return max(reported, float(MAX_TEMPERATURE))

    @property
    def entity_picture(self) -> str | None:
        """Return the vehicle picture from the vehicle list."""
        return self.chery_data.vehicle_picture_url

    def _handle_coordinator_update(self) -> None:
        """Sync local HVAC state when realtime feedback arrives."""
        enabled = _api_value(self.chery_data, "hvac_enabled")
        api_mode = _map_hvac_mode(_api_value(self.chery_data, "hvac_mode"))
        if api_mode is not None:
            self._hvac_mode = api_mode
        elif enabled is True:
            if self._hvac_mode in (None, HVACMode.OFF):
                self._hvac_mode = HVACMode.AUTO
        elif enabled is False:
            self._hvac_mode = HVACMode.OFF
        target = _api_value(self.chery_data, "target_temperature")
        if target is not None:
            self._target_temperature = target
        super()._handle_coordinator_update()

    def _read_current_temperature(self) -> float | None:
        """Return interior temperature from coordinator data."""
        return self.chery_data.interior_temperature

    def _read_target_temperature(self) -> float | None:
        """Return the target temperature from API data or last set value."""
        return _api_value(self.chery_data, "target_temperature") or self._target_temperature

    # Plain properties, not the core's cached ones: the state has to follow the
    # coordinator on every read, and the deprecated names are read-only anyway.
    if _NATIVE_TEMPERATURE_NAMES:
        native_current_temperature = property(  # type: ignore[assignment]
            _read_current_temperature
        )
        native_target_temperature = property(  # type: ignore[assignment]
            _read_target_temperature
        )
    else:
        current_temperature = property(_read_current_temperature)  # type: ignore[assignment]
        target_temperature = property(_read_target_temperature)  # type: ignore[assignment]

    @property
    def hvac_mode(self) -> HVACMode:  # type: ignore[reportIncompatibleVariableOverride]
        """Return HVAC mode mapped from API data, falling back to last command."""
        api_mode = _map_hvac_mode(_api_value(self.chery_data, "hvac_mode"))
        if api_mode is not None:
            return api_mode
        enabled = _api_value(self.chery_data, "hvac_enabled")
        if enabled is True:
            if self._hvac_mode in (HVACMode.HEAT, HVACMode.AUTO):
                return self._hvac_mode
            return HVACMode.AUTO
        if enabled is False:
            if self._hvac_mode in (HVACMode.HEAT, HVACMode.AUTO):
                return self._hvac_mode
            return HVACMode.OFF
        return self._hvac_mode or HVACMode.OFF

    @property
    def available(self) -> bool:  # type: ignore[reportIncompatibleVariableOverride]
        """Return if climate data is available."""
        return self.coordinator.data is not None and super().available

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set HVAC target temperature using the PIN from the service call."""
        pin = resolve_pin(self._entry, kwargs)
        temperature = float(kwargs[ATTR_TEMPERATURE])
        await self._send_climate_command(pin, temperature=temperature, enabled=True)
        self._target_temperature = temperature
        if self.hvac_mode == HVACMode.OFF:
            self._hvac_mode = HVACMode.AUTO
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on vehicle HVAC using the PIN from the service call."""
        pin = resolve_pin(self._entry, kwargs)
        temperature = self._read_target_temperature() or DEFAULT_TARGET_TEMPERATURE
        await self._send_climate_command(pin, enabled=True, temperature=temperature)
        self._target_temperature = temperature
        self._hvac_mode = HVACMode.AUTO
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off vehicle HVAC using the PIN from the service call."""
        pin = resolve_pin(self._entry, kwargs)
        await self._send_climate_command(
            pin,
            enabled=False,
            temperature=self._read_target_temperature() or DEFAULT_TARGET_TEMPERATURE,
        )
        self._hvac_mode = HVACMode.OFF
        self.async_write_ha_state()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode, **kwargs: Any) -> None:
        """Set HVAC mode using the PIN from the service call."""
        pin = resolve_pin(self._entry, kwargs)
        if hvac_mode == HVACMode.OFF:
            await self._send_climate_command(
                pin,
                enabled=False,
                hvac_mode=hvac_mode.value,
                temperature=self._read_target_temperature() or DEFAULT_TARGET_TEMPERATURE,
            )
        elif hvac_mode in (HVACMode.HEAT, HVACMode.AUTO):
            temperature = self._read_target_temperature() or DEFAULT_TARGET_TEMPERATURE
            await self._send_climate_command(
                pin,
                enabled=True,
                hvac_mode=hvac_mode.value,
                temperature=temperature,
            )
            self._target_temperature = temperature
        else:
            raise HomeAssistantError(f"Unsupported HVAC mode: {hvac_mode}")
        self._hvac_mode = hvac_mode
        self.async_write_ha_state()

    async def _send_climate_command(self, pin: str, **data: Any) -> None:
        """Call the Chery Europe command service without storing the PIN."""
        if not self.chery_data.vin:
            raise HomeAssistantError("Vehicle is unavailable")

        await self.hass.services.async_call(
            DOMAIN,
            SERVICE_SEND_COMMAND,
            {
                ATTR_COMMAND_ID: CLIMATE_COMMAND_ID,
                ATTR_PIN: pin,
                # airControl "times": runtime picked on the duration select.
                "duration": getattr(self.coordinator, "hvac_duration", None)
                or DEFAULT_AIR_DURATION,
                **data,
            },
            blocking=True,
        )


def _api_value(data: Any, key: str) -> Any:
    """Return optional future API fields without requiring data model support yet."""
    return getattr(data, key, None)


def _map_hvac_mode(value: Any) -> HVACMode | None:
    """Map API HVAC values to Home Assistant modes."""
    if value is None:
        return None
    if isinstance(value, HVACMode):
        return value
    normalized = str(value).strip().lower()
    if normalized in {"off", "false", "0", "disabled"}:
        return HVACMode.OFF
    if normalized in {"heat", "heating"}:
        return HVACMode.HEAT
    if normalized in {"auto", "on", "true", "1", "enabled"}:
        return HVACMode.AUTO
    return None


def _initial_hvac_mode(data: Any) -> HVACMode:
    """Derive the initial HVAC mode from normalized vehicle data."""
    api_mode = _map_hvac_mode(_api_value(data, "hvac_mode"))
    if api_mode is not None:
        return api_mode
    if _api_value(data, "hvac_enabled") is True:
        return HVACMode.AUTO
    return HVACMode.OFF
