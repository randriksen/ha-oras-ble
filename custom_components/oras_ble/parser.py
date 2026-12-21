"""Decode Oras tap advertisements. Has no Home Assistant imports.

Manufacturer data (company id 0x0131) as seen from one real tap (serial number replaced):

    00 64 00 31 32 33 34 35 36 37 38 39 30 00 20 20 20 20
       |     `-- serial number, ASCII, ends at the NUL
       `-- battery percent (0x64 = 100)

The meaning of bytes 0 and 2 is unknown. The battery byte is an interpretation:
only the value 100 has been observed so far.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

LOCAL_NAME = "ORAS"
MANUFACTURER_ID = 0x0131

_BATTERY_OFFSET = 1
_SERIAL_OFFSET = 3


@dataclass(frozen=True, slots=True)
class OrasAdvertisement:
    """Values broadcast by the tap."""

    serial: str
    battery: int | None


def parse_advertisement(
    name: str | None, manufacturer_data: Mapping[int, bytes]
) -> OrasAdvertisement | None:
    """Return the decoded values, or None if this is not an Oras tap."""
    data = manufacturer_data.get(MANUFACTURER_ID)
    if name != LOCAL_NAME or data is None or len(data) <= _SERIAL_OFFSET:
        return None
    raw_serial = data[_SERIAL_OFFSET:].split(b"\x00", 1)[0].strip()
    if not raw_serial.isdigit():
        return None
    battery = data[_BATTERY_OFFSET]
    return OrasAdvertisement(
        serial=raw_serial.decode("ascii"),
        battery=battery if battery <= 100 else None,
    )
