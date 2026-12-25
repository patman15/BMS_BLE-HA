"""Test the BLE Battery Management System integration sensor definition."""

from datetime import timedelta
import random
from typing import Final

from aiobmsble import (
    BMSLimits,
    BMSProblem,
    BMSSample,
    BMSTimeoutError,
    Limit,
    PackSample,
    PrbType,
    Severity,
    TempSensor as TS,
    Threshold,
)
from habluetooth import BluetoothServiceInfoBleak
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.bms_ble import sensor as sensor_module
from custom_components.bms_ble.const import (
    ATTR_BALANCE_CUR,
    ATTR_BATTERY_HEALTH,
    ATTR_CELL_VOLTAGES,
    ATTR_CURRENT,
    ATTR_CYCLES,
    ATTR_DELTA_VOLTAGE,
    ATTR_DESIGN_CAP,
    ATTR_LQ,
    ATTR_POWER,
    ATTR_RUNTIME,
    DOMAIN,
    UPDATE_INTERVAL,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    ATTR_TEMPERATURE,
    ATTR_VOLTAGE,
    MAX_LENGTH_STATE_STATE,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.entity_component import async_update_entity
import homeassistant.util.dt as dt_util

from .bluetooth import inject_bluetooth_service_info_bleak
from .conftest import (
    PACK_SENSORS,
    SENSORS,
    mock_config,
    mock_devinfo_min,
    mock_update_min,
)

DEV_NAME: Final[str] = "sensor.config_test_dummy_bms"
PACK_NAME: Final[str] = "pack"


@pytest.mark.usefixtures(
    "enable_bluetooth", "patch_default_bleak_client", "patch_entity_enabled_default"
)  # enable bluetooth, patch bleak client and enable all sensors
async def test_update(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Test sensor value updates through coordinator."""

    async def patch_update(_self) -> BMSSample:
        """Patch BaseBMS.update to return a specific value."""
        return BMSSample(
            balance_current=-1.234,
            heater_current=2.5,
            battery_level=42,
            battery_health=73,
            voltage=17.0,
            current=1.5,
            delta_cell_voltage=0.123,
            design_capacity=200,
            temperatures=[TS(43.86)],
            problem=True,
            problems=[BMSProblem(PrbType.OTHER, Severity.WARN, "mock_problem")],
            problem_code=0x73,
            cell_voltages=[3.1, 3, 3.123],
            pack_count=2,
            packs=[
                PackSample(
                    battery_health=73,
                    battery_level=1.0,
                    current=-3.14,
                    cycles=0,
                    voltage=12.34,
                    temperatures=[TS(73), TS(31.4)],
                    cell_voltages=[4.1, 4],
                ),
                PackSample(
                    battery_health=73,
                    battery_level=2.0,
                    current=2.71,
                    cycles=1,
                    voltage=24.56,
                    temperatures=[TS(27.18)],
                    cell_voltages=[4.123],
                ),
            ],
        )

    _result_dict: Final[dict[str, str]] = {
        f"{DEV_NAME}_{ATTR_VOLTAGE}": "17.0",
        f"{DEV_NAME}_battery": "42",
        f"{DEV_NAME}_{ATTR_BATTERY_HEALTH}": "73",
        f"{DEV_NAME}_{ATTR_TEMPERATURE}": "43.86",
        f"{DEV_NAME}_{ATTR_CURRENT}": "1.5",
        f"{DEV_NAME}_{ATTR_DESIGN_CAP}": "200",
        f"{DEV_NAME}_stored_energy": STATE_UNKNOWN,
        f"{DEV_NAME}_{ATTR_CYCLES}": STATE_UNKNOWN,
        f"{DEV_NAME}_{ATTR_DELTA_VOLTAGE}": "0.123",
        f"{DEV_NAME}_highest_cell_voltage": "3.123",
        f"{DEV_NAME}_lowest_cell_voltage": "3",
        f"{DEV_NAME}_cell_with_highest_voltage": "3",
        f"{DEV_NAME}_cell_with_lowest_voltage": "2",
        f"{DEV_NAME}_{ATTR_POWER}": STATE_UNKNOWN,
        f"{DEV_NAME}_{ATTR_RUNTIME}": STATE_UNKNOWN,
        f"{DEV_NAME}_problem_severity": "warn",
        f"{DEV_NAME}_problem_description": "mock_problem (warn)",
        f"{DEV_NAME}_{PACK_NAME}_1_battery": "1.0",
        f"{DEV_NAME}_{PACK_NAME}_1_battery_health": "73",
        f"{DEV_NAME}_{PACK_NAME}_1_current": "-3.14",
        f"{DEV_NAME}_{PACK_NAME}_1_cycles": "0",
        f"{DEV_NAME}_{PACK_NAME}_1_delta_cell_voltage": STATE_UNKNOWN,
        f"{DEV_NAME}_{PACK_NAME}_1_highest_cell_voltage": "4.1",
        f"{DEV_NAME}_{PACK_NAME}_1_lowest_cell_voltage": "4",
        f"{DEV_NAME}_{PACK_NAME}_1_cell_with_highest_voltage": "1",
        f"{DEV_NAME}_{PACK_NAME}_1_cell_with_lowest_voltage": "2",
        f"{DEV_NAME}_{PACK_NAME}_1_power": STATE_UNKNOWN,
        f"{DEV_NAME}_{PACK_NAME}_1_sensor_1_generic_temperature": "73.0",
        f"{DEV_NAME}_{PACK_NAME}_1_sensor_2_generic_temperature": "31.4",
        f"{DEV_NAME}_{PACK_NAME}_1_stored_energy": STATE_UNKNOWN,
        f"{DEV_NAME}_{PACK_NAME}_1_temperature": "52.2",
        f"{DEV_NAME}_{PACK_NAME}_1_voltage": "12.34",
        f"{DEV_NAME}_{PACK_NAME}_2_battery": "2.0",
        f"{DEV_NAME}_{PACK_NAME}_2_battery_health": "73",
        f"{DEV_NAME}_{PACK_NAME}_2_current": "2.71",
        f"{DEV_NAME}_{PACK_NAME}_2_cycles": "1",
        f"{DEV_NAME}_{PACK_NAME}_2_delta_cell_voltage": STATE_UNKNOWN,
        f"{DEV_NAME}_{PACK_NAME}_2_highest_cell_voltage": "4.123",
        f"{DEV_NAME}_{PACK_NAME}_2_lowest_cell_voltage": "4.123",
        f"{DEV_NAME}_{PACK_NAME}_2_cell_with_highest_voltage": "1",
        f"{DEV_NAME}_{PACK_NAME}_2_cell_with_lowest_voltage": "1",
        f"{DEV_NAME}_{PACK_NAME}_2_power": STATE_UNKNOWN,
        f"{DEV_NAME}_{PACK_NAME}_2_stored_energy": STATE_UNKNOWN,
        f"{DEV_NAME}_{PACK_NAME}_2_temperature": "27.18",
        f"{DEV_NAME}_{PACK_NAME}_2_voltage": "24.56",
    }

    bms_class: Final[str] = "aiobmsble.bms.dummy_bms.BMS"
    monkeypatch.setattr(f"{bms_class}.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_class}.update", patch_update)

    config: MockConfigEntry = mock_config()
    config.add_to_hass(hass)

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    assert await hass.config_entries.async_setup(config.entry_id)
    await hass.async_block_till_done()

    assert config in hass.config_entries.async_entries()
    assert config.state is ConfigEntryState.LOADED

    data: dict[str, str] = {  # check sensors only (ignore other platforms)
        entity.entity_id: entity.state for entity in hass.states.async_all(["sensor"])
    }
    assert len(data) == len(SENSORS) + len(PACK_SENSORS) * 2
    assert (
        data
        == {
            f"{DEV_NAME}_{ATTR_LQ}": "0",
            f"{DEV_NAME}_signal_strength": STATE_UNKNOWN,
        }
        | _result_dict
    )

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=UPDATE_INTERVAL))
    await hass.async_block_till_done(wait_background_tasks=True)

    # check that link quality has been updated, since the coordinator and the LQ sensor are
    # asynchronous to each other, a race condition can happen, thus update LQ sensor again
    # to cover the case that LQ is updated before the coordinator changes the value
    lq: Final[State | None] = hass.states.get(f"{DEV_NAME}_{ATTR_LQ}")
    assert lq is not None and int(lq.state) >= 50
    await async_update_entity(hass, f"{DEV_NAME}_{ATTR_LQ}")
    await hass.async_block_till_done()

    data = {  # check sensors only (ignore other platforms)
        entity.entity_id: entity.state for entity in hass.states.async_all(["sensor"])
    }
    # check all sensor have correct updated value (translated names: EN)
    assert (
        data
        == {
            f"{DEV_NAME}_{ATTR_LQ}": "66",  # initial update + one UPDATE_INTERVAL
            f"{DEV_NAME}_signal_strength": "-61",
        }
        | _result_dict
    )

    # check that attributes to sensors were updated
    pack_states: dict[str, str] = {
        entity.entity_id: entity.state
        for entity in hass.states.async_all(["sensor"])
        if f"_{PACK_NAME}_" in entity.entity_id
    }
    assert len(pack_states) == len(PACK_SENSORS) * 2

    device_registry: dr.DeviceRegistry = dr.async_get(hass)
    parent: dr.DeviceEntry | None = device_registry.async_get_device_by_identifier(
        (DOMAIN, "cc:cc:cc:cc:cc:cc"), config.entry_id
    )
    pack_device: list[dr.ChildDeviceEntry | None] = [
        device_registry.async_get_child_device_by_identifier(
            (DOMAIN, f"cc:cc:cc:cc:cc:cc_pack_{idx}"), config.entry_id
        )
        for idx in range(1, 3)
    ]
    assert parent is not None
    pack_device_ids: set[str] = set()
    for device in pack_device:
        assert device is not None
        assert device.parent_device_id == parent.id
        pack_device_ids.add(device.id)

    entity_registry: er.EntityRegistry = er.async_get(hass)
    for entity_id in pack_states:
        assert hass.states.get(entity_id) is not None
        pack_entity: er.RegistryEntry | None = entity_registry.async_get(entity_id)
        assert pack_entity is not None
        assert pack_entity.device_id in pack_device_ids

    for sensor, attribute, value in (
        (ATTR_DELTA_VOLTAGE, ATTR_CELL_VOLTAGES, [3.1, 3, 3.123]),
        (ATTR_CURRENT, ATTR_BALANCE_CUR, [-1.234]),
        (ATTR_CURRENT, "heater_current", [2.5]),
    ):
        state: State | None = hass.states.get(f"{DEV_NAME}_{sensor}")
        assert (
            state is not None and state.attributes[attribute] == value
        ), f"failed to verify attribute {attribute} for sensor {sensor}"

    for sensor in ("highest_cell_voltage", "lowest_cell_voltage"):
        state = hass.states.get(f"{DEV_NAME}_{sensor}")
        assert state is not None and "cell_number" not in state.attributes


@pytest.mark.usefixtures(
    "enable_bluetooth", "patch_default_bleak_client", "patch_entity_enabled_default"
)  # enable bluetooth, patch bleak client and enable all sensors
async def test_problem_severity(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Test that the problem severity sensor reports the worst problem level."""

    async def patch_update(_self) -> BMSSample:
        """Patch BaseBMS.update to return problems of mixed severity."""
        return BMSSample(
            battery_level=42,
            voltage=17.0,
            problems=[
                BMSProblem(PrbType.LOW_SOC, Severity.INFO, "info"),
                BMSProblem(PrbType.CELL_IMBALANCE, Severity.WARN, "warn"),
                BMSProblem(PrbType.CELL_OV, Severity.PROTECT, "protect"),
            ],
        )

    bms_class: Final[str] = "aiobmsble.bms.dummy_bms.BMS"
    monkeypatch.setattr(f"{bms_class}.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_class}.update", patch_update)

    config: MockConfigEntry = mock_config()
    config.add_to_hass(hass)

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    assert await hass.config_entries.async_setup(config.entry_id)
    await hass.async_block_till_done()

    state: State | None = hass.states.get(f"{DEV_NAME}_problem_severity")
    assert state is not None
    assert state.state == "protect"
    assert state.attributes["options"] == [level.name.lower() for level in Severity]


@pytest.mark.usefixtures(
    "enable_bluetooth", "patch_default_bleak_client", "patch_entity_enabled_default"
)  # enable bluetooth, patch bleak client and enable all sensors
async def test_problem_description(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Test that the problem description shows the worst problem, count and sorted attributes."""

    async def patch_update(_self) -> BMSSample:
        """Patch BaseBMS.update to return problems of mixed severity."""
        return BMSSample(
            battery_level=42,
            voltage=17.0,
            problems=[
                BMSProblem(PrbType.LOW_SOC, Severity.INFO, "Low SoC"),
                BMSProblem(PrbType.CELL_IMBALANCE, Severity.WARN, "Cell imbalance"),
                BMSProblem(PrbType.CELL_OV, Severity.PROTECT, "Cell overvoltage"),
            ],
        )

    bms_class: Final[str] = "aiobmsble.bms.dummy_bms.BMS"
    monkeypatch.setattr(f"{bms_class}.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_class}.update", patch_update)

    config: MockConfigEntry = mock_config()
    config.add_to_hass(hass)

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    assert await hass.config_entries.async_setup(config.entry_id)
    await hass.async_block_till_done()

    state: State | None = hass.states.get(f"{DEV_NAME}_problem_description")
    assert state is not None
    assert state.state == "Cell overvoltage (protect) +2"
    assert state.attributes["count"] == 3
    assert [p["kind"] for p in state.attributes["problems"]] == [
        PrbType.CELL_OV.value,
        PrbType.CELL_IMBALANCE.value,
        PrbType.LOW_SOC.value,
    ]
    assert state.attributes["kinds"] == [
        PrbType.CELL_OV.value,
        PrbType.CELL_IMBALANCE.value,
        PrbType.LOW_SOC.value,
    ]


@pytest.mark.parametrize(
    ("problems", "expected"),
    [
        ([], "ok"),
        (
            [BMSProblem(PrbType.OTHER, Severity.FAULT, "x" * 300)],
            "x" * (MAX_LENGTH_STATE_STATE - len(" (fault)")) + " (fault)",
        ),
        (
            [
                BMSProblem(PrbType.OTHER, Severity.WARN, "a" * 300),
                BMSProblem(PrbType.OTHER, Severity.INFO, "b"),
            ],
            "a" * (MAX_LENGTH_STATE_STATE - len(" (warn) +1")) + " (warn) +1",
        ),
    ],
    ids=["no_problems", "single_fault_truncated", "warn_with_count_truncated"],
)
def test_problem_description_state_length(
    problems: list[BMSProblem], expected: str
) -> None:
    """Test that the problem description is never longer than the state limit."""
    state: str | None = sensor_module._problem_description(problems)
    assert state is not None
    assert state == expected
    assert len(state) <= MAX_LENGTH_STATE_STATE


@pytest.mark.usefixtures(
    "enable_bluetooth", "patch_default_bleak_client", "patch_entity_enabled_default"
)  # enable bluetooth, patch bleak client and enable all sensors
async def test_pack_data_incomplete(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Test that pack sensors become unknown if an update does not return pack data."""

    update_with_packs: bool = True

    async def patch_update(_self) -> BMSSample:
        """Patch BaseBMS.update to return pack data only on the first call."""
        sample: BMSSample = BMSSample(
            battery_level=42,
            voltage=17.0,
            current=1.5,
            temperatures=[TS(43.86)],
            cell_voltages=[3.1, 3, 3.123],
        )
        if update_with_packs:
            sample |= BMSSample(
                pack_count=1,
                packs=[
                    PackSample(
                        battery_level=1.0,
                        current=-3.14,
                        cycles=0,
                        voltage=12.34,
                        temperatures=[TS(73), TS(31.4)],
                        cell_voltages=[4.1, 4],
                    )
                ],
            )
        return sample

    pack_result: Final[dict[str, str]] = {
        f"{DEV_NAME}_{PACK_NAME}_1_battery": "1.0",
        f"{DEV_NAME}_{PACK_NAME}_1_current": "-3.14",
        f"{DEV_NAME}_{PACK_NAME}_1_cycles": "0",
        f"{DEV_NAME}_{PACK_NAME}_1_delta_cell_voltage": STATE_UNKNOWN,
        f"{DEV_NAME}_{PACK_NAME}_1_highest_cell_voltage": "4.1",
        f"{DEV_NAME}_{PACK_NAME}_1_lowest_cell_voltage": "4",
        f"{DEV_NAME}_{PACK_NAME}_1_cell_with_highest_voltage": "1",
        f"{DEV_NAME}_{PACK_NAME}_1_cell_with_lowest_voltage": "2",
        f"{DEV_NAME}_{PACK_NAME}_1_power": STATE_UNKNOWN,
        f"{DEV_NAME}_{PACK_NAME}_1_sensor_1_generic_temperature": "73.0",
        f"{DEV_NAME}_{PACK_NAME}_1_sensor_2_generic_temperature": "31.4",
        f"{DEV_NAME}_{PACK_NAME}_1_stored_energy": STATE_UNKNOWN,
        f"{DEV_NAME}_{PACK_NAME}_1_temperature": "52.2",
        f"{DEV_NAME}_{PACK_NAME}_1_voltage": "12.34",
    }

    bms_class: Final[str] = "aiobmsble.bms.dummy_bms.BMS"
    monkeypatch.setattr(f"{bms_class}.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_class}.update", patch_update)

    config: MockConfigEntry = mock_config()
    config.add_to_hass(hass)

    inject_bluetooth_service_info_bleak(hass, bt_discovery)

    assert await hass.config_entries.async_setup(config.entry_id)
    await hass.async_block_till_done()
    assert config.state is ConfigEntryState.LOADED

    def sensor_states(pack: bool) -> dict[str, str]:
        return {
            entity.entity_id: entity.state
            for entity in hass.states.async_all(["sensor"])
            if (f"_{PACK_NAME}_" in entity.entity_id) is pack
        }

    main_states: Final[dict[str, str]] = {
        f"{DEV_NAME}_{ATTR_VOLTAGE}": "17.0",
        f"{DEV_NAME}_battery": "42",
        f"{DEV_NAME}_{ATTR_TEMPERATURE}": "43.86",
        f"{DEV_NAME}_{ATTR_CURRENT}": "1.5",
    }

    for entity_id, state in main_states.items():
        entity_state = hass.states.get(entity_id)
        assert entity_state is not None
        assert entity_state.state == state
    assert sensor_states(pack=True) == pack_result

    # next update does not contain any pack data
    update_with_packs = False
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=UPDATE_INTERVAL))
    await hass.async_block_till_done(wait_background_tasks=True)

    assert config.state is ConfigEntryState.LOADED
    for entity_id, state in main_states.items():
        entity_state = hass.states.get(entity_id)
        assert entity_state is not None
        assert entity_state.state == state
    assert sensor_states(pack=True) == dict.fromkeys(pack_result, STATE_UNKNOWN)

    for entity in hass.states.async_all(["sensor"]):
        if f"_{PACK_NAME}_" in entity.entity_id:
            assert not set(entity.attributes) & {ATTR_CELL_VOLTAGES, "cell_number"}

    # pack data returns with the following update
    update_with_packs = True
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=UPDATE_INTERVAL))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sensor_states(pack=True) == pack_result


@pytest.mark.usefixtures(
    "enable_bluetooth", "patch_default_bleak_client", "patch_entity_enabled_default"
)
@pytest.mark.parametrize("fail_first", [False, True], ids=["on_init", "retry"])
async def test_limit_sensors(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    fail_first: bool,
    hass: HomeAssistant,
) -> None:
    """Test that only reported limits get sensors, also if first reported later."""

    limits: BMSLimits = {
        Limit.CELL_OVP: Threshold(trip=3.65, release=3.4, delay=1.0),
        Limit.CHARGE_UTP: Threshold(trip=0.0),
    }
    available: bool = not fail_first

    async def patch_limits(_self) -> BMSLimits:
        if not available:
            raise BMSTimeoutError
        return limits

    bms_class: Final[str] = "aiobmsble.bms.dummy_bms.BMS"
    monkeypatch.setattr(f"{bms_class}.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_class}.update", mock_update_min)
    monkeypatch.setattr(f"{bms_class}.limits", patch_limits)

    config: MockConfigEntry = mock_config()
    config.add_to_hass(hass)
    inject_bluetooth_service_info_bleak(hass, bt_discovery)
    assert await hass.config_entries.async_setup(config.entry_id)
    await hass.async_block_till_done()
    assert config.state is ConfigEntryState.LOADED

    def limit_states() -> dict[str, str]:
        return {
            entity.entity_id: entity.state
            for entity in hass.states.async_all(["sensor"])
            if entity.entity_id.endswith("_limit")
        }

    if fail_first:
        assert not limit_states()
        available = True
        async_fire_time_changed(
            hass, dt_util.utcnow() + timedelta(seconds=UPDATE_INTERVAL)
        )
        await hass.async_block_till_done(wait_background_tasks=True)

    assert limit_states() == {
        f"{DEV_NAME}_cell_overvoltage_limit": "3.65",
        f"{DEV_NAME}_charge_undertemperature_limit": "0.0",
    }
    state: State | None = hass.states.get(f"{DEV_NAME}_cell_overvoltage_limit")
    assert state is not None
    assert state.attributes["release"] == 3.4
    assert state.attributes["delay"] == 1.0
    state = hass.states.get(f"{DEV_NAME}_charge_undertemperature_limit")
    assert state is not None
    assert not {"release", "delay"} & set(state.attributes)

    bms = config.runtime_data
    bms.limits.pop(Limit.CELL_OVP)
    bms.async_update_listeners()
    await hass.async_block_till_done()

    state = hass.states.get(f"{DEV_NAME}_cell_overvoltage_limit")
    assert state is not None
    assert state.state == STATE_UNKNOWN
    assert not {"release", "delay"} & set(state.attributes)


@pytest.mark.usefixtures("enable_bluetooth", "patch_default_bleak_client")
async def test_limit_sensors_disabled_by_default(
    monkeypatch: pytest.MonkeyPatch,
    bt_discovery: BluetoothServiceInfoBleak,
    hass: HomeAssistant,
) -> None:
    """Test that all limit sensors are registered disabled."""

    async def patch_limits(_self) -> BMSLimits:
        return {limit: Threshold(trip=1.0) for limit in Limit}

    bms_class: Final[str] = "aiobmsble.bms.dummy_bms.BMS"
    monkeypatch.setattr(f"{bms_class}.device_info", mock_devinfo_min)
    monkeypatch.setattr(f"{bms_class}.update", mock_update_min)
    monkeypatch.setattr(f"{bms_class}.limits", patch_limits)

    config: MockConfigEntry = mock_config()
    config.add_to_hass(hass)
    inject_bluetooth_service_info_bleak(hass, bt_discovery)
    assert await hass.config_entries.async_setup(config.entry_id)
    await hass.async_block_till_done()

    entries: list[er.RegistryEntry] = [
        entry
        for entry in er.async_entries_for_config_entry(
            er.async_get(hass), config.entry_id
        )
        if "-limit_" in entry.unique_id
    ]
    assert len(entries) == len(Limit)
    assert all(
        entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION for entry in entries
    )


def test_cell_voltage_index_randomizes(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that tied voltage extrema can resolve to any matching cell."""
    sample = BMSSample(cell_voltages=[3.1, 3.2, 3.1, 3.2])
    random.seed(1234)  # reproducible; pick a seed that covers both outcomes

    assert {
        sensor_module._cell_voltage_index(sample, maximum=True) for _ in range(5)
    } == {2, 4}
    assert {
        sensor_module._cell_voltage_index(sample, maximum=False) for _ in range(5)
    } == {1, 3}
