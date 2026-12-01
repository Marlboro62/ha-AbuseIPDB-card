"""Fiches des adresses, mémoire et respect du quota."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import logging

from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .api import AbuseAuthError, AbuseError, AbuseQuotaError
from .const import CONF_DAILY, DEFAULT_DAILY, DOMAIN, KEEP_DAYS, MAX_ROWS, MAX_SHOWN, RECHECK_HOURS
from .reputation import category, public_ip, summary, verdict

_LOGGER = logging.getLogger(__name__)


class RadarCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN,
            update_interval=timedelta(hours=1),
        )
        self.client = client
        self._daily = int(entry.data.get(CONF_DAILY, DEFAULT_DAILY))
        self._store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self._rows: dict[str, dict] = {}
        self._auto = {"jour": "", "nombre": 0}
        self._paused_until = None
        self._lock = asyncio.Lock()

    async def async_load(self) -> None:
        saved = await self._store.async_load() or {}
        self._rows = saved.get("rows", {})
        self._auto = saved.get("auto", self._auto)

    def _saved(self) -> dict:
        return {"rows": self._rows, "auto": self._auto}

    async def async_remove_store(self) -> None:
        await self._store.async_remove()

    async def async_save_now(self) -> None:
        await self._store.async_save(self._saved())

    async def _async_update_data(self):
        self._purge()
        return self._view()

    def _view(self) -> dict:
        return {
            **summary(list(self._rows.values()), MAX_SHOWN),
            "quota": self.client.remaining,
            "quota_total": self.client.limit,
        }

    def _purge(self) -> None:
        oldest = (dt_util.utcnow() - timedelta(days=KEEP_DAYS)).isoformat()
        rows = [r for r in self._rows.values() if r["vu"] >= oldest]
        rows.sort(key=lambda r: r["vu"], reverse=True)
        self._rows = {r["ip"]: r for r in rows[:MAX_ROWS]}

    def _auto_allowed(self) -> bool:
        """Plafond quotidien des vérifications automatiques."""
        today = dt_util.utcnow().date().isoformat()
        if self._auto["jour"] != today:
            self._auto = {"jour": today, "nombre": 0}
        return self._auto["nombre"] < self._daily

    async def async_check(self, text: str, source: str, refresh: bool = False) -> dict:
        """Vérifie une adresse ; ValueError si elle n'est pas publique."""
        address = public_ip(text)
        async with self._lock:
            now = dt_util.utcnow()
            row = self._rows.setdefault(address, {
                "ip": address, "cat": category(None), "score": None, "pays": None,
                "source": source, "tentatives": 0, "verifie": None, "vu": now.isoformat(),
            })
            row["vu"] = now.isoformat()
            if source == "connexion":
                row["source"] = source
                row["tentatives"] += 1
            try:
                await self._verify(row, source, refresh, now)
            finally:
                self._purge()
                self._store.async_delay_save(self._saved, 10)
                self.async_set_updated_data(self._view())
            return dict(row)

    async def _verify(self, row, source, refresh, now) -> None:
        checked = dt_util.parse_datetime(row["verifie"]) if row["verifie"] else None
        if checked and not refresh and now - checked < timedelta(hours=RECHECK_HOURS):
            return
        if self._paused_until and now < self._paused_until:
            raise AbuseQuotaError(int((self._paused_until - now).total_seconds()))
        if source == "connexion":
            if not self._auto_allowed():
                return
            self._auto["nombre"] += 1
        try:
            data = await self.client.check(row["ip"])
        except AbuseQuotaError as err:
            self._paused_until = now + timedelta(seconds=err.retry_after)
            raise
        except AbuseAuthError:
            self.config_entry.async_start_reauth(self.hass)
            raise
        row.update(verdict(data))
        row["verifie"] = now.isoformat()

    async def async_auto(self, address: str) -> None:
        try:
            await self.async_check(address, "connexion")
        except AbuseError as err:
            _LOGGER.warning("Adresse non vérifiée : %s", err)
