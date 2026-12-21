"""Run the integration in Home Assistant with simulated broadcasts."""

import time

from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from habluetooth import BluetoothServiceInfoBleak
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant import config_entries
from homeassistant.components.bluetooth import async_get_advertisement_callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.oras_ble.const import DOMAIN

SERIAL = "1234567890"
ADDRESS = "C0:00:00:00:00:01"
NEW_ADDRESS = "C0:00:00:00:00:02"


def broadcast(address=ADDRESS, battery=100):
    """Build one non-connectable broadcast, as a Shelly passes it on."""
    data = {0x0131: bytes([0, battery, 0]) + SERIAL.encode() + b"\x00    "}
    return BluetoothServiceInfoBleak(
        name="ORAS",
        address=address,
        rssi=-74,
        manufacturer_data=data,
        service_data={},
        service_uuids=[],
        source="AA:BB:CC:DD:EE:FF",
        device=BLEDevice(address, "ORAS", {}),
        advertisement=AdvertisementData("ORAS", data, {}, [], -127, -74, ()),
        connectable=False,
        time=time.monotonic(),
        tx_power=-127,
    )


async def send(hass, **kwargs):
    async_get_advertisement_callback(hass)(broadcast(**kwargs))
    await hass.async_block_till_done(wait_background_tasks=True)


def flows(hass):
    return hass.config_entries.flow.async_progress_by_handler(DOMAIN)


async def test_discovery_setup_and_updates(hass) -> None:
    assert await async_setup_component(hass, "bluetooth", {})
    await hass.async_block_till_done()
    await send(hass)
    (flow,) = flows(hass)
    assert flow["context"]["source"] == config_entries.SOURCE_BLUETOOTH
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == f"Oras {SERIAL}"
    await hass.async_block_till_done()

    ent = er.async_get(hass)
    battery = ent.async_get_entity_id("sensor", DOMAIN, f"{SERIAL}-battery")
    serial = ent.async_get_entity_id("sensor", DOMAIN, f"{SERIAL}-serial_number")
    await send(hass)
    assert hass.states.get(battery).state == "100"
    assert hass.states.get(serial).state == SERIAL
    assert hass.states.get(serial).name == f"Oras {SERIAL} Serial number"
    await send(hass, battery=87)
    assert hass.states.get(battery).state == "87"

    entry = result["result"]
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(battery).state == "unavailable"


async def test_battery_change_keeps_device(hass) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=SERIAL, data={"address": ADDRESS, "serial": SERIAL}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await send(hass)
    ids = {
        e.entity_id
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    }
    assert len(ids) == 2

    await send(hass, address=NEW_ADDRESS, battery=99)
    assert flows(hass) == []
    assert entry.data["address"] == NEW_ADDRESS
    await send(hass, address=NEW_ADDRESS, battery=98)
    registry = er.async_get(hass)
    assert {
        e.entity_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)
    } == ids
    assert (
        len(dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)) == 1
    )
    battery = registry.async_get_entity_id("sensor", DOMAIN, f"{SERIAL}-battery")
    assert hass.states.get(battery).state == "98"


async def test_user_flow(hass) -> None:
    assert await async_setup_component(hass, "bluetooth", {})
    await hass.async_block_till_done()
    start = {"context": {"source": config_entries.SOURCE_USER}}
    result = await hass.config_entries.flow.async_init(DOMAIN, **start)
    assert result["reason"] == "no_devices_found"
    await send(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, **start)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": ADDRESS}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"address": ADDRESS, "serial": SERIAL}
