"""Common fixtures for the BLE Battery Management System integration tests."""

from collections.abc import Awaitable, Buffer, Callable, Generator, Iterable
import logging
from typing import Any, Final, override
from uuid import UUID

from aiobmsble import (
    BMSConfig,
    BMSInfo,
    BMSLimits,
    BMSProblem,
    BMSSample,
    Limit,
    PrbType,
    Severity,
    Threshold,
)
from aiobmsble.bms.dummy_bms import BMS as DummyBMS
from aiobmsble.utils import available_bms
from bleak import BleakClient
from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak.backends.device import BLEDevice
from bleak.backends.service import BleakGATTServiceCollection
from bleak.exc import BleakError
from home_assistant_bluetooth import SOURCE_LOCAL, BluetoothServiceInfoBleak
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.bms_ble.binary_sensor import BINARY_SENSOR_TYPES
from custom_components.bms_ble.config_flow import ConfigFlow
from custom_components.bms_ble.const import DOMAIN
from custom_components.bms_ble.sensor import PACK_SENSOR_TYPES, SENSOR_TYPES
from tests.bluetooth import generate_advertisement_data, generate_ble_device

LOGGER: logging.Logger = logging.getLogger(__name__)
BINARY_SENSORS: Final[frozenset[str]] = frozenset(
    sensor.key for sensor in BINARY_SENSOR_TYPES
)
DISABLED_BINARY_SENSORS: Final[frozenset[str]] = frozenset(
    sensor.key
    for sensor in BINARY_SENSOR_TYPES
    if sensor.entity_registry_enabled_default is not False
)
DISABLED_SENSORS: Final[frozenset[str]] = frozenset(
    {s.key for s in SENSOR_TYPES if not s.entity_registry_enabled_default}
)
OPT_SENSORS: Final[frozenset[str]] = frozenset(
    {s.key for s in SENSOR_TYPES if s.optional}
)
PACK_SENSORS: Final[frozenset[str]] = frozenset({s.key for s in PACK_SENSOR_TYPES})
SENSORS: Final[frozenset[str]] = frozenset({s.key for s in SENSOR_TYPES})


def pytest_addoption(parser) -> None:
    """Add custom command-line option for max_examples."""
    parser.addoption(
        "--max-examples",
        action="store",
        type=int,
        default=1000,
        help="Set the maximum number of examples for Hypothesis tests.",
    )


@pytest.fixture(autouse=True)
def fail_on_custom_integration_deprecations() -> Generator[None]:
    """Fail the test if the integration triggers a deprecation report.

    Home Assistant reports deprecated or unsupported usage by custom
    integrations via the frame helper (``homeassistant.helpers.frame``) as a
    WARNING log record instead of raising - custom integrations are
    intentionally LOG-only, so pytest's ``filterwarnings`` never sees it.
    Fail the test on any such report for this integration to make the beta
    workflow red instead of the warning being noticed only in production logs.
    """

    class DeprecationCaptureHandler(logging.Handler):
        """Capture every record emitted by the frame helper logger."""

        def __init__(self) -> None:
            super().__init__()
            self.records: list[logging.LogRecord] = []

        @override
        def emit(self, record: logging.LogRecord) -> None:
            """Append the record."""
            self.records.append(record)

    handler = DeprecationCaptureHandler()
    frame_logger = logging.getLogger("homeassistant.helpers.frame")
    frame_logger.addHandler(handler)
    try:
        yield
    finally:
        frame_logger.removeHandler(handler)

    deprecations = [
        record.getMessage()
        for record in handler.records
        if "custom integration" in record.getMessage() and DOMAIN in record.getMessage()
    ]
    assert not deprecations, (
        f"'{DOMAIN}' triggered a deprecated or unsupported Home Assistant "
        f"code path (logged via homeassistant.helpers.frame):\n"
        + "\n".join(deprecations)
    )


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Auto add enable_custom_integrations."""
    return


@pytest.fixture(params=[False, True])
def bool_fixture(request: pytest.FixtureRequest) -> bool:
    """Return False, True for tests."""
    return request.param


@pytest.fixture(
    params=[
        bms.__module__.rsplit(".", 1)[-1]
        for bms in sorted(available_bms(), key=lambda bms: bms.__module__)
    ]
)
def bms_fixture(request: pytest.FixtureRequest) -> str:
    """Return all possible BMS variants."""
    return request.param


@pytest.fixture
def patch_default_bleak_client(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch BleakClient to a mock as BT is not available.

    required because BTdiscovery cannot be used to generate a BleakClient in async_setup()
    """
    monkeypatch.setattr("aiobmsble.basebms.BleakClient", MockBleakClient)


@pytest.fixture
def patch_entity_enabled_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch Entity.entity_registry_enabled_default to always return True."""

    monkeypatch.setattr(
        "homeassistant.helpers.entity.Entity.entity_registry_enabled_default",
        lambda _: True,
    )


@pytest.fixture
def bt_discovery() -> BluetoothServiceInfoBleak:
    """Return a valid Bluetooth object for testing."""
    data: Final[dict[str, Any]] = {
        "name": "SmartBat-B12345",
        "address": "cc:cc:cc:cc:cc:cc",
        "service_uuids": ["0000fff0-0000-1000-8000-00805f9b34fb"],
        "rssi": -61,
        "tx_power": -76,
    }

    return BluetoothServiceInfoBleak(
        name=data["name"],
        address=data["address"],
        device=generate_ble_device(
            address=data["address"],
            name=data["name"],
        ),
        rssi=data["rssi"],
        service_uuids=data["service_uuids"],
        manufacturer_data={},
        service_data={},
        advertisement=generate_advertisement_data(
            local_name=data["name"],
            service_uuids=data["service_uuids"],
            rssi=data["rssi"],
            tx_power=data["tx_power"],
        ),
        source=SOURCE_LOCAL,
        connectable=True,
        time=0,
        tx_power=data["tx_power"],
    )


# use inject_bluetooth_service_info
@pytest.fixture
def bt_discovery_notsupported() -> BluetoothServiceInfoBleak:
    """Return a Bluetooth object that describes a not supported device."""
    return BluetoothServiceInfoBleak(
        name="random",  # not supported name
        address="cc:cc:cc:cc:cc:cc",
        device=generate_ble_device(
            address="cc:cc:cc:cc:cc:cc",
            name="random",
        ),
        rssi=-61,
        service_uuids=[
            "b42e1c08-ade7-11e4-89d3-123b93f75cba",
        ],
        manufacturer_data={},
        service_data={},
        advertisement=generate_advertisement_data(local_name="random"),
        source="local",
        connectable=True,
        time=0,
        tx_power=-76,
    )


def mock_config(
    bms: str = "dummy_bms",
    unique_id: str | None = "cc:cc:cc:cc:cc:cc",
    options: dict[str, str] | None = None,
) -> MockConfigEntry:
    """Return a Mock of the HA entity config (latest version)."""
    return MockConfigEntry(
        data={"type": f"aiobmsble.bms.{bms}"},
        domain=DOMAIN,
        minor_version=ConfigFlow.MINOR_VERSION,
        options=options,
        unique_id=unique_id,
        title=f"config_test_{bms}",
        version=ConfigFlow.VERSION,
    )


@pytest.fixture(params=["OGTBms", "DalyBms"])
def mock_config_v0_1(
    request: pytest.FixtureRequest, unique_id: str = "cc:cc:cc:cc:cc:cc"
) -> MockConfigEntry:
    """Return a Mock of the HA entity config v0.1."""
    return MockConfigEntry(
        domain=DOMAIN,
        version=0,
        minor_version=1,
        unique_id=unique_id,
        data={"type": request.param},
        title="ogt_bms_v0_1",
    )


def mock_config_v1_0(bms: str, unique_id: str = "cc:cc:cc:cc:cc:cc") -> MockConfigEntry:
    """Return a Mock of the HA entity config v1.0."""
    return MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=0,
        unique_id=unique_id,
        data={"type": f"custom_components.bms_ble.plugins.{bms}"},
        title=f"config_test_{bms}",
    )


def mock_config_v2_0(bms: str, unique_id: str = "cc:cc:cc:cc:cc:cc") -> MockConfigEntry:
    """Return a Mock of the HA entity config v2.0."""
    return MockConfigEntry(
        domain=DOMAIN,
        version=2,
        minor_version=0,
        unique_id=unique_id,
        data={"type": f"aiobmsble.bms.{bms}"},
        title=f"config_test_{bms}",
    )


class MockBMS(DummyBMS):
    """Mock Battery Management System."""

    _exception: Exception | None = None
    _ret_value: BMSSample = BMSSample(voltage=13, current=1.7, cycle_charge=19, cycles=23)

    @override
    async def _update(self) -> BMSSample:
        """Update battery status information."""
        if self._exception:
            raise self._exception

        return self._ret_value


def mock_bms(
    exc: Exception | None = None, ret_value: BMSSample | None = None
) -> MockBMS:
    """Return a MockBMS that raises `exc` or returns `ret_value` on update."""
    bms = MockBMS(
        generate_ble_device(address="", details={"path": None}),
        config=BMSConfig(keep_alive=True),
    )
    LOGGER.debug("%s init(), Test except: %s", MockBMS.bms_descr(), str(exc))
    bms._exception = exc
    if ret_value is not None:
        bms._ret_value = ret_value  # set fixed values for dummy battery
    return bms


class MockBleakClient(BleakClient):
    """Mock bleak client."""

    def __init__(
        self,
        address_or_ble_device: BLEDevice,
        disconnected_callback: Callable[[BleakClient], None] | None,
        services: Iterable[str] | None = None,
        **kwargs,
    ) -> None:
        """Mock init."""
        LOGGER.debug("MockBleakClient init")
        super().__init__(
            address_or_ble_device.address
        )  # call with address to avoid backend resolving
        self._connected: bool = False
        self._notify_callback: (
            Callable[[BleakGATTCharacteristic, bytearray], Awaitable[None] | None]
            | None
        ) = None
        self._disconnect_callback: Callable[[BleakClient], None] | None = (
            disconnected_callback
        )
        self._ble_device: BLEDevice = address_or_ble_device
        self._services: Iterable[str] | None = services

    @property
    @override
    def address(self) -> str:
        """Return device address."""
        return self._ble_device.address

    @property
    @override
    def is_connected(self) -> bool:
        """Mock connected."""
        return self._connected

    @property
    @override
    def services(self) -> BleakGATTServiceCollection:
        """Mock GATT services."""
        return BleakGATTServiceCollection()

    @override
    async def connect(self, *_args, **_kwargs) -> None:
        """Mock connect."""
        assert not self._connected, "connect called, but client already connected."
        LOGGER.debug("MockBleakClient connecting %s", self._ble_device.address)
        self._connected = True

    @override
    async def start_notify(
        self,
        char_specifier: BleakGATTCharacteristic | int | str | UUID,
        callback: Callable[
            [BleakGATTCharacteristic, bytearray], Awaitable[None] | None
        ],
        **kwargs,
    ) -> None:
        """Mock start_notify."""
        LOGGER.debug("MockBleakClient start_notify for %s", char_specifier)
        assert self._connected, "start_notify called, but client not connected."
        self._notify_callback = callback

    @override
    async def write_gatt_char(
        self,
        char_specifier: BleakGATTCharacteristic | int | str | UUID,
        data: Buffer,
        response: bool | None = None,
    ) -> None:
        """Mock write GATT characteristics."""
        LOGGER.debug(
            "MockBleakClient write_gatt_char %s, data: %s", char_specifier, data
        )
        assert self._connected, "write_gatt_char called, but client not connected."

    @override
    async def read_gatt_char(
        self,
        char_specifier: BleakGATTCharacteristic | int | str | UUID,
        **kwargs,
    ) -> bytearray:
        """Mock read GATT characteristics."""
        LOGGER.debug("MockBleakClient read_gatt_char %s", char_specifier)
        assert self._connected, "read_gatt_char called, but client not connected."
        return bytearray()

    @override
    async def disconnect(self) -> None:
        """Mock disconnect."""

        LOGGER.debug("MockBleakClient disconnecting %s", self._ble_device.address)
        self._connected = False
        if self._disconnect_callback is not None:
            self._disconnect_callback(self)


async def mock_update_min(_self) -> BMSSample:
    """Minimal version of a BMS update to mock initial coordinator update."""
    return BMSSample(voltage=12.3, battery_charging=False)


async def mock_update_full(self) -> BMSSample:
    """Include optional sensors for BMS update to mock initial coordinator update."""
    return await mock_update_min(self) | BMSSample(
        problem=False,
        problems=[BMSProblem(PrbType.OTHER, Severity.INFO, "mock_problem")],
        balancer=False,
        battery_charging=True,
        battery_health=73,
        cell_voltages=[3.1, 3.2, 3.3, 3.4],
        charge_mosfet=False,
        design_capacity=173,
        discharge_mosfet=False,
        heater=False,
    )

async def mock_limits(_self) -> BMSLimits:
    """Return mocked BMS limits."""
    return BMSLimits({Limit.CELL_OVP: Threshold(trip=3.65)})

async def mock_exception(_self) -> BMSSample:
    """Failing version of a BMS update to mock initial coordinator update."""
    raise BleakError


async def mock_devinfo_min(_self) -> BMSInfo:
    """Minimal version of a BMS device info to mock initial coordinator update."""
    return {"manufacturer": "Mock manufacturer"}
