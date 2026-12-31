"""Fiches des adresses, mémoire et respect du quota."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import logging

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util
from homeassistant.util.yaml import load_yaml

from .api import AbuseAuthError, AbuseError, AbuseQuotaError
from .const import (
    BAN_RECHECK_HOURS,
    BANS_FILE,
    CONF_DAILY,
    DEFAULT_DAILY,
    DOMAIN,
    KEEP_DAYS,
    MAX_ROWS,
    MAX_SHOWN,
    RECHECK_HOURS,
)
from .reputation import category, parse_bans, public_ip, summary, verdict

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
        self._bans: dict[str, dict] = {}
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
        await self._read_bans()
        self._purge()
        if any(not ban["locale"] for ban in self._bans.values()):
            self.config_entry.async_create_background_task(
                self.hass, self._check_bans(), f"{DOMAIN} bannissements"
            )
        return self._view()

    async def _read_bans(self) -> None:
        """Lit ip_bans.yaml, sans jamais le modifier."""
        try:
            data = await self.hass.async_add_executor_job(
                load_yaml, self.hass.config.path(BANS_FILE)
            )
        except FileNotFoundError:
            data = {}
        except (HomeAssistantError, OSError) as err:
            _LOGGER.warning("%s illisible : %s", BANS_FILE, type(err).__name__)
            return  # on garde la dernière lecture valable
        self._bans = parse_bans(data)
        now = dt_util.utcnow().isoformat()
        for address, ban in self._bans.items():
            self._row(address, "ban", ban["date"] or now)

    def _row(self, address: str, source: str, seen: str) -> dict:
        return self._rows.setdefault(address, {
            "ip": address, "cat": category(None), "score": None, "pays": None,
            "source": source, "tentatives": 0, "verifie": None, "vu": seen,
        })

    def _view(self) -> dict:
        rows = [
            {**row, "banni": row["ip"] in self._bans,
             "banni_le": self._bans.get(row["ip"], {}).get("date"),
             "locale": self._bans.get(row["ip"], {}).get("locale", False)}
            for row in self._rows.values()
        ]
        return {
            **summary(rows, MAX_SHOWN),
            "bannies": len(self._bans),
            "quota": self.client.remaining,
            "quota_total": self.client.limit,
            "maj": dt_util.utcnow().isoformat(),
        }

    def _purge(self) -> None:
        """Garde les bannies tant qu'elles sont dans le fichier, les autres 7 jours."""
        oldest = (dt_util.utcnow() - timedelta(days=KEEP_DAYS)).isoformat()
        rows = [
            r for r in self._rows.values()
            if r["ip"] in self._bans or (r["vu"] >= oldest and r["source"] != "ban")
        ]
        rows.sort(key=lambda r: (r["ip"] in self._bans, r["vu"]), reverse=True)
        self._rows = {r["ip"]: r for r in rows[:MAX_ROWS]}

    def _auto_allowed(self) -> bool:
        """Plafond quotidien des vérifications automatiques."""
        today = dt_util.utcnow().date().isoformat()
        if self._auto["jour"] != today:
            self._auto = {"jour": today, "nombre": 0}
        return self._auto["nombre"] < self._daily

    def _publish(self) -> None:
        self._purge()
        self._store.async_delay_save(self._saved, 10)
        self.async_set_updated_data(self._view())

    async def async_check(self, text: str, source: str, refresh: bool = False) -> dict:
        """Vérifie une adresse ; ValueError si elle n'est pas publique."""
        address = public_ip(text)
        async with self._lock:
            now = dt_util.utcnow()
            row = self._row(address, source, now.isoformat())
            row["vu"] = now.isoformat()
            row["source"] = "connexion" if row["source"] == "connexion" else source
            if source == "connexion":
                row["tentatives"] += 1
            try:
                await self._verify(row, source == "connexion", RECHECK_HOURS, refresh)
            finally:
                self._publish()
            return dict(row)

    async def _verify(self, row, auto: bool, hours: int, refresh: bool = False) -> bool:
        """Interroge AbuseIPDB si besoin ; False si le plafond automatique est atteint."""
        now = dt_util.utcnow()
        checked = dt_util.parse_datetime(row["verifie"]) if row["verifie"] else None
        if checked and not refresh and now - checked < timedelta(hours=hours):
            return True
        if self._paused_until and now < self._paused_until:
            raise AbuseQuotaError(int((self._paused_until - now).total_seconds()))
        if auto:
            if not self._auto_allowed():
                return False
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
        return True

    async def _check_bans(self) -> None:
        """Vérifie les bannies publiques, les plus récentes d'abord."""
        async with self._lock:
            before = self._auto["nombre"], self._auto["jour"]
            rows = [
                r for r in self._rows.values()
                if r["ip"] in self._bans and not self._bans[r["ip"]]["locale"]
            ]
            rows.sort(key=lambda r: r["vu"], reverse=True)
            try:
                for row in rows:
                    if not await self._verify(row, True, BAN_RECHECK_HOURS):
                        break
            except AbuseError as err:
                _LOGGER.warning("Bannies non vérifiées : %s", err)
            if before != (self._auto["nombre"], self._auto["jour"]):
                self._publish()

    async def async_auto(self, address: str) -> None:
        try:
            await self.async_check(address, "connexion")
        except AbuseError as err:
            _LOGGER.warning("Adresse non vérifiée : %s", err)
