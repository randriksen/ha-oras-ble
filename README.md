# Oras Bluetooth for Home Assistant

Shows the battery level and serial number of an Oras tap with Bluetooth, read
locally from what the tap broadcasts. It only listens, so it needs no cloud
account and does not connect to the tap or use its battery.

Any Bluetooth adapter Home Assistant uses will do, including Shelly devices with
the Bluetooth scanner turned on and ESPHome Bluetooth proxies.

## Status

Built from the broadcast of one tap, believed to be an Oras Optima 1714FZ. The battery
reading is an interpretation of a byte that has only been seen at 100, so it
still needs confirming with a tap whose battery is partly used.

## Install

**Home Assistant Marketplace or HACS:** open the three-dot menu, choose *Custom
repositories*, add `https://github.com/randriksen/ha-oras-ble` with the type
*Integration*, then download *Oras Bluetooth* and restart Home Assistant.

**By hand:** copy `custom_components/oras_ble` to `/config/custom_components/`
(for example with Studio Code Server) and restart Home Assistant.

The tap then appears under **Settings > Devices & services** as discovered.

## Battery changes

The tap can get a new Bluetooth address when its battery is changed. The
integration recognises it by serial number and keeps the same device and history.

## Not included yet: water use

Water use, number of openings and battery voltage are not in the broadcast. They
need a connection from a USB adapter or ESPHome proxy near the tap; Shelly
devices cannot connect. On another model, the 6150FZ, the
[OrasFaucet-ESPHome](https://github.com/bipsendk/OrasFaucet-ESPHome) project
reads these characteristics (little-endian). They are unverified on this tap:

| What | UUID | Decoding |
|---|---|---|
| Service | `2BE32DB1-5F6B-4CBD-8803-38D6DFB16490` | |
| Battery | `2BE32DB1-5F6B-4CBD-8843-8D6DFB164900` | bytes 4-5: volts x 100, byte 6: percent |
| Trip | `2BE32DB1-5F6B-4CBD-8873-8D6DFB164900` | bytes 0-3: litres, bytes 4-7: openings |
| Total | `2BE32DB1-5F6B-4CBD-8863-8D6DFB164900` | bytes 0-3: openings |

To add them, swap the coordinator in `__init__.py` for Home Assistant's
`ActiveBluetoothProcessorCoordinator` and poll about once an hour.

## Tests

```
pip install pytest-homeassistant-custom-component
pytest
```

## License

MIT. Not affiliated with Oras.
