"""Intégration dans un vrai cœur Home Assistant, avec une API AbuseIPDB simulée."""
from unittest.mock import AsyncMock, Mock, patch

import custom_components.abuseipdb_radar  # noqa: F401  (avant le cœur de test)
import pytest
from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.core import Context
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError, Unauthorized
from pytest_homeassistant_custom_component.common import MockConfigEntry

URL = "https://api.abuseipdb.com/api/v2/check"
DATA = {"api_key": "cle-test", "daily": 2}
LOGIN = "Login attempt or request with invalid authentication from x ({}). See the log for details."


@pytest.fixture(autouse=True)
def env(hass, enable_custom_integrations):
    hass.config.components.update({"http", "frontend"})
    hass.http = Mock(async_register_static_paths=AsyncMock())
    with patch("custom_components.abuseipdb_radar.add_extra_js_url") as add:
        yield add


@pytest.fixture(autouse=True)
def bans():
    target = "custom_components.abuseipdb_radar.coordinator.load_yaml"
    with patch(target, side_effect=FileNotFoundError) as load:
        yield load


def api(mock, score=100, status=200):
    mock.get(URL, status=status, json={"data": {
        "abuseConfidenceScore": score, "countryCode": "CN", "isp": "Exemple",
        "totalReports": 5, "isWhitelisted": None,
    }}, headers={"X-RateLimit-Remaining": "998", "X-RateLimit-Limit": "1000", "Retry-After": "60"})


async def setup(hass):
    entry = MockConfigEntry(domain="abuseipdb_radar", data=DATA)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def check(hass, ip, context=None, **kw):
    return await hass.services.async_call(
        "abuseipdb_radar", "check_ip", {"ip": ip, **kw}, blocking=True, return_response=True, context=context)


def ips(hass):
    """Adresses gardées pour les administrateurs, et absentes des états."""
    rows = hass.config_entries.async_entries("abuseipdb_radar")[0].runtime_data.data["ips"]
    states = str([(s.state, dict(s.attributes)) for s in hass.states.async_all()])
    assert not any(r["ip"] in states for r in rows)
    return {r["ip"]: r for r in rows}


async def login(hass, ip):
    persistent_notification.async_create(hass, LOGIN.format(ip), "t", "http-login")
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_manual_check(hass, aioclient_mock, env):
    api(aioclient_mock)
    entry = await setup(hass)
    assert aioclient_mock.call_count == 0  # rien n'est envoyé au démarrage
    assert (await check(hass, "8.8.8.8"))["cat"] == "malveillante"
    await hass.async_block_till_done()
    state = hass.states.get("sensor.abuseipdb_radar_adresses")  # attendu par la carte
    assert state.state == "1" and ips(hass)["8.8.8.8"]["pays"] == "CN"
    assert hass.states.get("sensor.abuseipdb_radar_quota_restant").state == "998"
    _, _, _, headers = aioclient_mock.mock_calls[0]
    assert headers["Key"] == "cle-test"
    env.assert_called_once()
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_cache_and_refresh(hass, aioclient_mock):
    api(aioclient_mock)
    await setup(hass)
    await check(hass, "8.8.8.8")
    await check(hass, "8.8.8.8")
    assert aioclient_mock.call_count == 1
    await check(hass, "8.8.8.8", refresh=True)
    assert aioclient_mock.call_count == 2


async def test_private_never_sent(hass, aioclient_mock):
    api(aioclient_mock)
    await setup(hass)
    for ip in ("192.168.1.2", "fe80::1", "exemple.fr"):
        with pytest.raises(ServiceValidationError):
            await check(hass, ip)
    await login(hass, "192.168.1.2")
    assert aioclient_mock.call_count == 0


async def test_failed_login_and_daily_limit(hass, aioclient_mock):
    api(aioclient_mock, score=30)
    await setup(hass)
    for ip in ("8.8.8.8", "8.8.8.8", "8.8.4.4", "9.9.9.9"):
        await login(hass, ip)
    assert aioclient_mock.call_count == 2  # plafond de 2, doublon non renvoyé
    rows = ips(hass)
    assert rows["8.8.8.8"]["tentatives"] == 2 and rows["8.8.8.8"]["cat"] == "suspecte"
    assert rows["9.9.9.9"]["cat"] == "non_verifiee"


async def test_banned_file(hass, aioclient_mock, bans):
    api(aioclient_mock)
    bans.side_effect = None
    bans.return_value = {
        "8.8.8.8": {"banned_at": "2020-01-01T00:00:00+00:00"},
        "192.168.1.2": {"banned_at": "2026-11-01T00:00:00+00:00"},
    }
    entry = await setup(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert aioclient_mock.call_count == 1  # l'adresse locale n'est pas envoyée
    rows = ips(hass)
    assert rows["8.8.8.8"]["banni"] and rows["8.8.8.8"]["cat"] == "malveillante"
    assert rows["192.168.1.2"]["locale"] and rows["192.168.1.2"]["cat"] == "non_verifiee"
    assert hass.states.get("sensor.abuseipdb_radar_ip_bannies_par_ha").state == "2"

    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert aioclient_mock.call_count == 1  # verdict encore valable

    bans.side_effect = OSError  # fichier illisible : dernière lecture conservée
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("sensor.abuseipdb_radar_ip_bannies_par_ha").state == "2"

    bans.side_effect = FileNotFoundError  # bannissements retirés
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("sensor.abuseipdb_radar_adresses").state == "0"


async def test_banned_file_daily_limit(hass, aioclient_mock, bans):
    api(aioclient_mock)
    bans.side_effect = None
    bans.return_value = {f"8.8.8.{i}": None for i in range(1, 6)}
    await setup(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert aioclient_mock.call_count == 2


async def test_quota_pauses(hass, aioclient_mock):
    api(aioclient_mock, status=429)
    await setup(hass)
    for _ in range(2):
        with pytest.raises(HomeAssistantError):
            await check(hass, "8.8.8.8")
    assert aioclient_mock.call_count == 1  # plus aucun appel pendant la pause


async def test_bad_key_starts_reauth(hass, aioclient_mock):
    api(aioclient_mock, status=401)
    await setup(hass)
    with pytest.raises(HomeAssistantError):
        await check(hass, "8.8.8.8")
    await hass.async_block_till_done()
    assert [f["context"]["source"] for f in hass.config_entries.flow.async_progress()] == ["reauth"]


async def test_saved_and_removed(hass, aioclient_mock, hass_storage):
    api(aioclient_mock)
    entry = await setup(hass)
    await check(hass, "8.8.8.8")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.abuseipdb_radar_adresses").state == "1"
    assert "cle-test" not in str(hass_storage[f"abuseipdb_radar.{entry.entry_id}"])
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert f"abuseipdb_radar.{entry.entry_id}" not in hass_storage


@pytest.mark.parametrize(("status", "expected"), [(401, "invalid_auth"), (500, "cannot_connect")])
async def test_flow_errors(hass, aioclient_mock, status, expected):
    api(aioclient_mock, status=status)
    flow = await hass.config_entries.flow.async_init("abuseipdb_radar", context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], dict(DATA))
    assert result["errors"] == {"base": expected}


async def test_reconfigure(hass, aioclient_mock):
    api(aioclient_mock)
    entry = await setup(hass)
    flow = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"daily": 0})
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert dict(entry.data) == {"api_key": "cle-test", "daily": 0}  # clé conservée
    assert aioclient_mock.call_count == 0
    await login(hass, "8.8.8.8")
    assert aioclient_mock.call_count == 0  # 0 désactive les envois automatiques

    flow = await entry.start_reconfigure_flow(hass)
    await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"api_key": " nouvelle ", "daily": 5})
    await hass.async_block_till_done()
    assert dict(entry.data) == {"api_key": "nouvelle", "daily": 5}


async def test_reconfigure_bad_key(hass, aioclient_mock):
    api(aioclient_mock, status=401)
    entry = await setup(hass)
    flow = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"api_key": "fausse", "daily": 5})
    assert result["errors"] == {"base": "invalid_auth"}
    assert dict(entry.data) == DATA


async def test_flow_ok(hass, aioclient_mock):
    api(aioclient_mock)
    flow = await hass.config_entries.flow.async_init("abuseipdb_radar", context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], dict(DATA))
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert result["result"].state is ConfigEntryState.LOADED


async def test_admin_only(hass, aioclient_mock, hass_admin_user, hass_read_only_user):
    api(aioclient_mock)
    await setup(hass)
    with pytest.raises(Unauthorized):
        await check(hass, "8.8.8.8", Context(user_id=hass_read_only_user.id))
    assert aioclient_mock.call_count == 0
    assert (await check(hass, "8.8.8.8", Context(user_id=hass_admin_user.id)))["score"] == 100


async def test_list_admin_only(hass, aioclient_mock, hass_admin_user):
    api(aioclient_mock)
    entry = await setup(hass)
    await login(hass, "8.8.8.8")
    handler, schema = hass.data["websocket_api"]["abuseipdb_radar/ips"]
    connection = Mock(user=hass_admin_user)
    handler(hass, connection, {"id": 1, "type": "abuseipdb_radar/ips"})
    (_, result), _ = connection.send_result.call_args
    assert [r["ip"] for r in result["ips"]] == ["8.8.8.8"]
    with pytest.raises(Unauthorized):
        handler(hass, Mock(user=Mock(is_admin=False)), {"id": 2, "type": "abuseipdb_radar/ips"})
    before = hass.states.get("sensor.abuseipdb_radar_adresses").attributes["maj"]
    await login(hass, "8.8.8.8")  # mêmes nombres : la carte est quand même prévenue
    assert hass.states.get("sensor.abuseipdb_radar_adresses").attributes["maj"] != before
    assert await hass.config_entries.async_unload(entry.entry_id)
    handler(hass, connection, {"id": 3, "type": "abuseipdb_radar/ips"})
    connection.send_error.assert_called_once()
