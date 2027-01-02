"""Config flow for the Radioactivity ODL DE integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import selector

from .api import OdlInfoApiClient, OdlInfoApiError
from .const import (
    CONF_FILTER_MODE,
    CONF_FILTER_VALUE,
    DOMAIN,
    FILTER_MODE_ALL,
    FILTER_MODE_NAME,
    FILTER_MODES,
)
from .coordinator import apply_filter

USER_SCHEMA = vol.Schema(
    {
        vol.Required(
            CONF_FILTER_MODE, default=FILTER_MODE_NAME
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=FILTER_MODES,
                mode=selector.SelectSelectorMode.DROPDOWN,
                translation_key=CONF_FILTER_MODE,
            )
        ),
        vol.Optional(CONF_FILTER_VALUE): selector.TextSelector(),
    }
)


class RadioactivityOdlDeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow for Radioactivity ODL DE."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial setup step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            mode = user_input[CONF_FILTER_MODE]
            value = user_input.get(CONF_FILTER_VALUE, "").strip()
            errors = await self._async_validate_filter(mode, value)
            if not errors:
                return self.async_create_entry(
                    title="Radioactivity ODL DE",
                    data={CONF_FILTER_MODE: mode, CONF_FILTER_VALUE: value},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def _async_validate_filter(self, mode: str, value: str) -> dict[str, str]:
        """Return form errors unless the filter selects at least one station."""
        if mode != FILTER_MODE_ALL and not value:
            return {CONF_FILTER_VALUE: "filter_value_required"}
        try:
            measurements = await OdlInfoApiClient(
                self.hass
            ).async_get_latest_measurements()
        except OdlInfoApiError:
            return {"base": "cannot_connect"}
        if not apply_filter(measurements, mode, value):
            return {CONF_FILTER_VALUE: "no_stations_found"}
        return {}
