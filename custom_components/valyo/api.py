"""Accès à l'espace client Valyo via la librairie veolia-api (fork foXaCe), en ajoutant le portail Valyo."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from veolia_api import VEOLIA_PORTAL_CLIENTS, VEOLIA_PORTALS, VeoliaAPI, VeoliaPortal

from .const import COGNITO_CLIENT_ID, HISTORIQUE_JOURS, PORTAL

# Enregistre Valyo comme portail connu (backend par défaut de la librairie, le même que eau.veolia.fr).
VEOLIA_PORTALS.setdefault(PORTAL, VeoliaPortal(client_id=COGNITO_CLIENT_ID))
VEOLIA_PORTAL_CLIENTS.setdefault(PORTAL, COGNITO_CLIENT_ID)


def nouveau_client(email: str, mot_de_passe: str, session) -> VeoliaAPI:
    return VeoliaAPI(email, mot_de_passe, session=session, portal_url=PORTAL)


@dataclass
class Releve:
    jour: date
    litres: int | None          # consommation du jour
    index_litres: int | None    # index du compteur ce jour-là (début de journée)
    fiabilite: str | None


@dataclass
class DonneesValyo:
    releves: list[Releve] = field(default_factory=list)
    numero_compteur: str | None = None
    adresse: str | None = None
    mode_releve: str | None = None
    dernier_index_facture_m3: float | None = None
    date_index_facture: str | None = None

    @property
    def dernier(self) -> Releve | None:
        ok = [r for r in self.releves if r.index_litres is not None]
        return ok[-1] if ok else None

    def conso_mois(self, ref: date | None = None) -> float | None:
        ref = ref or (self.dernier.jour if self.dernier else date.today())
        mois = [r.litres for r in self.releves
                if r.jour.year == ref.year and r.jour.month == ref.month and r.litres is not None]
        return sum(mois) / 1000 if mois else None


def _jour(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
    except ValueError:
        try:
            return datetime.strptime(s[:10], "%Y-%m-%d").date()
        except ValueError:
            return None


def _num(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def analyser(journalier: list[dict[str, Any]]) -> list[Releve]:
    """Relevés « journalières » : {date_releve, consommation:{litre,m3}, index:{litre,m3}, fiabilite_index}."""
    par_jour: dict[date, Releve] = {}
    for rec in journalier or []:
        j = _jour(rec.get("date_releve"))
        if not j:
            continue
        conso = rec.get("consommation") or {}
        idx = rec.get("index") or {}
        litres = _num(conso.get("litre"))
        if litres is None and _num(conso.get("m3")) is not None:
            litres = _num(conso.get("m3")) * 1000
        index_l = _num(idx.get("litre"))
        if index_l is None and _num(idx.get("m3")) is not None:
            index_l = _num(idx.get("m3")) * 1000
        par_jour[j] = Releve(j, int(round(litres)) if litres is not None else None,
                             int(round(index_l)) if index_l is not None else None,
                             rec.get("fiabilite_index"))
    return [par_jour[k] for k in sorted(par_jour)]


async def recuperer(api: VeoliaAPI) -> DonneesValyo:
    if not api.account_data.id_abonnement:
        await api.login()
    fin = date.today()
    debut = fin - timedelta(days=HISTORIQUE_JOURS)
    await api.fetch_all_data(debut, fin)
    a = api.account_data
    return DonneesValyo(
        releves=analyser(a.daily_consumption or []),
        numero_compteur=a.numero_compteur,
        adresse=a.adresse_de_branchement,
        mode_releve=a.mode_releve,
        dernier_index_facture_m3=_num(a.dernier_index_releve),
        date_index_facture=a.date_index_releve,
    )
