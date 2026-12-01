"""Adresses, verdicts et messages (sans dépendance à Home Assistant)."""
from __future__ import annotations

from datetime import datetime, timezone
import ipaddress
import re

CATEGORIES = ("malveillante", "suspecte", "signalee", "aucun", "non_verifiee")

# Le nom d'hôte vient du DNS inverse, donc du visiteur : on ne lit que l'adresse
# placée par Home Assistant entre parenthèses, juste avant la phrase finale.
_LOGIN = re.compile(r"\(([0-9A-Fa-f.:]+)\)\. See the log for details\.\s*$")
_BAN = re.compile(r"^Too many login attempts from ([0-9A-Fa-f.:]+)\s*$")


def public_ip(text: str) -> str:
    """Adresse normalisée ; ValueError si elle est invalide ou non publique."""
    address = ipaddress.ip_address(str(text).strip())
    if address.version == 6 and address.ipv4_mapped:
        address = address.ipv4_mapped
    if not address.is_global or address.is_multicast:
        raise ValueError("adresse non publique")
    return str(address)


def parse_bans(data) -> dict[str, dict]:
    """Contenu de ip_bans.yaml : {adresse: {"date": ISO UTC ou None, "locale": bool}}."""
    bans: dict[str, dict] = {}
    for key, info in (data.items() if isinstance(data, dict) else ()):
        try:
            address = str(ipaddress.ip_address(str(key).strip()))
        except ValueError:
            continue
        try:
            address, local = public_ip(address), False
        except ValueError:
            local = True
        date = info.get("banned_at") if isinstance(info, dict) else None
        try:
            if isinstance(date, str):
                date = datetime.fromisoformat(date.replace("Z", "+00:00"))
            if not isinstance(date, datetime):
                date = None
            elif date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)
        except ValueError:
            date = None
        bans[address] = {
            "date": date.astimezone(timezone.utc).isoformat() if date else None,
            "locale": local,
        }
    return bans


def ip_from_notification(notification_id: str, message: str) -> str | None:
    """Adresse publique citée par une notification d'échec de connexion."""
    pattern = {"http-login": _LOGIN, "ip-ban": _BAN}.get(notification_id)
    match = pattern.search(message or "") if pattern else None
    if not match:
        return None
    try:
        return public_ip(match.group(1))
    except ValueError:
        return None


def category(score) -> str:
    """Verdict d'après le score de confiance AbuseIPDB (0 à 100)."""
    if not isinstance(score, (int, float)):
        return "non_verifiee"
    if score >= 75:
        return "malveillante"
    if score >= 25:
        return "suspecte"
    return "signalee" if score > 0 else "aucun"


def _text(value, limit=120):
    return str(value)[:limit] if value else None


def verdict(data: dict) -> dict:
    """Partie d'une fiche qui provient d'AbuseIPDB."""
    score = data.get("abuseConfidenceScore")
    return {
        "cat": category(score),
        "score": score,
        "pays": _text(data.get("countryCode"), 2),
        "reseau": _text(data.get("isp")),
        "domaine": _text(data.get("domain")),
        "usage": _text(data.get("usageType")),
        "tor": bool(data.get("isTor")),
        "liste_blanche": bool(data.get("isWhitelisted")),
        "signalements": data.get("totalReports") or 0,
        "dernier_signalement": _text(data.get("lastReportedAt"), 40),
    }


def summary(rows: list, max_rows: int) -> dict:
    """Vue destinée aux capteurs et à la carte."""
    rows = sorted(rows, key=lambda r: r["vu"], reverse=True)
    return {
        "total": len(rows),
        "categories": {c: sum(r["cat"] == c for r in rows) for c in CATEGORIES},
        "ips": rows[:max_rows],
    }
