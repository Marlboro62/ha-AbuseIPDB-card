"""Configuration par l'interface."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import AbuseAuthError, AbuseClient, AbuseError, AbuseQuotaError
from .const import ACCOUNT_URL, CONF_DAILY, DEFAULT_DAILY, DOMAIN, TEST_IP

SECRET = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class RadarConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _check(self, key: str) -> dict:
        try:
            await AbuseClient(async_get_clientsession(self.hass), key).check(TEST_IP)
        except AbuseAuthError:
            return {"base": "invalid_auth"}
        except AbuseQuotaError:
            return {}  # clé reconnue, quota simplement épuisé
        except AbuseError:
            return {"base": "cannot_connect"}
        return {}

    async def async_step_user(self, user_input=None):
        errors = {}
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            user_input[CONF_API_KEY] = user_input[CONF_API_KEY].strip()
            errors = await self._check(user_input[CONF_API_KEY])
            if not errors:
                return self.async_create_entry(title="AbuseIPDB Radar", data=user_input)
        return self.async_show_form(
            step_id="user",
            errors=errors,
            description_placeholders={"url": ACCOUNT_URL},
            data_schema=vol.Schema({
                vol.Required(CONF_API_KEY): SECRET,
                vol.Required(
                    CONF_DAILY, default=(user_input or {}).get(CONF_DAILY, DEFAULT_DAILY)
                ): vol.All(vol.Coerce(int), vol.Range(min=0, max=1000)),
            }),
        )

    async def async_step_reconfigure(self, user_input=None):
        """Plafond et clé ; une clé laissée vide est conservée."""
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input is not None:
            key = user_input.get(CONF_API_KEY, "").strip()
            updates = {CONF_DAILY: user_input[CONF_DAILY]}
            if key:
                updates[CONF_API_KEY] = key
                errors = await self._check(key)
            if not errors:
                return self.async_update_reload_and_abort(entry, data_updates=updates)
        known = user_input or entry.data
        return self.async_show_form(
            step_id="reconfigure",
            errors=errors,
            data_schema=vol.Schema({
                vol.Optional(CONF_API_KEY): SECRET,
                vol.Required(CONF_DAILY, default=known.get(CONF_DAILY, DEFAULT_DAILY)):
                    vol.All(vol.Coerce(int), vol.Range(min=0, max=1000)),
            }),
        )

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        errors = {}
        if user_input is not None:
            user_input[CONF_API_KEY] = user_input[CONF_API_KEY].strip()
            errors = await self._check(user_input[CONF_API_KEY])
            if not errors:
                return self.async_update_reload_and_abort(
                    self._get_reauth_entry(), data_updates=user_input
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            errors=errors,
            data_schema=vol.Schema({vol.Required(CONF_API_KEY): SECRET}),
        )
