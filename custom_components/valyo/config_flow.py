"""Configuration : e-mail et mot de passe de l'espace client Valyo, saisis par l'utilisateur."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from veolia_api.exceptions import (
    VeoliaAPIChallengeError,
    VeoliaAPIConnectionError,
    VeoliaAPIError,
    VeoliaAPIInvalidCredentialsError,
)

from .api import nouveau_client
from .const import DOMAIN, LOGGER

SCHEMA = vol.Schema({
    vol.Required(CONF_USERNAME): TextSelector(TextSelectorConfig(type=TextSelectorType.EMAIL, autocomplete="username")),
    vol.Required(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD, autocomplete="current-password")),
})


class ValyoConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _tester(self, email: str, mdp: str) -> tuple[dict[str, str], str | None]:
        api = nouveau_client(email, mdp, async_get_clientsession(self.hass))
        try:
            if not await api.login():
                return {"base": "compte_incomplet"}, None
        except VeoliaAPIInvalidCredentialsError:
            return {"base": "invalid_auth"}, None
        except VeoliaAPIChallengeError:
            return {"base": "challenge"}, None
        except VeoliaAPIConnectionError:
            return {"base": "cannot_connect"}, None
        except VeoliaAPIError as err:
            LOGGER.warning("Valyo : échec de connexion : %s", err)
            return {"base": "unknown"}, None
        return {}, api.account_data.numero_compteur or api.account_data.id_abonnement

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, compteur = await self._tester(user_input[CONF_USERNAME], user_input[CONF_PASSWORD])
            if not errors:
                await self.async_set_unique_id(str(compteur))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=f"Valyo – compteur {compteur}", data=user_input)
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            errors, _ = await self._tester(entry.data[CONF_USERNAME], user_input[CONF_PASSWORD])
            if not errors:
                return self.async_update_reload_and_abort(entry, data={**entry.data, **user_input})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}),
            errors=errors,
        )
