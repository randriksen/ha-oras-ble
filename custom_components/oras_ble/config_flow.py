"""Config flow for the Oras Bluetooth integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS

from .const import CONF_SERIAL, DOMAIN
from .parser import parse_advertisement


class OrasConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for an Oras tap."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._address = ""
        self._serial = ""
        self._found: dict[str, str] = {}

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle a tap found by Bluetooth discovery."""
        parsed = parse_advertisement(
            discovery_info.name, discovery_info.manufacturer_data
        )
        if parsed is None:
            return self.async_abort(reason="not_supported")
        await self.async_set_unique_id(parsed.serial)
        # A battery change can give the tap a new address. The serial stays the
        # same, so an existing entry just follows it to the new address.
        self._abort_if_unique_id_configured(
            updates={CONF_ADDRESS: discovery_info.address}
        )
        self._address = discovery_info.address
        self._serial = parsed.serial
        self.context["title_placeholders"] = {"name": self._title(parsed.serial)}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the user to confirm a discovered tap."""
        if user_input is not None:
            return self._create(self._address, self._serial)
        self._set_confirm_only()
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders={"name": self._title(self._serial)},
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick from the taps currently heard."""
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            serial = self._found[address]
            await self.async_set_unique_id(serial, raise_on_progress=False)
            self._abort_if_unique_id_configured(updates={CONF_ADDRESS: address})
            return self._create(address, serial)

        configured = self._async_current_ids()
        for info in async_discovered_service_info(self.hass, connectable=False):
            parsed = parse_advertisement(info.name, info.manufacturer_data)
            if parsed and parsed.serial not in configured:
                self._found[info.address] = parsed.serial
        if not self._found:
            return self.async_abort(reason="no_devices_found")
        choices = {
            address: f"{self._title(serial)} ({address})"
            for address, serial in self._found.items()
        }
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(choices)}),
        )

    @staticmethod
    def _title(serial: str) -> str:
        return f"Oras {serial}"

    def _create(self, address: str, serial: str) -> ConfigFlowResult:
        return self.async_create_entry(
            title=self._title(serial),
            data={CONF_ADDRESS: address, CONF_SERIAL: serial},
        )
