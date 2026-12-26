"""Platform for sensor integration."""

from collections.abc import Callable
from dataclasses import replace
from functools import cached_property
from random import choice
from statistics import fmean
from typing import Any, Final, Literal, cast, override

from aiobmsble import BMSProblem, BMSSample, Limit, PackSample, Severity, TSKind

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    ATTR_BATTERY_LEVEL,
    ATTR_TEMPERATURE,
    ATTR_VOLTAGE,
    MATCH_ALL,
    MAX_LENGTH_STATE_STATE,
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    STATE_OK,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import ChildDeviceInfo, format_mac
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import BTBmsConfigEntry
from .const import (
    ATTR_BALANCE_CUR,
    ATTR_BATTERY_HEALTH,
    ATTR_CELL_VOLTAGES,
    ATTR_CURRENT,
    ATTR_CYCLE_ENRG,
    ATTR_CYCLES,
    ATTR_DELTA_VOLTAGE,
    ATTR_DESIGN_CAP,
    ATTR_HEATER_CURRENT,
    ATTR_LQ,
    ATTR_MAX_VOLTAGE,
    ATTR_MAX_VOLTAGE_IDX,
    ATTR_MIN_VOLTAGE,
    ATTR_MIN_VOLTAGE_IDX,
    ATTR_POWER,
    ATTR_PROBLEM_DESCRIPTION,
    ATTR_PROBLEM_KINDS,
    ATTR_PROBLEM_SEVERITY,
    ATTR_PROBLEMS,
    ATTR_RSSI,
    ATTR_RUNTIME,
    DOMAIN,
    LOGGER,
)
from .coordinator import BTBmsCoordinator

PARALLEL_UPDATES = 0


class BmsEntityDescription(SensorEntityDescription, frozen_or_thawed=True):
    """Describes BMS sensor entity."""

    attr_fn: Callable[[BMSSample | PackSample], dict[str, list[int | float]] | None] = (
        lambda data: None
    )
    data_key: str | None = None
    entity_type: Literal["bms", "rssi", "lq", "problem_description"] = "bms"
    optional: bool = False
    value_fn: Callable[[BMSSample | PackSample], float | int | str | None]


SENSOR_TYPES: Final[list[BmsEntityDescription]] = [
    BmsEntityDescription(
        device_class=SensorDeviceClass.VOLTAGE,
        key=ATTR_VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.get("voltage"),
    ),
    BmsEntityDescription(
        device_class=SensorDeviceClass.BATTERY,
        key=ATTR_BATTERY_LEVEL,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery_level"),
    ),
    BmsEntityDescription(
        key=ATTR_BATTERY_HEALTH,
        native_unit_of_measurement=PERCENTAGE,
        optional=True,
        state_class=SensorStateClass.MEASUREMENT,
        translation_key=ATTR_BATTERY_HEALTH,
        value_fn=lambda data: data.get("battery_health"),
    ),
    BmsEntityDescription(
        device_class=SensorDeviceClass.TEMPERATURE,
        key=ATTR_TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: (
            fmean(s.value for s in ([t for t in temps if t.kind == TSKind.CELL] or temps))
            if (temps := data.get("temperatures"))
            else None
        ),
    ),
    BmsEntityDescription(
        attr_fn=lambda data: cast(
            dict[str, list[int | float]],
            (
                (
                    {ATTR_BALANCE_CUR: [data.get("balance_current", 0.0)]}
                    if "balance_current" in data
                    else {}
                )
                | (
                    {ATTR_HEATER_CURRENT: [data.get("heater_current", 0.0)]}
                    if "heater_current" in data
                    else {}
                )
            ),
        ),
        device_class=SensorDeviceClass.CURRENT,
        key=ATTR_CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        translation_key=ATTR_CURRENT,
        value_fn=lambda data: data.get("current"),
    ),
    BmsEntityDescription(
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        key=ATTR_CYCLE_ENRG,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.get("cycle_energy"),
    ),
    BmsEntityDescription(
        key=ATTR_CYCLES,
        state_class=SensorStateClass.TOTAL_INCREASING,
        translation_key=ATTR_CYCLES,
        value_fn=lambda data: data.get("cycles"),
    ),
    BmsEntityDescription(
        entity_category=EntityCategory.DIAGNOSTIC,
        key=ATTR_DESIGN_CAP,
        native_unit_of_measurement="Ah",
        optional=True,
        state_class=SensorStateClass.MEASUREMENT,
        translation_key=ATTR_DESIGN_CAP,
        value_fn=lambda data: data.get("design_capacity"),
    ),
    BmsEntityDescription(
        device_class=SensorDeviceClass.POWER,
        key=ATTR_POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.get("power"),
    ),
    BmsEntityDescription(
        device_class=SensorDeviceClass.DURATION,
        key=ATTR_RUNTIME,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        translation_key=ATTR_RUNTIME,
        value_fn=lambda data: cast(float | int | str | None, data.get("runtime")),
    ),
    BmsEntityDescription(
        attr_fn=lambda data: (
            {ATTR_CELL_VOLTAGES: data.get("cell_voltages", [])}
            if ATTR_CELL_VOLTAGES in data
            else {}
        ),
        device_class=SensorDeviceClass.VOLTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        key=ATTR_DELTA_VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        translation_key=ATTR_DELTA_VOLTAGE,
        value_fn=lambda data: data.get("delta_cell_voltage"),
    ),
    BmsEntityDescription(
        data_key=ATTR_CELL_VOLTAGES,
        device_class=SensorDeviceClass.VOLTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        key=ATTR_MAX_VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        optional=True,  # n/a on parent if child devices
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        translation_key=ATTR_MAX_VOLTAGE,
        value_fn=lambda data: (
            max(cells) if (cells := data.get("cell_voltages", [])) else None
        ),
    ),
    BmsEntityDescription(
        data_key=ATTR_CELL_VOLTAGES,
        device_class=SensorDeviceClass.VOLTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        key=ATTR_MIN_VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        optional=True,  # n/a on parent if child devices
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        translation_key=ATTR_MIN_VOLTAGE,
        value_fn=lambda data: (
            min(cells) if (cells := data.get("cell_voltages", [])) else None
        ),
    ),
    BmsEntityDescription(
        data_key=ATTR_CELL_VOLTAGES,
        device_class=SensorDeviceClass.ENUM,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        key=ATTR_MAX_VOLTAGE_IDX,
        optional=True,  # n/a on parent if child devices
        translation_key=ATTR_MAX_VOLTAGE_IDX,
        value_fn=lambda data: _cell_voltage_index(data, maximum=True),
    ),
    BmsEntityDescription(
        data_key=ATTR_CELL_VOLTAGES,
        device_class=SensorDeviceClass.ENUM,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        key=ATTR_MIN_VOLTAGE_IDX,
        optional=True,  # n/a on parent if child devices
        translation_key=ATTR_MIN_VOLTAGE_IDX,
        value_fn=lambda data: _cell_voltage_index(data, maximum=False),
    ),
    BmsEntityDescription(
        data_key=ATTR_PROBLEMS,
        device_class=SensorDeviceClass.ENUM,
        entity_category=EntityCategory.DIAGNOSTIC,
        key=ATTR_PROBLEM_SEVERITY,
        optional=True,
        options=[level.name.lower() for level in Severity],
        translation_key=ATTR_PROBLEM_SEVERITY,
        value_fn=lambda data: (
            max(
                (p.level for p in cast(list[BMSProblem], data.get("problems", []))),
                default=Severity.OK,
            ).name.lower()
            if "problems" in data
            else None
        ),
    ),
    BmsEntityDescription(
        entity_category=EntityCategory.DIAGNOSTIC,
        key=ATTR_PROBLEM_DESCRIPTION,
        data_key=ATTR_PROBLEMS,
        entity_type="problem_description",
        optional=True,
        translation_key=ATTR_PROBLEM_DESCRIPTION,
        value_fn=lambda data: _problem_description(
            cast(list[BMSProblem] | None, data.get("problems"))
        ),
    ),
    BmsEntityDescription(
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        entity_type="rssi",
        key=ATTR_RSSI,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        translation_key=ATTR_RSSI,
        value_fn=lambda data: None,
    ),
    BmsEntityDescription(
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        entity_type="lq",
        key=ATTR_LQ,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        translation_key=ATTR_LQ,
        value_fn=lambda data: None,
    ),
]

PACK_SENSOR_TYPES: Final[list[BmsEntityDescription]] = [
    descr
    for descr in SENSOR_TYPES
    if descr.key
    not in (
        ATTR_LQ,
        ATTR_PROBLEM_SEVERITY,
        ATTR_PROBLEM_DESCRIPTION,
        ATTR_RSSI,
        ATTR_RUNTIME,
    )
]


def _limit_description(
    limit: Limit,
    device_class: SensorDeviceClass,
    unit: str,
    precision: int,
) -> SensorEntityDescription:
    return SensorEntityDescription(
        device_class=device_class,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        key=f"limit_{limit.value}",
        native_unit_of_measurement=unit,
        suggested_display_precision=precision,
        translation_key=f"limit_{limit.value}",
    )


LIMIT_SENSOR_TYPES: Final[dict[Limit, SensorEntityDescription]] = {
    limit: _limit_description(limit, device_class, unit, precision)
    for limits, device_class, unit, precision in (
        (
            (Limit.CELL_OVP, Limit.CELL_UVP),
            SensorDeviceClass.VOLTAGE,
            UnitOfElectricPotential.VOLT,
            3,
        ),
        (
            (Limit.PACK_OVP, Limit.PACK_UVP),
            SensorDeviceClass.VOLTAGE,
            UnitOfElectricPotential.VOLT,
            1,
        ),
        (
            (Limit.CHARGE_OCP, Limit.DISCHARGE_OCP),
            SensorDeviceClass.CURRENT,
            UnitOfElectricCurrent.AMPERE,
            1,
        ),
        (
            (
                Limit.CHARGE_OTP,
                Limit.CHARGE_UTP,
                Limit.DISCHARGE_OTP,
                Limit.DISCHARGE_UTP,
                Limit.FET_OTP,
                Limit.FET_UTP,
            ),
            SensorDeviceClass.TEMPERATURE,
            UnitOfTemperature.CELSIUS,
            1,
        ),
    )
    for limit in limits
}


def _problem_description(problems: list[BMSProblem] | None) -> str | None:
    """Return the worst problem with its level and a count of others, within the state limit."""
    if problems is None:
        return None
    if not problems:
        return STATE_OK
    ordered: Final = sorted(problems, key=lambda p: p.level, reverse=True)
    worst: Final = ordered[0]
    suffix: Final = f" ({worst.level.name.lower()})" + (
        f" +{len(ordered) - 1}" if len(ordered) > 1 else ""
    )
    text: Final[str] = worst.text
    return text[: MAX_LENGTH_STATE_STATE - len(suffix)] + suffix


def _cell_voltage_index(data: BMSSample | PackSample, *, maximum: bool) -> int | None:
    """Return a 1-based index for a randomly selected cell at the voltage extreme."""
    if not (cells := data.get("cell_voltages")):
        return None
    extreme = max(cells) if maximum else min(cells)
    return choice([i for i, v in enumerate(cells) if v == extreme]) + 1


def _gen_temperature_sensors(
    bms: BTBmsCoordinator,
    descr: BmsEntityDescription,
    mac: str,
    pack_idx: int = -1,
    entry_id: str = "",
) -> list[BMSSensor]:
    if (
        not (
            temp_sensors := (
                bms.data.get("temperatures")
                if pack_idx == -1
                else bms.data.get("packs", [])[pack_idx - 1].get("temperatures")
            )
        )
        or len(temp_sensors) < 2
    ):
        return []

    sensors: list[BMSSensor] = []
    for idx in range(1, len(temp_sensors) + 1):
        sensor = temp_sensors[idx - 1]

        def value_fn(data: BMSSample | PackSample, temp_idx: int = idx - 1) -> float:
            return float(data.get("temperatures", [])[temp_idx].value)

        sensor_descr = replace(
            descr,
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
            key=descr.key + f"-probe-{idx}-{sensor.kind.name}",
            translation_key=descr.key + f"_{sensor.kind.name}".lower(),
            translation_placeholders={"id": str(idx)},
            value_fn=value_fn,
        )
        sensors.append(
            PackSensor(bms, sensor_descr, mac, pack_idx, entry_id)
            if pack_idx != -1
            else BMSSensor(bms, sensor_descr, mac)
        )

    return sensors


async def async_setup_entry(
    _hass: HomeAssistant,
    config_entry: BTBmsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add sensors for passed config_entry in Home Assistant."""

    bms: Final = config_entry.runtime_data
    mac: Final = format_mac(config_entry.unique_id)
    entities: list[SensorEntity] = []
    entity_types: Final = {
        "rssi": RSSISensor,
        "lq": LQSensor,
        "problem_description": ProblemDescrSensor,
    }
    for descr in SENSOR_TYPES:
        if descr.optional and (descr.data_key or descr.key) not in bms.data:
            continue
        if descr.key == ATTR_TEMPERATURE:
            entities.extend(_gen_temperature_sensors(bms, descr, mac))
        entity_type = entity_types.get(descr.entity_type, BMSSensor)
        entities.append(entity_type(bms, descr, mac))

    pack_sensors: list[SensorEntity] = []
    for pack_idx, pack in enumerate(bms.data.get("packs", []), start=1):
        for descr in PACK_SENSOR_TYPES:
            if descr.optional and (descr.data_key or descr.key) not in pack:
                continue
            if descr.key == ATTR_TEMPERATURE:
                pack_sensors.extend(
                    _gen_temperature_sensors(
                        bms, descr, mac, pack_idx, config_entry.entry_id
                    )
                )
            pack_sensors.append(
                PackSensor(bms, descr, mac, pack_idx, config_entry.entry_id)
            )

    async_add_entities(entities + pack_sensors)

    added_limits: set[Limit] = set()

    @callback
    def add_limit_sensors() -> None:
        """Add sensors for limits reported for the first time."""
        if new_limits := (bms.limits.keys() & LIMIT_SENSOR_TYPES.keys()) - added_limits:
            added_limits.update(new_limits)
            async_add_entities(
                LimitSensor(bms, descr, mac, limit)
                for limit, descr in LIMIT_SENSOR_TYPES.items()
                if limit in new_limits
            )

    add_limit_sensors()
    config_entry.async_on_unload(bms.async_add_listener(add_limit_sensors))


class BMSSensor(CoordinatorEntity[BTBmsCoordinator], SensorEntity):
    """The generic BMS sensor implementation."""

    _unrecorded_attributes: frozenset[str] = frozenset({MATCH_ALL})
    _attr_has_entity_name = True
    entity_description: BmsEntityDescription

    def __init__(
        self, bms: BTBmsCoordinator, descr: BmsEntityDescription, unique_id: str
    ) -> None:
        """Initialize the BMS sensor."""
        self._attr_unique_id = f"{DOMAIN}-{unique_id}-{descr.key}"
        self._attr_device_info = bms.device_info
        self.entity_description = descr
        super().__init__(bms)

    @property
    @override
    def extra_state_attributes(self) -> dict[str, list[int | float]] | None:
        """Return entity specific state attributes, e.g. cell voltages."""
        return self.entity_description.attr_fn(self.coordinator.data)

    @property
    @override
    def native_value(self) -> int | float | str | None:
        """Return the sensor value."""
        return (
            self.entity_description.value_fn(self.coordinator.data)
            if self.coordinator.data
            else None
        )


class ProblemDescrSensor(BMSSensor):
    """Description of all reported problems, worst first."""

    _unrecorded_attributes: frozenset[str] = frozenset(
        {ATTR_PROBLEMS, ATTR_PROBLEM_KINDS}
    )

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the count, the ordered problem list and the distinct problem kinds."""
        ordered: Final = sorted(
            self.coordinator.data.get("problems", []),
            key=lambda p: p.level,
            reverse=True,
        )
        return {
            "count": len(ordered),
            ATTR_PROBLEMS: [
                {
                    "kind": p.kind.value,
                    "level": p.level.name.lower(),
                    "text": p.text,
                }
                for p in ordered
            ],
            ATTR_PROBLEM_KINDS: list(dict.fromkeys(p.kind.value for p in ordered)),
        }


class PackSensor(BMSSensor):
    """A sensor belonging to one battery pack child device."""

    def __init__(
        self,
        bms: BTBmsCoordinator,
        descr: BmsEntityDescription,
        unique_id: str,
        pack_index: int,
        config_entry_id: str,
    ) -> None:
        """Initialize a pack sensor."""
        super().__init__(bms, descr, unique_id)
        self._attr_unique_id = f"{DOMAIN}-{unique_id}-pack-{pack_index}-{descr.key}"
        self._pack_index = pack_index
        self._config_entry_id = config_entry_id
        # identifiers are always set by the coordinator constructor
        identifiers = cast(set[tuple[str, str]], bms.device_info.identifiers)
        self._parent_identifier = next(
            identifier for domain, identifier in identifiers if domain == DOMAIN
        )

    def _pack_data(self) -> PackSample | None:
        packs = self.coordinator.data.get("packs", [])
        return packs[self._pack_index - 1] if len(packs) >= self._pack_index else None

    @property
    @override
    def extra_state_attributes(self) -> dict[str, list[int | float]] | None:
        """Return pack-specific state attributes."""
        pack = self._pack_data()
        return self.entity_description.attr_fn(pack) if pack is not None else None

    @property
    @override
    def native_value(self) -> int | float | str | None:
        """Return the pack sensor value."""
        pack = self._pack_data()
        return self.entity_description.value_fn(pack) if pack is not None else None

    @cached_property
    @override
    def device_info(self) -> ChildDeviceInfo:
        """Return child-device information for this battery pack."""
        identifiers = {(DOMAIN, f"{self._parent_identifier}_pack_{self._pack_index}")}
        parent_device_id = dr.async_get_device_id_by_identifier(
            self.hass,
            (DOMAIN, self._parent_identifier),
            config_entry_id=self._config_entry_id,
        )
        return ChildDeviceInfo(
            identifiers=identifiers,
            translation_key="pack",
            translation_placeholders={"id": str(self._pack_index)},
            parent_device_id=parent_device_id,
        )


class LimitSensor(CoordinatorEntity[BTBmsCoordinator], SensorEntity):
    """A protection threshold configured in the BMS."""

    _unrecorded_attributes: frozenset[str] = frozenset({MATCH_ALL})
    _attr_has_entity_name = True

    def __init__(
        self,
        bms: BTBmsCoordinator,
        descr: SensorEntityDescription,
        unique_id: str,
        limit: Limit,
    ) -> None:
        """Initialize the limit sensor."""
        self._attr_unique_id = f"{DOMAIN}-{unique_id}-{descr.key}"
        self._attr_device_info = bms.device_info
        self.entity_description = descr
        self._limit: Final = limit
        super().__init__(bms)

    @property
    @override
    def native_value(self) -> float | None:
        """Return the trip point."""
        threshold = self.coordinator.limits.get(self._limit)
        return threshold.trip if threshold else None

    @property
    @override
    def extra_state_attributes(self) -> dict[str, float]:
        """Return release point and trip delay, if reported."""
        if not (threshold := self.coordinator.limits.get(self._limit)):
            return {}
        return {
            key: value
            for key, value in (
                ("release", threshold.release),
                ("delay", threshold.delay),
            )
            if value is not None
        }


class RSSISensor(SensorEntity):
    """The Bluetooth RSSI sensor."""

    LIMIT: Final = 127  # limit to +/- this range
    _attr_has_entity_name = True

    def __init__(
        self, bms: BTBmsCoordinator, descr: SensorEntityDescription, unique_id: str
    ) -> None:
        """Initialize the BMS sensor."""

        self._attr_unique_id = f"{DOMAIN}-{unique_id}-{descr.key}"
        self._attr_device_info = bms.device_info
        self.entity_description = descr
        self._bms: Final = bms

    async def async_update(self) -> None:
        """Update RSSI sensor value."""

        self._attr_native_value = (
            max(min(self._bms.rssi, self.LIMIT), -self.LIMIT)
            if self._bms.rssi is not None
            else -self.LIMIT
        )
        self._attr_available = self._bms.rssi is not None

        LOGGER.debug("%s: RSSI value: %i dBm", self._bms.name, self._attr_native_value)


class LQSensor(SensorEntity):
    """The BMS link quality sensor."""

    _attr_has_entity_name = True
    _attr_available = True  # always available
    _attr_native_value = 0

    def __init__(
        self, bms: BTBmsCoordinator, descr: SensorEntityDescription, unique_id: str
    ) -> None:
        """Initialize the BMS link quality sensor."""

        self._attr_unique_id = f"{DOMAIN}-{unique_id}-{descr.key}"
        self._attr_device_info = bms.device_info
        self.entity_description = descr
        self._bms: Final = bms

    async def async_update(self) -> None:
        """Update BMS link quality sensor value."""

        self._attr_native_value = self._bms.link_quality

        LOGGER.debug("%s: Link quality: %i %%", self._bms.name, self._attr_native_value)
