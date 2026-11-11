"""Tests de l'intégration Valyo, sans contacter Valyo (la librairie veolia-api est remplacée par un faux client)."""
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from veolia_api.exceptions import VeoliaAPIChallengeError, VeoliaAPIInvalidCredentialsError

from custom_components.valyo.api import DonneesValyo, analyser
from custom_components.valyo.const import PORTAL

IDENTIFIANTS = {"username": "test@example.com", "password": "mot-de-passe-de-test"}


def journalier(jours=3, debut=None, index=100_000):
    debut = debut or date.today() - timedelta(days=jours)
    lignes = []
    for k in range(jours):
        lignes.append({"date_releve": (debut + timedelta(days=k)).isoformat(), "consommation": {"litre": 150 + k},
                       "index": {"litre": index}, "fiabilite_index": "M"})
        index += 150 + k
    return lignes


def faux_client(echec=None, compteur="12345678"):
    client = SimpleNamespace()
    client.account_data = SimpleNamespace(id_abonnement=None, numero_compteur=compteur, adresse_de_branchement=None,
                                          mode_releve="TELERELEVE", dernier_index_releve=None, date_index_releve=None,
                                          daily_consumption=journalier())

    async def login():
        if echec:
            raise echec
        client.account_data.id_abonnement = "abo"
        return True
    client.login = login
    client.fetch_all_data = AsyncMock()
    return client


def test_analyser_et_conso_du_mois():
    l = analyser([{"date_releve": "2026-11-02T00:00:00Z", "consommation": {"m3": 0.2}, "index": {"m3": 101.5}},
                  {"date_releve": "2026-11-01", "consommation": {"litre": 150}, "index": {"litre": 101_350}},
                  {"date_releve": None}, {"date_releve": "pas une date"}])
    assert [r.jour for r in l] == [date(2026, 11, 1), date(2026, 11, 2)]   # triés, lignes illisibles ignorées
    assert l[1].litres == 200 and l[1].index_litres == 101_500   # m³ convertis en litres
    d = DonneesValyo(releves=l)
    assert d.dernier.jour == date(2026, 11, 2) and d.conso_mois() == pytest.approx(0.35)


def test_portail_valyo_declare():
    from veolia_api import VEOLIA_PORTALS
    assert PORTAL in VEOLIA_PORTALS


async def installer(hass: HomeAssistant, client):
    with patch("custom_components.valyo.config_flow.nouveau_client", return_value=client), \
         patch("custom_components.valyo.coordinator.nouveau_client", return_value=client):
        r = await hass.config_entries.flow.async_init("valyo", context={"source": config_entries.SOURCE_USER})
        r = await hass.config_entries.flow.async_configure(r["flow_id"], IDENTIFIANTS)
        await hass.async_block_till_done()
    return r


@pytest.mark.parametrize("echec, erreur", [(VeoliaAPIInvalidCredentialsError("non"), "invalid_auth"),
                                           (VeoliaAPIChallengeError("sms"), "challenge")])
async def test_erreurs_a_la_connexion(hass: HomeAssistant, echec, erreur):
    r = await installer(hass, faux_client(echec=echec))
    assert r["type"] == "form" and r["errors"] == {"base": erreur}


async def test_installation_capteurs_et_statistiques(hass: HomeAssistant):
    with patch("custom_components.valyo.coordinator.async_add_external_statistics") as stats:
        r = await installer(hass, faux_client())
    assert r["type"] == "create_entry" and r["title"] == "Valyo – compteur 12345678"
    entry = r["result"]
    assert entry.unique_id == "12345678"
    index = [s for s in hass.states.async_all("sensor") if s.entity_id.endswith("index_compteur")]
    assert index and float(index[0].state) == pytest.approx(100.301)   # 100 000 + 150 + 151 litres
    # statistiques pour le tableau de bord Énergie : une valeur par jour, somme à partir d'une base fixe
    meta, lignes = stats.call_args[0][1], stats.call_args[0][2]
    assert meta["statistic_id"] == "valyo:consommation_eau"
    assert [l["state"] for l in lignes] == [150, 151, 152] and lignes[-1]["sum"] == 150 + 151 + 152
    assert entry.data["base_index_debut_litres"] == 100_000


def test_traductions_sans_balise():
    """Home Assistant lit les textes comme des messages ICU : un « < » y provoque « Translation error »."""
    import glob
    import os
    for f in glob.glob(os.path.join(os.path.dirname(__file__), "..", "custom_components", "valyo", "**", "*.json"), recursive=True):
        assert "<" not in open(f, encoding="utf-8").read(), f
