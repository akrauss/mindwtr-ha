"""Mindwtr integration."""
from datetime import timedelta
import logging
from homeassistant.helpers.service import async_register_platform_entity_service
import voluptuous as vol

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Client, ApiError, Unauthorized

DOMAIN = "mindwtr"


LISTS = {
    "open": "Offen", "inbox": "Eingang", "next": "Nächstes",
    "waiting": "Abwarten", "someday": "Irgendwann",
    "reference": "Referenz", "done": "Erledigt",
}


async def async_setup(hass, config):
    async_register_platform_entity_service(
        hass, DOMAIN, "set_status", entity_domain="todo",
        schema={vol.Required("uid"): str, vol.Required("status"): vol.In(set(LISTS) - {"open"})},
        func="async_set_status",
    )
    return True


class Coordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, logging.getLogger(__name__), name=DOMAIN,
                         config_entry=entry, update_interval=timedelta(seconds=60))
        self.client = Client(async_get_clientsession(hass), **entry.data)

    async def _async_update_data(self):
        try:
            return await self.client.tasks()
        except Unauthorized as err:
            raise ConfigEntryAuthFailed from err
        except ApiError as err:
            raise UpdateFailed(str(err)) from err


async def async_setup_entry(hass, entry):
    entry.runtime_data = coordinator = Coordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, ["todo"])
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, ["todo"])
