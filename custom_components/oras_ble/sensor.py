"""Sensors for the Oras Bluetooth integration."""

from __future__ import annotations

from functools import partial

from homeassistant.components.bluetooth.passive_update_processor import (
    PassiveBluetoothDataProcessor,
    PassiveBluetoothDataUpdate,
    PassiveBluetoothEntityKey,
    PassiveBluetoothProcessorEntity,
)
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import OrasConfigEntry
from .const import CONF_SERIAL, DOMAIN
from .parser import OrasAdvertisement

BATTERY = SensorEntityDescription(
    key="battery",
    device_class=SensorDeviceClass.BATTERY,
    native_unit_of_measurement=PERCENTAGE,
    state_class=SensorStateClass.MEASUREMENT,
    entity_category=EntityCategory.DIAGNOSTIC,
)
SERIAL = SensorEntityDescription(
    key="serial_number",
    translation_key="serial_number",
    entity_category=EntityCategory.DIAGNOSTIC,
)


def _to_update(
    adv: OrasAdvertisement | None,
) -> PassiveBluetoothDataUpdate[str | int | None]:
    """Convert a decoded advertisement to sensor data."""
    if adv is None:
        return PassiveBluetoothDataUpdate()
    battery = PassiveBluetoothEntityKey(BATTERY.key, None)
    serial = PassiveBluetoothEntityKey(SERIAL.key, None)
    return PassiveBluetoothDataUpdate(
        entity_descriptions={battery: BATTERY, serial: SERIAL},
        entity_data={battery: adv.battery, serial: adv.serial},
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    processor = PassiveBluetoothDataProcessor(_to_update)
    entry.async_on_unload(
        processor.async_add_entities_listener(
            partial(OrasSensor, entry.data[CONF_SERIAL]), async_add_entities
        )
    )
    entry.async_on_unload(
        entry.runtime_data.async_register_processor(processor, SensorEntityDescription)
    )


class OrasSensor(
    PassiveBluetoothProcessorEntity[
        PassiveBluetoothDataProcessor[str | int | None, OrasAdvertisement | None]
    ],
    SensorEntity,
):
    """A value broadcast by the tap."""

    _attr_has_entity_name = True

    def __init__(
        self,
        serial: str,
        processor: PassiveBluetoothDataProcessor[
            str | int | None, OrasAdvertisement | None
        ],
        entity_key: PassiveBluetoothEntityKey,
        description: SensorEntityDescription,
        context: object = None,
    ) -> None:
        """Identify the sensor by serial number, because the address can change."""
        super().__init__(processor, entity_key, description, context)
        self._attr_unique_id = f"{serial}-{entity_key.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            connections={(CONNECTION_BLUETOOTH, processor.coordinator.address)},
            manufacturer="Oras",
            name=f"Oras {serial}",
            serial_number=serial,
        )

    @property
    def native_value(self) -> str | int | None:
        """Return the latest value."""
        return self.processor.entity_data.get(self.entity_key)
