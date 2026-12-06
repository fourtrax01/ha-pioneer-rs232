"""Config flow for the Pioneer RS-232 integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_DEVICE
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SerialPortSelector,
)

from .const import CONF_MODEL, DOMAIN, LOGGER
from .pioneer_avr import DEFAULT_MODEL, MODELS, PioneerReceiver


def _model_selector() -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=[
                SelectOptionDict(value=key, label=model.name)
                for key, model in MODELS.items()
            ]
        )
    )


async def _async_attempt_connect(port: str) -> str | None:
    """Try to open the receiver. Return an error key, or None on success."""
    receiver = PioneerReceiver(port)
    try:
        await receiver.connect()
    except (ValueError, ConnectionError, OSError, TimeoutError):
        return "cannot_connect"
    except Exception:  # noqa: BLE001
        LOGGER.exception("Unexpected exception")
        return "unknown"
    else:
        await receiver.disconnect()
        return None


class PioneerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Pioneer RS-232."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            self._async_abort_entries_match({CONF_DEVICE: user_input[CONF_DEVICE]})
            error = await _async_attempt_connect(user_input[CONF_DEVICE])
            if not error:
                model_key = user_input.get(CONF_MODEL, DEFAULT_MODEL)
                return self.async_create_entry(
                    title=MODELS[model_key].name,
                    data={
                        CONF_DEVICE: user_input[CONF_DEVICE],
                        CONF_MODEL: model_key,
                    },
                )
            errors["base"] = error

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(
                    {
                        vol.Required(CONF_DEVICE): SerialPortSelector(),
                        vol.Required(CONF_MODEL, default=DEFAULT_MODEL): _model_selector(),
                    }
                ),
                user_input or {},
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Let the receiver model be changed on an existing entry."""
        return PioneerOptionsFlow()


class PioneerOptionsFlow(OptionsFlow):
    """Options: receiver model."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick the receiver model."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        entry = self.config_entry
        current = entry.options.get(
            CONF_MODEL, entry.data.get(CONF_MODEL, DEFAULT_MODEL)
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {vol.Required(CONF_MODEL, default=current): _model_selector()}
            ),
        )
