"""Configure a verified HTTPS endpoint."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from homeassistant.util import slugify

from . import DOMAIN
from .api import Client, ApiError, Unauthorized, base_url


class MindwtrFlow(config_entries.ConfigFlow, domain=DOMAIN):
    async def async_step_user(self, user_input=None):
        return await self._form("user", user_input)

    def _duplicate_name(self, name, current=None):
        return not slugify(name) or any(
            e.entry_id != current and slugify(e.title) == slugify(name)
            for e in self._async_current_entries()
        )

    async def async_step_reconfigure(self, user_input=None):
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input:
            name = user_input["name"].strip()
            if not self._duplicate_name(name, entry.entry_id):
                return self.async_update_reload_and_abort(entry, title=name)
            errors["name"] = "invalid_name"
        return self.async_show_form(
            step_id="reconfigure", errors=errors,
            data_schema=vol.Schema({vol.Required("name", default=entry.title): str}),
        )

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self._form("reauth_confirm", user_input)

    async def _form(self, step, data):
        errors = {}
        entry = self._get_reauth_entry() if step == "reauth_confirm" else None
        if data and not entry and self._duplicate_name(data["name"].strip()):
            errors["name"] = "invalid_name"
        elif data:
            try:
                url = entry.data["url"] if entry else base_url(data["url"])
                token = data["token"].strip()
                if not token or any(c.isspace() for c in token):
                    raise Unauthorized
                await Client(async_get_clientsession(self.hass), url, token).tasks()
            except ValueError:
                errors["base"] = "invalid_url"
            except Unauthorized:
                errors["base"] = "invalid_auth"
            except ApiError:
                errors["base"] = "cannot_connect"
            else:
                values = {"url": url, "token": token}
                if entry:
                    return self.async_update_reload_and_abort(entry, data_updates=values)
                if any(e.data == values for e in self._async_current_entries()):
                    return self.async_abort(reason="already_configured")
                return self.async_create_entry(title=data["name"].strip(), data=values)
        schema = {} if entry else {vol.Required("name"): str, vol.Required("url"): str}
        schema[vol.Required("token")] = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
        return self.async_show_form(step_id=step, data_schema=vol.Schema(schema), errors=errors)
