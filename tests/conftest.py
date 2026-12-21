"""Shared fixtures."""

import pytest


@pytest.fixture(autouse=True)
def _setup(enable_custom_integrations, enable_bluetooth, mock_bluetooth_adapters):
    """Load this integration with a mocked Bluetooth adapter."""
