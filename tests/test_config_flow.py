"""Test the BLE Battery Management System integration config flow."""

import json
import logging
from pathlib import Path
from typing import Any, Final
from unittest.mock import AsyncMock

from aiobmsble import BMSConfig, BMSSample
from aiobmsble.test_data import BMSAdvSample, bms_advertisements
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from home_assistant_bluetooth import BluetoothServiceInfoBleak
import probatio as vol
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.bms_ble.config_flow import ConfigFlow
from custom_components.bms_ble.const import (
    CONF_ADVANCED_OPTIONS,
    CONF_KEEP_ALIVE,
    DOMAIN,
)
from homeassistant.components.bluetooth.match import ble_device_matches
from homeassistant.config_entries import (
    SOURCE_BLUETOOTH,
    SOURCE_USER,
    ConfigEntry,
    ConfigEntryState,
    ConfigFlowResult,
)
from homeassistant.const import ATTR_BATTERY_CHARGING, CONF_ADDRESS, CONF_PASSWORD
from homeassistant.core import HomeAssistant, State
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import BluetoothMatcherOptional

from .bluetooth import generate_ble_device, inject_bluetooth_service_info_bleak
from .conftest import (
    BINARY_SENSORS,
    DISABLED_BINARY_SENSORS,
    DISABLED_SENSORS,
    OPT_SENSORS,
    SENSORS,
    mock_config,
    mock_config_v1_0,
    mock_config_v2_0,
    mock_devinfo_min,
    mock_limits,
    mock_update_full,
    mock_update_min,
)

MANIFEST_MATCHERS: Final[list[BluetoothMatcherOptional]] = json.loads(
    (
        Path(__file__).parents[1] / "custom_components" / "bms_ble" / "manifest.json"
    ).read_text(encoding="UTF-8")
)["bluetooth"]


def _service_info(sample: BMSAdvSample) -> BluetoothServiceInfoBleak:
    """Convert an aiobmsble test advertisement to a HA Bluetooth service info."""
    dev: Final[AdvertisementData] = sample.advertisement
    address: Final[str] = sample.address
    return BluetoothServiceInfoBleak(
        name=str(dev.local_name),
        address=address,
        device=generate_ble_device(
            address=address, name=dev.local_name, details=sample.bms_type
        ),
        rssi=dev.rssi,
        service_uuids=dev.service_uuids,
        manufacturer_data=dev.manufacturer_data,
        service_data=dev.service_data,
        advertisement=dev,
        source=SOURCE_BLUETOOTH,
        connectable=True,
        time=0,
        tx_power=dev.tx_power,
    )


@pytest.mark.parametrize(
    "sample", bms_advertisements(), ids=lambda sample: sample.bms_type
)
def test_manifest_matches_advertisement(sample: BMSAdvSample) -> None:
    """Fast check that manifest.json forwards every aiobmsble advertisement to HA."""
    service_info: Final[BluetoothServiceInfoBleak] = _service_info(sample)
    assert any(
        ble_device_matches(matcher, service_info)
        for matcher in MANIFEST_MATCHERS
    ), f"No manifest.json matcher for {sample.bms_type}: {sample.advertisement}"


@pytest.fixture(
    name="advertisement",
    # full flow is slow, run it only once per BMS type
    # manifest is checked in test_manifest_matches_advertisement
    params=tuple({sample.bms_type: sample for sample in bms_advertisements()}.values()),
    ids=lambda sample: sample.bms_type,
)
def bms_adv(request: pytest.FixtureRequest) -> BluetoothServiceInfoBleak:
    """Return BMS advertisement data for discovery testing."""
    return _service_info(request.param)


@pytest.mark.usefixtures("enable_bluetooth")
async def test_bluetooth_discovery(
    monkeypatch: pytest.MonkeyPatch,
    hass: HomeAssistant,
    advertisement: BluetoothServiceInfoBleak,
) -> None:
    """Test bluetooth device discovery."""

    # Mock coordinator functionality to avoid actual BLE communication during discovery test
    coordinator: Final = "custom_components.bms_ble.BTBmsCoordinator"
    monkeypatch.setattr(f"{coordinator}._async_setup", AsyncMock())
    monkeypatch.setattr(f"{coordinator}._async_update_data", mock_update_min)

    inject_bluetooth_service_info_bleak(hass, advertisement)
    await hass.async_block_till_done(wait_background_tasks=True)

    flowresults: list[ConfigFlowResult] = (
        hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    )
    assert (
        len(flowresults) == 1
    ), f"Expected one flow result for {advertisement}, check manifest.json!"
    result: ConfigFlowResult = flowresults[0]
    assert result.get("step_id") == "bluetooth_confirm"
    assert result.get("context", {}).get("unique_id") == advertisement.address
    assert (
        result.get("context", {}).get("title_placeholders", {}).get("model")
        == str(advertisement.device.details).replace("_", " ").upper()
    )


@pytest.mark.parametrize(
    (
        "sensor_set",
        "binary_sensor_keys",
        "sensor_keys",
        "overall_binary_sensor_keys",
        "overall_sensor_keys",
    ),
    [
        (
            "min",
            frozenset({ATTR_BATTERY_CHARGING}),
            SENSORS - OPT_SENSORS - DISABLED_SENSORS,
            frozenset({ATTR_BATTERY_CHARGING}),
            SENSORS - OPT_SENSORS,
        ),
        (
            "full",
            DISABLED_BINARY_SENSORS,
            SENSORS - DISABLED_SENSORS,
            BINARY_SENSORS,
            SENSORS,
        ),
    ],
    ids=["minimal", "full"],
)
@pytest.mark.usefixtures("enable_bluetooth", "patch_default_bleak_client")
async def test_device_setup(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
    sensor_set: str,
    binary_sensor_keys: frozenset[str],
    sensor_keys: frozenset[str],
    overall_binary_sensor_keys: frozenset[str],
    overall_sensor_keys: frozenset[str],
) -> None:
    """Test discovery via bluetooth with a valid device."""

    result: ConfigFlowResult = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_BLUETOOTH},
        data=bt_discovery,
    )

    assert result.get("type") == FlowResultType.FORM
    assert result.get("step_id") == "bluetooth_confirm"
    assert result.get("description_placeholders") == {
        "name": "SmartBat-B12345",
        "id": ":cc:cc:cc",
        "model": "OGT BMS",
    }

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    monkeypatch.setattr(
        "aiobmsble.bms.ogt_bms.BMS.update",
        mock_update_full if sensor_set == "full" else mock_update_min,
    )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input={"not": "empty"}
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert result.get("type") == FlowResultType.CREATE_ENTRY
    assert result.get("title") == "SmartBat-B12345"

    result_detail: ConfigEntry | None = result.get("result")
    assert result_detail is not None
    assert result_detail.unique_id == "cc:cc:cc:cc:cc:cc"

    entities: er.EntityRegistryItems = er.async_get(hass).entities
    entry_entities = entities.get_entries_for_config_entry_id(result_detail.entry_id)
    entity_id_prefix = f"{DOMAIN}-cc:cc:cc:cc:cc:cc-"

    for domain, expected_keys in (
        ("binary_sensor", binary_sensor_keys),
        ("sensor", sensor_keys),
    ):
        state_entity_ids = {
            state.entity_id for state in hass.states.async_all([domain])
        }
        assert {
            entry.unique_id
            for entry in entry_entities
            if entry.domain == domain and entry.entity_id in state_entity_ids
        } == {f"{entity_id_prefix}{key}" for key in expected_keys}

    # Check all registry entries, including entities disabled by default.
    assert {entry.unique_id for entry in entry_entities} == {
        f"{entity_id_prefix}{key}"
        for keys in (overall_binary_sensor_keys, overall_sensor_keys)
        for key in keys
    }

    # check correct unique_id format of all sensor entries
    for entry in entities.get_entries_for_config_entry_id(result_detail.entry_id):
        assert entry.unique_id.startswith(f"{DOMAIN}-cc:cc:cc:cc:cc:cc-")


@pytest.mark.usefixtures("enable_bluetooth")
async def test_device_not_supported(
    bt_discovery_notsupported: BluetoothServiceInfoBleak, hass: HomeAssistant
) -> None:
    """Test discovery via bluetooth with an invalid device."""

    result: ConfigFlowResult = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_BLUETOOTH},
        data=bt_discovery_notsupported,
    )

    assert result.get("type") == FlowResultType.ABORT
    assert result.get("reason") == "not_supported"


@pytest.mark.usefixtures("enable_bluetooth")
async def test_user_already_configured(hass: HomeAssistant) -> None:
    """Test that same device cannot be added twice."""

    cfg: MockConfigEntry = mock_config()
    cfg.add_to_hass(hass)

    await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    result: ConfigFlowResult = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_USER},
        data={
            CONF_ADDRESS: "cc:cc:cc:cc:cc:cc",
            "type": "aiobmsble.bms.dummy_bms",
        },
    )
    assert result.get("type") == FlowResultType.ABORT
    assert result.get("reason") == "already_configured"


@pytest.mark.usefixtures("enable_bluetooth")
async def test_bluetooth_already_configured(
    hass: HomeAssistant, bt_discovery: BluetoothServiceInfoBleak
) -> None:
    """Ensure the bluetooth discovery flow aborts when entry exists."""

    cfg: MockConfigEntry = mock_config()
    cfg.add_to_hass(hass)

    await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    result: ConfigFlowResult = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_BLUETOOTH},
        data=bt_discovery,
    )
    assert result.get("type") == FlowResultType.ABORT
    assert result.get("reason") == "already_configured"


@pytest.mark.usefixtures("enable_bluetooth", "patch_default_bleak_client")
async def test_bluetooth_confirm_entry_added_during_flow(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Test that confirming aborts if entry is created during the flow."""

    monkeypatch.setattr("aiobmsble.bms.ogt_bms.BMS.update", mock_update_min)
    inject_bluetooth_service_info_bleak(hass, bt_discovery)
    # Start the flow and get to confirmation step
    result: ConfigFlowResult = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_BLUETOOTH},
        data=bt_discovery,
    )
    await hass.async_block_till_done(wait_background_tasks=True)

    assert result.get("type") == FlowResultType.FORM
    assert result.get("step_id") == "bluetooth_confirm"

    # Simulate another flow/user creating the entry before confirmation
    cfg: MockConfigEntry = mock_config()
    cfg.add_to_hass(hass)
    await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    # Now try to confirm - should abort instead of creating entry
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input={"not": "empty"}
    )
    await hass.async_block_till_done()

    assert result.get("type") == FlowResultType.ABORT
    assert result.get("reason") == "already_configured"


@pytest.mark.usefixtures("enable_bluetooth", "patch_default_bleak_client")
async def test_async_setup_entry(
    monkeypatch: pytest.MonkeyPatch,
    bms_fixture: str,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Test async_setup_entry with valid input."""

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    cfg: MockConfigEntry = mock_config(bms=bms_fixture)
    cfg.add_to_hass(hass)

    bms_module: Final[str] = f"aiobmsble.bms.{bms_fixture}"
    monkeypatch.setattr(f"{bms_module}.BMS.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_module}.BMS.update", mock_update_min)
    monkeypatch.setattr(f"{bms_module}.BMS.limits", mock_limits)

    assert await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    assert cfg in hass.config_entries.async_entries()
    assert cfg.state is ConfigEntryState.LOADED


@pytest.mark.usefixtures("enable_bluetooth")
async def test_setup_entry_missing_unique_id(
    bms_fixture: str, hass: HomeAssistant
) -> None:
    """Test async_setup_entry with missing unique id."""

    cfg: MockConfigEntry = mock_config(bms=bms_fixture, unique_id=None)
    cfg.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(cfg.entry_id)

    assert cfg in hass.config_entries.async_entries()
    assert cfg.state is ConfigEntryState.SETUP_ERROR


@pytest.mark.usefixtures(
    "enable_bluetooth", "patch_default_bleak_client", "patch_entity_enabled_default"
)
async def test_user_setup(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Check config flow for user adding previously discovered device."""

    monkeypatch.setattr(
        "aiobmsble.bms.ogt_bms.BMS.update",
        mock_update_full,
    )

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    result: ConfigFlowResult = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result.get("type") == FlowResultType.FORM
    assert result.get("step_id") == "user"
    assert result.get("errors") is None

    data_schema: Final[vol.Schema | None] = result.get("data_schema")
    assert data_schema is not None
    assert data_schema.schema.get(CONF_ADDRESS).serialize() == {
        "selector": {
            "select": {
                "options": [
                    {
                        "value": "cc:cc:cc:cc:cc:cc",
                        "label": "SmartBat-B12345 (cc:cc:cc:cc:cc:cc) - OGT BMS",
                    }
                ],
                "multiple": False,
                "custom_value": False,
                "sort": False,
            }
        }
    }

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input={CONF_ADDRESS: "cc:cc:cc:cc:cc:cc"}
    )

    await hass.async_block_till_done()
    assert result.get("type") == FlowResultType.CREATE_ENTRY
    assert result.get("title") == "SmartBat-B12345"

    result_detail: ConfigEntry | None = result.get("result")
    assert result_detail is not None
    assert result_detail.unique_id == "cc:cc:cc:cc:cc:cc"
    state_entity_ids: frozenset[str] = frozenset({
        state.entity_id for state in hass.states.async_all(["sensor", "binary_sensor"])
    })
    entry_entities: list[er.RegistryEntry] = er.async_get(hass).entities.get_entries_for_config_entry_id(
        result_detail.entry_id
    )
    assert {
        entry.unique_id
        for entry in entry_entities
        if entry.entity_id in state_entity_ids
    } == {f"{DOMAIN}-cc:cc:cc:cc:cc:cc-{key}" for key in BINARY_SENSORS | SENSORS}


@pytest.mark.usefixtures("enable_bluetooth")
async def test_user_setup_invalid(
    bt_discovery_notsupported: BluetoothServiceInfoBleak, hass: HomeAssistant
) -> None:
    """Check config flow for user adding previously discovered invalid device."""

    inject_bluetooth_service_info_bleak(hass, bt_discovery_notsupported)
    result: Final[ConfigFlowResult] = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result.get("type") == FlowResultType.ABORT


@pytest.mark.usefixtures("enable_bluetooth")
async def test_user_setup_double_configure(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Check config flow for user adding previously already added device."""

    def patch_async_current_ids(_self, include_ignore: bool = True) -> set[str | None]:
        return {None if include_ignore else "cc:cc:cc:cc:cc:cc"}

    monkeypatch.setattr(
        "custom_components.bms_ble.config_flow.ConfigFlow._async_current_ids",
        patch_async_current_ids,
    )

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    result: ConfigFlowResult = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result.get("type") == FlowResultType.ABORT


@pytest.mark.usefixtures("enable_bluetooth")
async def test_options_flow(
    monkeypatch: pytest.MonkeyPatch, hass: HomeAssistant
) -> None:
    """Test config options flow."""

    options: Final[dict[str, Any]] = {CONF_PASSWORD: "123456"} | {
        CONF_ADVANCED_OPTIONS: {CONF_KEEP_ALIVE: True}
    }

    # pick one BMS type with password option
    cfg: MockConfigEntry = mock_config(bms="jbd_bms")
    cfg.add_to_hass(hass)

    await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    result: ConfigFlowResult = await hass.config_entries.options.async_init(
        cfg.entry_id
    )

    assert result.get("type") is FlowResultType.FORM
    assert result.get("step_id") == "init"

    monkeypatch.setattr(
        "custom_components.bms_ble.async_setup_entry",
        lambda hass, entry: True,
    )

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input=options,
    )
    await hass.async_block_till_done()

    assert result.get("type") is FlowResultType.CREATE_ENTRY
    assert cfg.options == options


@pytest.mark.usefixtures("enable_bluetooth")
async def test_options_flow_no_secret(hass: HomeAssistant) -> None:
    """Test if options flow for BMS without secret."""

    cfg: MockConfigEntry = mock_config()
    cfg.add_to_hass(hass)

    result: ConfigFlowResult = await hass.config_entries.options.async_init(
        cfg.entry_id
    )

    assert result.get("type") is FlowResultType.FORM
    assert result.get("step_id") == "init"

    options: Final[dict[str, Any]] = {CONF_ADVANCED_OPTIONS: {CONF_KEEP_ALIVE: True}}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input=options
    )
    await hass.async_block_till_done()

    assert result.get("type") is FlowResultType.CREATE_ENTRY
    assert cfg.options == options


@pytest.mark.usefixtures("enable_bluetooth", "patch_default_bleak_client")
@pytest.mark.parametrize("keep_alive", [True, False])
async def test_options_effect(
    monkeypatch: pytest.MonkeyPatch,
    hass: HomeAssistant,
    bt_discovery: BluetoothServiceInfoBleak,
    keep_alive: bool,
) -> None:
    """Test if options settings reach BMS class."""

    options: dict[str, Any] = {}

    def mock_bms_init(
        _self,
        ble_device: BLEDevice,
        *,
        config: BMSConfig | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        if config is not None:
            options[CONF_KEEP_ALIVE] = config.keep_alive
            options[CONF_PASSWORD] = config.secret

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    cfg: MockConfigEntry = mock_config()
    cfg.add_to_hass(hass)

    bms_module: Final[str] = "aiobmsble.bms.dummy_bms"
    monkeypatch.setattr(f"{bms_module}.BMS.__init__", mock_bms_init)
    monkeypatch.setattr(f"{bms_module}.BMS.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_module}.BMS.update", mock_update_min)
    monkeypatch.setattr(f"{bms_module}.BMS.limits", mock_limits)

    await hass.async_block_till_done()

    result: ConfigFlowResult = await hass.config_entries.options.async_init(
        cfg.entry_id
    )
    assert result.get("type") is FlowResultType.FORM
    assert result.get("step_id") == "init"

    # check options flow enforces schema
    with pytest.raises(InvalidData):
        await hass.config_entries.options.async_configure(
            result["flow_id"], user_input={"invalid": "option"}
        )

    adv_options: dict[str, Any] = {
        CONF_PASSWORD: "123abc",
        CONF_ADVANCED_OPTIONS: {CONF_KEEP_ALIVE: keep_alive},
    }

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input=adv_options
    )
    await hass.async_block_till_done()

    assert cfg in hass.config_entries.async_entries()
    assert cfg.state is ConfigEntryState.LOADED
    assert cfg.options == adv_options
    assert (
        options[CONF_KEEP_ALIVE] == keep_alive
    ), f"keep_alive value {keep_alive} not set."
    assert options.get(CONF_PASSWORD) == "123abc"


@pytest.mark.usefixtures("enable_bluetooth")
async def test_invalid_options_flow(hass: HomeAssistant) -> None:
    """Test config options flow for unsupported BMS type."""

    cfg: MockConfigEntry = mock_config(bms="invalid_bms")
    cfg.add_to_hass(hass)

    await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    result: ConfigFlowResult = await hass.config_entries.options.async_init(
        cfg.entry_id
    )

    assert result.get("type") is FlowResultType.ABORT
    assert result.get("reason") == "not_supported"


@pytest.mark.usefixtures("enable_bluetooth")
async def test_no_migration(bms_fixture: str, hass: HomeAssistant) -> None:
    """Test that entries of correct version are kept."""

    cfg: MockConfigEntry = mock_config(bms=bms_fixture)
    cfg.add_to_hass(hass)
    hass.config_entries.async_update_entry(cfg, minor_version=1)

    assert not await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    assert cfg in hass.config_entries.async_entries()
    assert cfg.version == ConfigFlow.VERSION
    assert cfg.minor_version == 1
    assert cfg.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.usefixtures("enable_bluetooth")
async def test_migrate_entry_future_version(hass: HomeAssistant) -> None:
    """Test migrating entries from future version."""

    cfg: MockConfigEntry = mock_config(bms="dummy_bms")
    cfg.add_to_hass(hass)
    hass.config_entries.async_update_entry(cfg, version=999)

    assert not await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    assert cfg in hass.config_entries.async_entries()
    assert cfg.state is ConfigEntryState.MIGRATION_ERROR


@pytest.mark.usefixtures("enable_bluetooth")
async def test_migrate_invalid_v_0_1(bms_fixture: str, hass: HomeAssistant) -> None:
    """Test migrating an invalid entry in version 0.1."""

    cfg: MockConfigEntry = mock_config(bms=bms_fixture)
    cfg.add_to_hass(hass)
    hass.config_entries.async_update_entry(cfg, version=0, data={"type": None})

    assert not await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    assert cfg in hass.config_entries.async_entries()
    assert cfg.state is ConfigEntryState.MIGRATION_ERROR


@pytest.mark.usefixtures("enable_bluetooth", "patch_default_bleak_client")
async def test_migrate_entry_from_v0_1(
    monkeypatch: pytest.MonkeyPatch,
    mock_config_v0_1: MockConfigEntry,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Test migrating entries from version 0.1."""

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    cfg: MockConfigEntry = mock_config_v0_1
    cfg.add_to_hass(hass)

    bms_module: Final[str] = f"aiobmsble.bms.{(cfg.data['type'][:-3]).lower()}_bms"
    monkeypatch.setattr(f"{bms_module}.BMS.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_module}.BMS.update", mock_update_min)
    monkeypatch.setattr(f"{bms_module}.BMS.limits", mock_limits)

    assert await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    assert cfg in hass.config_entries.async_entries()
    assert cfg.version == ConfigFlow.VERSION
    assert cfg.minor_version == ConfigFlow.MINOR_VERSION
    assert cfg.state is ConfigEntryState.LOADED


@pytest.mark.usefixtures("enable_bluetooth", "patch_default_bleak_client")
async def test_migrate_entry_from_v1_0(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    bms_fixture: str,
    hass: HomeAssistant,
) -> None:
    """Test that entries from version 1.0 are migrate to latest version."""

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    cfg: MockConfigEntry = mock_config_v1_0(bms=bms_fixture)
    cfg.add_to_hass(hass)

    bms_module: Final[str] = f"aiobmsble.bms.{str(cfg.data['type']).rsplit('.', 1)[-1]}"
    monkeypatch.setattr(f"{bms_module}.BMS.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_module}.BMS.update", mock_update_min)
    monkeypatch.setattr(f"{bms_module}.BMS.limits", mock_limits)

    assert await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    assert cfg in hass.config_entries.async_entries()
    assert cfg.version == ConfigFlow.VERSION
    assert cfg.minor_version == ConfigFlow.MINOR_VERSION
    assert cfg.state is ConfigEntryState.LOADED


@pytest.mark.usefixtures("enable_bluetooth", "patch_default_bleak_client")
@pytest.mark.parametrize("bms_fixture", ["dummy_bms", "ective_bms"])
async def test_migrate_entry_from_v2_0(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    bms_fixture: str,
    hass: HomeAssistant,
) -> None:
    """Test that entries from version 2.0 are migrate to latest version."""

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    cfg: MockConfigEntry = mock_config_v2_0(bms=bms_fixture)
    cfg.add_to_hass(hass)

    bms_module: Final[str] = (
        f"aiobmsble.bms.{bms_fixture if bms_fixture != 'ective_bms' else 'topband_bms'}"
    )
    monkeypatch.setattr(f"{bms_module}.BMS.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_module}.BMS.update", mock_update_min)
    monkeypatch.setattr(f"{bms_module}.BMS.limits", mock_limits)

    assert await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    assert cfg in hass.config_entries.async_entries()
    assert cfg.version == ConfigFlow.VERSION
    assert cfg.minor_version == ConfigFlow.MINOR_VERSION
    assert not str(cfg.data["type"]).endswith("ective_bms")
    assert cfg.state is ConfigEntryState.LOADED


@pytest.mark.usefixtures("enable_bluetooth")
@pytest.mark.parametrize(
    ("unique_id_old", "unique_id_new"),
    [
        ("myJBD-test-battery_level", f"{DOMAIN}-cc:cc:cc:cc:cc:cc-battery_level"),
        ("myBMS-delta_voltage", f"{DOMAIN}-cc:cc:cc:cc:cc:cc-delta_cell_voltage"),
        (
            f"{DOMAIN}-cc:cc:cc:cc:cc:cc-delta_voltage",
            f"{DOMAIN}-cc:cc:cc:cc:cc:cc-delta_cell_voltage",
        ),
        (
            f"{DOMAIN}-nochange-delta_cell_voltage",
            f"{DOMAIN}-nochange-delta_cell_voltage",
        ),
        (f"{DOMAIN}-myJBD-test-battery_level", f"{DOMAIN}-myJBD-test-battery_level"),
        ("myBMS-cycle_capacity", f"{DOMAIN}-cc:cc:cc:cc:cc:cc-cycle_energy"),
    ],
    ids=["add_domain", "cdv_upd_v0", "cdv_upd_v1", "cdv_keep", "no_migration", "cycle_energy_v0"],
)
async def test_migrate_unique_id(
    hass: HomeAssistant, unique_id_old, unique_id_new
) -> None:
    """Verify that old style unique_ids are correctly migrated to new style."""
    cfg: MockConfigEntry = mock_config("jikong_bms")
    cfg.add_to_hass(hass)
    await hass.async_block_till_done()

    assert cfg in hass.config_entries.async_entries()
    config_entry = hass.config_entries.async_entries(domain=DOMAIN)[0]

    ent_reg: er.EntityRegistry = er.async_get(hass)
    entry_old: Final[er.RegistryEntry] = ent_reg.async_get_or_create(
        config_entry=config_entry,
        domain=DOMAIN,
        platform="bms_ble",
        unique_id=unique_id_old,
    )

    await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    # check that "old_style" entry is migrated
    modified_entry: Final[er.RegistryEntry | None] = ent_reg.async_get(
        entry_old.entity_id
    )
    assert (modified_entry) is not None
    assert modified_entry.unique_id == unique_id_new


@pytest.mark.usefixtures("enable_bluetooth")
@pytest.mark.parametrize("pack", ["", "pack-1-"], ids=["main", "pack"])
@pytest.mark.parametrize("upgraded", [False, True], ids=["old_only", "both"])
async def test_migrate_cycle_energy(
    hass: HomeAssistant, pack: str, upgraded: bool
) -> None:
    """Verify cycle_capacity is renamed to cycle_energy, both are kept if they exist."""
    cfg: MockConfigEntry = mock_config("jikong_bms")
    cfg.add_to_hass(hass)
    prefix: Final[str] = f"{DOMAIN}-cc:cc:cc:cc:cc:cc-{pack}"

    ent_reg: er.EntityRegistry = er.async_get(hass)
    entry_old: Final[er.RegistryEntry] = ent_reg.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{prefix}cycle_capacity",
        config_entry=cfg,
        suggested_object_id="bms_cycle_capacity",
    )
    entry_other: Final[er.RegistryEntry] = ent_reg.async_get_or_create(
        "sensor", DOMAIN, f"{prefix}cycle_charge", config_entry=cfg
    )
    entry_new: er.RegistryEntry | None = None
    if upgraded:
        entry_new = ent_reg.async_get_or_create(
            "sensor",
            DOMAIN,
            f"{prefix}cycle_energy",
            config_entry=cfg,
            suggested_object_id="bms_energy_storage",
        )

    await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()

    # old entity is renamed in place, unless the new unique_id exists already
    migrated: Final[er.RegistryEntry | None] = ent_reg.async_get(entry_old.entity_id)
    assert migrated is not None
    assert migrated.unique_id == (
        entry_old.unique_id if upgraded else f"{prefix}cycle_energy"
    )
    if entry_new is not None:
        assert ent_reg.async_get(entry_new.entity_id) == entry_new
    assert ent_reg.async_get(entry_other.entity_id) == entry_other
    assert len(er.async_entries_for_config_entry(ent_reg, cfg.entry_id)) == (
        3 if upgraded else 2
    )


@pytest.mark.usefixtures("enable_bluetooth", "patch_default_bleak_client")
@pytest.mark.parametrize("upgraded", [False, True], ids=["old_only", "both"])
async def test_migrate_cycle_energy_setup(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
    upgraded: bool,
) -> None:
    """Verify the sensor platform reuses the migrated entity, no duplicates."""

    async def mock_update_energy(self) -> BMSSample:
        return await mock_update_min(self) | BMSSample(cycle_energy=247)

    bms_class: Final[str] = "aiobmsble.bms.dummy_bms.BMS"
    monkeypatch.setattr(f"{bms_class}.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_class}.update", mock_update_energy)
    monkeypatch.setattr(f"{bms_class}.limits", mock_limits)

    cfg: MockConfigEntry = mock_config()
    cfg.add_to_hass(hass)
    unique_id: Final[str] = f"{DOMAIN}-cc:cc:cc:cc:cc:cc-cycle_%s"

    ent_reg: er.EntityRegistry = er.async_get(hass)
    ent_reg.async_get_or_create(
        "sensor",
        DOMAIN,
        unique_id % "capacity",
        config_entry=cfg,
        suggested_object_id="bms_cycle_capacity",
    )
    if upgraded:
        ent_reg.async_get_or_create(
            "sensor",
            DOMAIN,
            unique_id % "energy",
            config_entry=cfg,
            suggested_object_id="bms_energy_storage",
        )

    inject_bluetooth_service_info_bleak(hass, bt_discovery)
    assert await hass.config_entries.async_setup(cfg.entry_id)
    await hass.async_block_till_done()
    assert cfg.state is ConfigEntryState.LOADED

    # the sensor platform uses the entity with the new unique_id, no duplicate is added
    live_id: Final[str] = (
        "sensor.bms_energy_storage" if upgraded else "sensor.bms_cycle_capacity"
    )
    assert (
        ent_reg.async_get_entity_id("sensor", DOMAIN, unique_id % "energy") == live_id
    )
    state: Final[State | None] = hass.states.get(live_id)
    assert state is not None
    assert float(state.state) == 247
    # with both entities existing, the old one is left untouched
    assert ent_reg.async_get_entity_id("sensor", DOMAIN, unique_id % "capacity") == (
        "sensor.bms_cycle_capacity" if upgraded else None
    )
    assert (ent_reg.async_get("sensor.bms_energy_storage") is not None) is upgraded
