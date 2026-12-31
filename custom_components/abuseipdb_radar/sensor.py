"""Capteurs."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

SENSORS = {
    "adresses": ("Adresses", "mdi:radar", lambda d: d["total"]),
    "malveillantes": ("Malveillantes", "mdi:skull", lambda d: d["categories"]["malveillante"]),
    "suspectes": ("Suspectes", "mdi:alert", lambda d: d["categories"]["suspecte"]),
    "bannies": ("IP bannies par HA", "mdi:shield-lock", lambda d: d["bannies"]),
    "quota": ("Quota restant", "mdi:counter", lambda d: d["quota"]),
}


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities(RadarSensor(entry, key) for key in SENSORS)


class RadarSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"maj", "categories"})

    def __init__(self, entry, key) -> None:
        super().__init__(entry.runtime_data)
        self._key = key
        self._attr_name, self._attr_icon, self._value = SENSORS[key]
        self._attr_native_unit_of_measurement = "vérifications" if key == "quota" else "IP"
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="AbuseIPDB Radar",
            manufacturer="AbuseIPDB", entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self):
        return self._value(self.coordinator.data)

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        if self._key == "adresses":
            # Lisible par tous les comptes : des nombres seulement, jamais les adresses.
            # « maj » prévient la carte que la liste a changé (commande abuseipdb_radar/ips).
            return {"categories": data["categories"], "bannies": data["bannies"],
                    "quota": data["quota"], "maj": data["maj"]}
        return None
