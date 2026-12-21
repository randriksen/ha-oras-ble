"""Decoding tests. TAP is a real broadcast with the serial number replaced."""

import pytest

from custom_components.oras_ble.parser import OrasAdvertisement, parse_advertisement

TAP = bytes.fromhex("006400313233343536373839300020202020")


def test_real_tap() -> None:
    assert parse_advertisement("ORAS", {0x0131: TAP}) == OrasAdvertisement(
        serial="1234567890", battery=100
    )


def test_lower_and_invalid_battery() -> None:
    assert parse_advertisement("ORAS", {0x0131: b"\x00\x2a" + TAP[2:]}).battery == 42
    assert parse_advertisement("ORAS", {0x0131: b"\x00\xff" + TAP[2:]}).battery is None


@pytest.mark.parametrize(
    ("name", "data"),
    [
        ("Other", {0x0131: TAP}),
        (None, {0x0131: TAP}),
        ("ORAS", {}),
        ("ORAS", {0x004C: TAP}),
        ("ORAS", {0x0131: b""}),
        ("ORAS", {0x0131: b"\x00\x64\x00"}),
        ("ORAS", {0x0131: b"\x00\x64\x00\x00    "}),
        ("ORAS", {0x0131: b"\x00\x64\x00abc\x00"}),
    ],
)
def test_not_a_tap(name, data) -> None:
    assert parse_advertisement(name, data) is None
