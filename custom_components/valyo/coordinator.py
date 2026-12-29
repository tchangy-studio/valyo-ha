"""Coordinateur : relève Valyo toutes les 6 h et alimente les statistiques (tableau de bord Énergie → Eau)."""

from __future__ import annotations

from datetime import datetime, time

from homeassistant.components.recorder.models import StatisticData, StatisticMeanType, StatisticMetaData
from homeassistant.components.recorder.statistics import async_add_external_statistics
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import VolumeConverter

from veolia_api.exceptions import (
    VeoliaAPIChallengeError,
    VeoliaAPIError,
    VeoliaAPIInvalidCredentialsError,
    VeoliaAPITokenError,
)

from .api import DonneesValyo, nouveau_client, recuperer
from .const import DOMAIN, LOGGER, SCAN_INTERVAL, stat_id

# L'index Valyo d'un jour J est celui du DÉBUT de journée (index J+1 = index J + conso J) :
# fin de journée = index + conso. La base = index au début du premier jour importé (fixée une fois).
BASE = "base_index_compteur_litres"
# Bases des versions précédentes, liées à l'ancienne statistique commune : les garder donnerait un faux pic
# au premier jour de la nouvelle statistique.
ANCIENNES_BASES = ("base_index_litres", "base_index_debut_litres")


class ValyoCoordinator(DataUpdateCoordinator[DonneesValyo]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, LOGGER, name=DOMAIN, update_interval=SCAN_INTERVAL, config_entry=entry)
        self.entry = entry
        self.api = nouveau_client(entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD],
                                  async_get_clientsession(hass))

    async def _async_update_data(self) -> DonneesValyo:
        try:
            donnees = await recuperer(self.api)
        except (VeoliaAPIInvalidCredentialsError, VeoliaAPITokenError) as err:
            raise ConfigEntryAuthFailed(f"Identifiants Valyo refusés : {err}") from err
        except VeoliaAPIChallengeError as err:
            raise UpdateFailed(f"Valyo demande une vérification (SMS) : {err}") from err
        except VeoliaAPIError as err:
            raise UpdateFailed(f"Erreur Valyo : {err}") from err
        self._importer_statistiques(donnees)
        return donnees

    def _importer_statistiques(self, donnees: DonneesValyo) -> None:
        """Une valeur par jour (minuit local) : state = litres du jour, sum = index de fin de journée − base (fixe)."""
        releves = [r for r in donnees.releves if r.index_litres is not None and r.litres is not None]
        if not releves:
            return
        base = self.entry.data.get(BASE)
        if base is None:
            base = releves[0].index_litres
            data = {k: v for k, v in self.entry.data.items() if k not in ANCIENNES_BASES}
            self.hass.config_entries.async_update_entry(self.entry, data={**data, BASE: base})
        compteur = self.entry.unique_id or self.entry.entry_id
        stats = []
        for r in releves:
            debut = datetime.combine(r.jour, time.min, tzinfo=dt_util.get_default_time_zone())
            stats.append(StatisticData(start=debut, state=r.litres, sum=r.index_litres + r.litres - base))
        meta = StatisticMetaData(
            mean_type=StatisticMeanType.NONE,
            has_sum=True,
            name=f"Valyo – consommation d'eau – compteur {compteur}",
            source=DOMAIN,
            statistic_id=stat_id(compteur),
            unit_class=VolumeConverter.UNIT_CLASS,
            unit_of_measurement=UnitOfVolume.LITERS,
        )
        async_add_external_statistics(self.hass, meta, stats)
        LOGGER.debug("Valyo : %s jours importés dans les statistiques", len(stats))
