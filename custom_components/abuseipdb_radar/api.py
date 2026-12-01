"""Client AbuseIPDB : uniquement la vérification d'une adresse."""
from __future__ import annotations

import asyncio

import aiohttp

URL = "https://api.abuseipdb.com/api/v2/check"


class AbuseError(Exception):
    """Service injoignable ou réponse inattendue."""


class AbuseAuthError(AbuseError):
    """Clé refusée."""


class AbuseQuotaError(AbuseError):
    """Quota du jour atteint."""

    def __init__(self, retry_after: int) -> None:
        super().__init__("Quota AbuseIPDB du jour atteint")
        self.retry_after = retry_after


def _integer(text):
    return int(text) if text and text.isdigit() else None


class AbuseClient:
    def __init__(self, session, key: str) -> None:
        self._session = session
        self._key = key
        self.remaining: int | None = None
        self.limit: int | None = None

    async def check(self, address: str) -> dict:
        try:
            async with self._session.get(
                URL,
                params={"ipAddress": address, "maxAgeInDays": "90"},
                headers={"Key": self._key, "Accept": "application/json"},
                timeout=aiohttp.ClientTimeout(total=20),
                allow_redirects=False,
            ) as response:
                remaining = _integer(response.headers.get("X-RateLimit-Remaining"))
                limit = _integer(response.headers.get("X-RateLimit-Limit"))
                self.remaining = self.remaining if remaining is None else remaining
                self.limit = self.limit if limit is None else limit
                if response.status in (401, 403):
                    raise AbuseAuthError("Clé AbuseIPDB refusée")
                if response.status == 429:
                    self.remaining = 0
                    raise AbuseQuotaError(_integer(response.headers.get("Retry-After")) or 3600)
                if response.status != 200:
                    raise AbuseError(f"AbuseIPDB a répondu HTTP {response.status}")
                data = (await response.json(content_type=None) or {}).get("data")
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, AttributeError) as err:
            raise AbuseError(f"AbuseIPDB injoignable ({type(err).__name__})") from err
        if not isinstance(data, dict):
            raise AbuseError("Réponse AbuseIPDB inattendue")
        return data
