from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import API_QUERY_LOCATION_PATH, API_REALTIME_PATH, DOMAIN, VERSION

TO_REDACT = {
    "access_token",
    "refresh_token",
    "password",
    "code",
    "pin",
    "vin",
    "vins",
    "latitude",
    "longitude",
    "account_id",
    "client_secret",
    "clientsecret",
    "login",
    "phone",
    "area_code",
    "areacode",
    "vehicle_nickname",
    "vehiclenickname",
    "messages",
    # A raw frame as text: seq carries the VIN and a 1301 push the coordinates.
    "mqtt_last_payload",
    "text",
    "content",
}
REDACTED = "***REDACTED***"


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a config entry with sensitive data redacted."""
    registry = er.async_get(hass)
    entity_entries = er.async_entries_for_config_entry(registry, entry.entry_id)
    coordinator = getattr(entry, "runtime_data", None)

    return _redact(
        {
            "integration_version": VERSION,
            "ha_version": HA_VERSION,
            "entry_id": entry.entry_id,
            "domain": DOMAIN,
            "config_entry_data": dict(entry.data),
            "entity_count": len(entity_entries),
            "entity_ids": [entity.entity_id for entity in entity_entries],
            "last_update_success": getattr(coordinator, "last_update_success", None),
            "last_update": str(getattr(coordinator, "last_update_success_time", None)),
            "data": getattr(coordinator, "data", None),
            "position": _position_reports(coordinator),
        }
    )


def _position_reports(runtime: Any) -> list[dict[str, Any]]:
    """Describe where each vehicle's position comes from, without coordinates."""
    reports = []
    for item in getattr(runtime, "coordinators", None) or []:
        vin = getattr(item.data, "vin", None)
        replies = getattr(item.api, "query_replies", {})
        reports.append(
            {
                "position_source": getattr(item.data, "position_source", None),
                "status_reply": replies.get((vin, API_REALTIME_PATH)),
                "location_reply": replies.get((vin, API_QUERY_LOCATION_PATH)),
                "locate_push": item.last_locate_reply,
            }
        )
    return reports


def _redact(value: Any) -> Any:
    """Recursively redact sensitive diagnostic values."""
    if isinstance(value, dict):
        return {
            key: REDACTED if str(key).lower() in TO_REDACT else _redact(item)
            for key, item in value.items()
        }
    if hasattr(value, "__dataclass_fields__"):
        return _redact(value.__dict__)
    if isinstance(value, list | tuple):
        return [_redact(item) for item in value]
    return value
