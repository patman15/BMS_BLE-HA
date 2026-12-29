"""Test the BLE Battery Management System integration constants definition."""

from datetime import datetime as dt, timedelta
from typing import Any, Final

from habluetooth import BluetoothServiceInfoBleak
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.bms_ble.const import DOMAIN
from custom_components.bms_ble.coordinator import BTBmsCoordinator
from custom_components.bms_ble.diagnostics import async_get_config_entry_diagnostics
from homeassistant.components.bluetooth.const import DOMAIN as BT_DOMAIN
from homeassistant.components.diagnostics.const import REDACTED
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.discovery_flow import DiscoveryKey
from tests.bluetooth import inject_bluetooth_service_info_bleak
from tests.conftest import MockBleakClient, MockBMS, mock_bms, mock_config

BT_ADAPTER: Final[dict[str, Any]] = {
    "connections": {(BT_DOMAIN, "local")},
    "hw_version": "14",
    "manufacturer": "adapter mnf",
    "model": "adapter model",
    "model_id": "2",
    "name": "mock adapter",
    "sw_version": "3",
}

BMS_DEV: Final[dict[str, Any]] = {
    "connections": {("bluetooth", "cc:cc:cc:cc:cc:cc")},  # bt_discovery fixture
    "created_at": 1737117652.687534,
    "identifiers": {
        ("bluetooth", "cc:cc:cc:cc:cc:cc"),
    },
    "labels": [],
    "manufacturer": "MyManufacturer",
    "model": "Smart Mock BMS",
    "modified_at": 1742845669.995203,
    "name": "mock_BMS",
}


@pytest.mark.usefixtures("enable_bluetooth")
async def test_diagnostics(
    monkeypatch: pytest.MonkeyPatch,
    bool_fixture: bool,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Home Assistant device diagnostic download."""

    ce: MockConfigEntry = mock_config(
        bms=BMS_DEV["name"], unique_id=next(iter(BMS_DEV["identifiers"]))[1]
    )
    config_entry: ConfigEntry[BTBmsCoordinator] = ce
    ce.runtime_data = BTBmsCoordinator(
        hass, bt_discovery.device, mock_bms(), config_entry
    )
    ce.add_to_hass(hass)

    device_registry: dr.DeviceRegistry = dr.async_get(hass)

    if bool_fixture:
        ad: MockConfigEntry = MockConfigEntry(  # create Bluetooth adapter
            domain=BT_DOMAIN,
            version=1,
            minor_version=0,
            unique_id="mockhci_01",
            title="mockBT adapter",
        )
        ad.add_to_hass(hass)
        device_registry.async_get_or_create(config_entry_id=ad.entry_id, **BT_ADAPTER)

    expected_diag_data: Final[dict[str, Any]] = {
        "config_entry": {
            "created_at": ce.created_at.isoformat(),
            "data": {
                "type": "aiobmsble.bms.mock_BMS",
            },
            "disabled_by": None,
            "discovery_keys": {
                "bluetooth": (
                    DiscoveryKey(
                        domain="bluetooth",
                        key="cc:cc:cc:cc:cc:cc",
                        version=1,
                    ),
                ),
            },
            "domain": DOMAIN,
            "entry_id": REDACTED,
            "minor_version": 0,
            "modified_at": ce.modified_at.isoformat(),
            "options": {},
            "pref_disable_new_entities": False,
            "pref_disable_polling": False,
            "source": "user",
            "subentries": [],
            "title": "config_test_mock_BMS",
            "unique_id": "cc:cc:cc:cc:cc:cc",
            "version": 3,
        },
        "adapter_data": (
            ["mock adapter, adapter mnf (adapter model/2): 14, 3"]
            if bool_fixture
            else ["unavailable"]
        ),
        "advertisement_data": bt_discovery.as_dict() | {"source": REDACTED},
        "bms_link_quality": 50,
        "bms_info": {
            "connections": {(BT_DOMAIN, ce.unique_id)},
            "identifiers": {(BT_DOMAIN, ce.unique_id), (DOMAIN, ce.unique_id)},
            "name": ce.title,
            "manufacturer": MockBMS.INFO.get("manufacturer"),
            "model": MockBMS.INFO.get("model"),
            "sw_version": None,
            "hw_version": None,
            "model_id": None,
            "serial_number": None,
        },
        "bms_data": {
            "battery_charging": True,
            "current": 1.7,
            "cycle_energy": 247,
            "cycle_charge": 19,
            "cycles": 23,
            "power": 22.1,
            "problem": False,
            "voltage": 13,
        },
        "update_data": {
            "interval": timedelta(seconds=30),
            "last_exception": None,
            "last_update_success": True,
        },
    }

    monkeypatch.setattr("aiobmsble.basebms.BleakClient", MockBleakClient)

    inject_bluetooth_service_info_bleak(hass, bt_discovery)
    await ce.runtime_data._async_setup()
    await ce.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)

    diag_data: dict[str, Any] = await async_get_config_entry_diagnostics(
        hass, config_entry
    )
    # patch the modified_at timestamp to match the expected value, since it is generated at runtime
    # TODO: consider using snapshot testing with filters to avoid this kind of patching
    created_at = dt.fromisoformat(expected_diag_data["config_entry"]["modified_at"])
    modified_at = dt.fromisoformat(diag_data["config_entry"]["modified_at"])
    assert 0 <= (modified_at - created_at).total_seconds() <= 1
    expected_diag_data["config_entry"]["modified_at"] = diag_data["config_entry"][
        "modified_at"
    ]

    assert repr(diag_data.pop("advertisement_data")) == repr(
        expected_diag_data.pop("advertisement_data")
    )
    assert diag_data == expected_diag_data


@pytest.mark.usefixtures("enable_bluetooth")
async def test_diagnostics_returns_all_adapter_matches(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Return every matching Bluetooth adapter from async_get_devices."""

    ce: MockConfigEntry = mock_config(
        bms=BMS_DEV["name"], unique_id=next(iter(BMS_DEV["identifiers"]))[1]
    )
    config_entry: ConfigEntry[BTBmsCoordinator] = ce
    ce.runtime_data = BTBmsCoordinator(
        hass, bt_discovery.device, mock_bms(), config_entry
    )
    ce.add_to_hass(hass)

    device_registry: dr.DeviceRegistry = dr.async_get(hass)

    adapter_info_1: Final[dict[str, Any]] = {
        **BT_ADAPTER,
        "manufacturer": "adapter mnf 1",
        "name": "mock adapter 1",
    }
    adapter_info_2: Final[dict[str, Any]] = {
        **BT_ADAPTER,
        "manufacturer": "adapter mnf 2",
        "name": "mock adapter 2",
        "model": "adapter model 2",
        "model_id": "3",
    }
    ad1: MockConfigEntry = MockConfigEntry(  # create first Bluetooth adapter
        domain=BT_DOMAIN,
        version=1,
        minor_version=0,
        unique_id="mockhci_01",
        title="mockBT adapter 1",
    )
    ad1.add_to_hass(hass)
    device_registry.async_get_or_create(config_entry_id=ad1.entry_id, **adapter_info_1)
    ad2: MockConfigEntry = MockConfigEntry(  # create second Bluetooth adapter
        domain=BT_DOMAIN,
        version=1,
        minor_version=0,
        unique_id="mockhci_02",
        title="mockBT adapter 2",
    )
    ad2.add_to_hass(hass)
    device_registry.async_get_or_create(config_entry_id=ad2.entry_id, **adapter_info_2)

    monkeypatch.setattr("aiobmsble.basebms.BleakClient", MockBleakClient)

    inject_bluetooth_service_info_bleak(hass, bt_discovery)
    await ce.runtime_data._async_setup()
    await ce.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)

    diag_data: dict[str, Any] = await async_get_config_entry_diagnostics(
        hass, config_entry
    )

    assert diag_data["adapter_data"] == [
        "mock adapter 1, adapter mnf 1 (adapter model/2): 14, 3",
        "mock adapter 2, adapter mnf 2 (adapter model 2/3): 14, 3",
    ]
