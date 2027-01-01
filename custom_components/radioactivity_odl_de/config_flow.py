"""Config flow for the Radioactivity ODL DE integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult
from homeassistant.helpers import selector

from .const import (
    CONF_FILTER_MODE,
    CONF_FILTER_VALUE,
    DOMAIN,
    FILTER_MODE_ALL,
    FILTER_MODE_NAME,
    FILTER_MODE_PLZ_PREFIX,
)

FILTER_MODE_OPTIONS = [
    {"value": FILTER_MODE_ALL, "label": "All stations in Germany"},
    {"value": FILTER_MODE_PLZ_PREFIX, "label": "Stations by postal code prefix"},
    {"value": FILTER_MODE_NAME, "label": "Stations by name"},
]


class RadioactivityOdlDeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow for Radioactivity ODL DE."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial setup step."""
        # Only one config entry: the API layer is fetched as a whole and
        # filtered client-side, so multiple entries would duplicate traffic.
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            mode = user_input[CONF_FILTER_MODE]
            return self.async_create_entry(
                title="Radioactivity ODL DE",
                data={
                    CONF_FILTER_MODE: mode,
                    CONF_FILTER_VALUE: str(user_input.get(CONF_FILTER_VALUE) or ""),
                },
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_FILTER_MODE, default=FILTER_MODE_ALL): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=FILTER_MODE_OPTIONS,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(CONF_FILTER_VALUE): selector.TextSelector(),
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema)