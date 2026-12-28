"""Constants for the BLE Battery Management System integration."""

from enum import StrEnum
import logging
from typing import Final

DOMAIN: Final = "bms_ble"
LOGGER: Final[logging.Logger] = logging.getLogger(__package__)
LOW_RSSI: Final[int] = -75  # dBm considered low signal strength
UPDATE_INTERVAL: Final[int] = 30  # [s]
CONF_KEEP_ALIVE: Final[str] = "keep_alive"
CONF_ADVANCED_OPTIONS: Final[str] = "advanced_options"


# values are part of unique IDs, translation keys and attributes (do not change)
class BmsBinarySensorKey(StrEnum):
    """Keys of BMS binary sensor entities."""

    BALANCER = "balancer"  # [bool]
    CHARGE_MOSFET = "charge_mosfet"  # [bool]
    DISCHARGE_MOSFET = "discharge_mosfet"  # [bool]
    HEATER = "heater"  # [bool]
    PROBLEM = "problem"  # [bool]


class BmsSensorKey(StrEnum):
    """Keys of BMS sensor entities."""

    BATTERY_HEALTH = "battery_health"  # [%]
    CURRENT = "current"  # [A]
    CYCLE_ENERGY = "cycle_energy"  # [Wh]
    CYCLES = "cycles"  # [#]
    DELTA_CELL_VOLTAGE = "delta_cell_voltage"  # [V]
    DESIGN_CAPACITY = "design_capacity"  # [Ah]
    LINK_QUALITY = "link_quality"  # [%]
    MAX_CELL_VOLTAGE = "max_cell_voltage"  # [V]
    MAX_CELL_VOLTAGE_INDEX = "max_cell_voltage_index"  # [#]
    MIN_CELL_VOLTAGE = "min_cell_voltage"  # [V]
    MIN_CELL_VOLTAGE_INDEX = "min_cell_voltage_index"  # [#]
    POWER = "power"  # [W]
    PROBLEM_DESCRIPTION = "problem_description"  # [str]
    PROBLEM_SEVERITY = "problem_severity"  # [enum]
    RSSI = "rssi"  # [dBm]
    RUNTIME = "runtime"  # [s]


class BmsEntityStateAttribute(StrEnum):
    """Extra state attributes of BMS entities."""

    BALANCE_CURRENT = "balance_current"  # [list[A]]
    BALANCING_CELLS = "balancing_cells"  # [bitmask str]
    BATTERY_MODE = "battery_mode"  # [str]
    CELL_VOLTAGES = "cell_voltages"  # [list[V]]
    HEATER_CURRENT = "heater_current"  # [list[A]]
    PROBLEM_CODE = "problem_code"  # [str]
    PROBLEM_KINDS = "kinds"  # [list[str]]
    PROBLEMS = "problems"  # [list[dict]]
