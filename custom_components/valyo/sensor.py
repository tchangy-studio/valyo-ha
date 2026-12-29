"""Capteurs Valyo : index du compteur, consommation du dernier jour relevé, consommation du mois, date du dernier relevé."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import DonneesValyo
from .const import DOMAIN
from .coordinator import ValyoCoordinator


@dataclass(frozen=True, kw_only=True)
class ValyoSensorDescription(SensorEntityDescription):
    valeur: Callable[[DonneesValyo], Any]
    attributs: Callable[[DonneesValyo], dict[str, Any]] | None = None


CAPTEURS = (
    ValyoSensorDescription(
        key="index_compteur", name="Index compteur", icon="mdi:counter",
        device_class=SensorDeviceClass.WATER, state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS, suggested_display_precision=3,
        valeur=lambda d: d.dernier.index_litres / 1000 if d.dernier else None,
        attributs=lambda d: {"date_releve": d.dernier.jour.isoformat() if d.dernier else None,
                             "fiabilite": d.dernier.fiabilite if d.dernier else None,
                             "numero_compteur": d.numero_compteur},
    ),
    ValyoSensorDescription(
        key="consommation_dernier_jour", name="Consommation dernier jour relevé", icon="mdi:water",
        device_class=SensorDeviceClass.WATER, native_unit_of_measurement=UnitOfVolume.LITERS,
        valeur=lambda d: d.dernier.litres if d.dernier else None,
        attributs=lambda d: {"jour": d.dernier.jour.isoformat() if d.dernier else None,
                             "7_derniers_jours_l": [r.litres for r in d.releves[-7:]]},
    ),
    ValyoSensorDescription(
        key="consommation_mois", name="Consommation du mois", icon="mdi:water-outline",
        device_class=SensorDeviceClass.WATER, native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        suggested_display_precision=3,
        valeur=lambda d: d.conso_mois(),
    ),
    ValyoSensorDescription(
        key="dernier_releve", name="Dernier relevé", icon="mdi:calendar-check",
        device_class=SensorDeviceClass.DATE,
        valeur=lambda d: d.dernier.jour if d.dernier else None,
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: ValyoCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(ValyoSensor(coordinator, desc) for desc in CAPTEURS)


class ValyoSensor(CoordinatorEntity[ValyoCoordinator], SensorEntity):
    _attr_has_entity_name = True
    entity_description: ValyoSensorDescription

    def __init__(self, coordinator: ValyoCoordinator, desc: ValyoSensorDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = desc
        uid = coordinator.entry.unique_id or coordinator.entry.entry_id
        self._attr_unique_id = f"{uid}_{desc.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, uid)}, name=f"Compteur d'eau Valyo {uid}", manufacturer="Valyo (Veolia)",
            model="Télérelève", configuration_url="https://valyo.monespace.eau.veolia.fr/consommation",
        )

    @property
    def native_value(self) -> Any:
        return self.entity_description.valeur(self.coordinator.data) if self.coordinator.data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        f = self.entity_description.attributs
        return f(self.coordinator.data) if f and self.coordinator.data else None
