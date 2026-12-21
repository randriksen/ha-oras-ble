"""The Oras Bluetooth integration."""

from __future__ import annotations

import logging

from homeassistant.components.bluetooth import (
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
)
from homeassistant.components.bluetooth.passive_update_processor import (
    PassiveBluetoothProcessorCoordinator,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant

from .parser import OrasAdvertisement, parse_advertisement

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR]

type OrasCoordinator = PassiveBluetoothProcessorCoordinator[OrasAdvertisement | None]
type OrasConfigEntry = ConfigEntry[OrasCoordinator]


def _update(service_info: BluetoothServiceInfoBleak) -> OrasAdvertisement | None:
    """Decode one advertisement."""
    return parse_advertisement(service_info.name, service_info.manufacturer_data)


async def async_setup_entry(hass: HomeAssistant, entry: OrasConfigEntry) -> bool:
    """Set up an Oras tap from a config entry."""
    # To add hourly readings over a connection later, replace this class with
    # ActiveBluetoothProcessorCoordinator and give it needs_poll/poll methods.
    coordinator: OrasCoordinator = PassiveBluetoothProcessorCoordinator(
        hass,
        _LOGGER,
        address=entry.data[CONF_ADDRESS],
        mode=BluetoothScanningMode.PASSIVE,
        update_method=_update,
        connectable=False,
    )
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # Start only after the platforms have subscribed.
    entry.async_on_unload(coordinator.async_start())
    return True


async def async_unload_entry(hass: HomeAssistant, entry: OrasConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
