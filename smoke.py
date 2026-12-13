"""Exercise the initial coordinator refresh and platform registration offline."""
import asyncio
import tempfile
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntryState
from custom_components.mindwtr import async_setup, async_setup_entry, async_unload_entry, todo


async def main():
    with tempfile.TemporaryDirectory() as root:
        hass = HomeAssistant(root)
        assert await async_setup(hass, {})
        assert hass.services.has_service("mindwtr", "set_status")
        hass.config_entries = Mock(async_forward_entry_setups=AsyncMock(),
                                   async_unload_platforms=AsyncMock(return_value=True))
        entry = Mock(title="Privat", state=ConfigEntryState.SETUP_IN_PROGRESS, entry_id="test", data={"url":"https://example.org","token":"demo"})
        with patch("custom_components.mindwtr.async_get_clientsession"), patch(
            "custom_components.mindwtr.api.Client.tasks",
            return_value={"a":{"id":"a","title":"Test"}}
        ):
            assert await async_setup_entry(hass, entry)
            entities = []
            await todo.async_setup_entry(hass, entry, entities.extend)
            assert entities[0].todo_items[0].summary == "Test"
            assert await async_unload_entry(hass, entry)
            print("Coordinator and entity OK")


asyncio.run(main())
