"""Constantes de l'intégration Valyo (eau potable, filiale de Veolia — portail valyo.monespace.eau.veolia.fr)."""

from datetime import timedelta
import logging

from homeassistant.util import slugify

DOMAIN = "valyo"
LOGGER = logging.getLogger(__package__)

# Portail Veolia délégué de Valyo : même backend que eau.veolia.fr, avec son propre identifiant d'application
# (valeur publique, présente dans le JavaScript du site Valyo : cognitoUserpoolValyoClientId). Ce n'est pas un secret.
PORTAL = "valyo.monespace.eau.veolia.fr"
COGNITO_CLIENT_ID = "r8eglfhksjhp6v1b0qehbb375"

SCAN_INTERVAL = timedelta(hours=6)
HISTORIQUE_JOURS = 45          # relevés journaliers relus à chaque mise à jour


def stat_id(compteur: str) -> str:
    """Statistique externe (tableau de bord Énergie → Eau) : une par compteur."""
    return f"{DOMAIN}:consommation_eau_{slugify(compteur)}"
