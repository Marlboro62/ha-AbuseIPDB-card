"""AbuseIPDB Radar."""
from __future__ import annotations

from pathlib import Path

import voluptuous as vol

from homeassistant.components import persistent_notification
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_API_KEY, Platform
from homeassistant.core import SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import AbuseClient, AbuseError
from .const import DOMAIN, VERSION
from .coordinator import RadarCoordinator
from .reputation import ip_from_notification

PLATFORMS = [Platform.SENSOR]
CARD_URL = f"/{DOMAIN}/abuseipdb-radar-card.js"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass, config) -> bool:
    path = Path(__file__).parent / "frontend" / "abuseipdb-radar-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(path), False)])
    add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")

    async def check_ip(call):
        loaded = [
            e for e in hass.config_entries.async_entries(DOMAIN)
            if e.state is ConfigEntryState.LOADED
        ]
        if not loaded:
            raise ServiceValidationError("AbuseIPDB Radar n'est pas prêt")
        try:
            return await loaded[0].runtime_data.async_check(
                call.data["ip"], "manuel", call.data["refresh"]
            )
        except ValueError as err:
            raise ServiceValidationError(
                "Adresse IP invalide ou non publique : rien n'a été envoyé"
            ) from err
        except AbuseError as err:
            raise HomeAssistantError(str(err)) from err

    hass.services.async_register(
        DOMAIN, "check_ip", check_ip,
        schema=vol.Schema({
            vol.Required("ip"): cv.string,
            vol.Optional("refresh", default=False): cv.boolean,
        }),
        supports_response=SupportsResponse.OPTIONAL,
    )
    return True


async def async_setup_entry(hass, entry) -> bool:
    client = AbuseClient(async_get_clientsession(hass), entry.data[CONF_API_KEY])
    coordinator = RadarCoordinator(hass, entry, client)
    await coordinator.async_load()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    @callback
    def on_notification(update_type, notifications) -> None:
        if update_type not in (
            persistent_notification.UpdateType.ADDED,
            persistent_notification.UpdateType.UPDATED,
        ):
            return
        for key in ("http-login", "ip-ban"):
            if key not in notifications:
                continue
            address = ip_from_notification(key, notifications[key]["message"])
            if key == "ip-ban":
                # Le fichier vient d'être complété par Home Assistant.
                entry.async_create_background_task(
                    hass, coordinator.async_request_refresh(), f"{DOMAIN} relecture"
                )
            elif address:
                entry.async_create_background_task(
                    hass, coordinator.async_auto(address), f"{DOMAIN} {address}"
                )

    entry.async_on_unload(
        persistent_notification.async_register_callback(hass, on_notification)
    )
    return True


async def async_unload_entry(hass, entry) -> bool:
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.async_save_now()
    return unloaded


async def async_remove_entry(hass, entry) -> None:
    """Efface les adresses mémorisées avec l'intégration."""
    await RadarCoordinator(hass, entry, None).async_remove_store()
