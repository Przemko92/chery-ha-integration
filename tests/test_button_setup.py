"""Setup tests for the Chery Europe button platform."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

pytest.importorskip("homeassistant")

from custom_components.chery_europe.button import async_setup_entry
from custom_components.chery_europe.data import CheryData


def _entry(permissions):
    coordinator = Mock()
    coordinator.data = CheryData(vin="VIN123456")
    coordinator.api = SimpleNamespace(permissions=permissions)
    coordinator.permissions = {}
    coordinator._permissions_loaded = False
    coordinator.entity_slot = None
    coordinator.coordinators = None
    coordinator.last_update_success = True
    return SimpleNamespace(entry_id="entry-1", runtime_data=coordinator)


@pytest.mark.asyncio
async def test_setup_moves_the_quick_departure_button_to_the_switch_platform() -> None:
    """The 15-minute action is a switch now, so the button entry is removed."""
    added: list = []
    removed: list = []

    with patch(
        "custom_components.chery_europe.entity.er.async_entries_for_config_entry",
        return_value=[
            SimpleNamespace(
                domain="button",
                entity_id="button.entry-1_departure_in_15_min",
                unique_id="entry-1_departure_in_15_min",
            )
        ],
    ), patch(
        "custom_components.chery_europe.entity.er.async_get",
        return_value=SimpleNamespace(async_remove=removed.append),
    ):
        await async_setup_entry(
            Mock(), _entry({232: 0, 2321: 0}), lambda entities: added.extend(entities)
        )

    keys = {entity.entity_description.key for entity in added}
    assert "departure_in_15_min" not in keys
    assert removed == ["button.entry-1_departure_in_15_min"]
