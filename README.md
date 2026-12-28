# <img src="https://github.com/patman15/BMS_BLE-HA/assets/14628713/0ee84af9-300a-4a26-a098-26954a46ec36" width="32" height="32"> BLE Battery Management Systems for Home Assistant

[![GitHub Release][releases-shield]][releases]
[![License][license-shield]](LICENSE)
[![Effort][effort-shield]](https://buymeacoffee.com/patman15)
[![Marketplace][install-shield]](https://my.home-assistant.io/redirect/config_flow_start/?domain=bms_ble)

This integration allows you to monitor Bluetooth Low Energy (BLE) battery management systems (BMS) from within [Home Assistant](https://www.home-assistant.io/). After installation, no configuration is required. You can use the [ESPHome Bluetooth proxy][btproxy-url] to extend the Bluetooth coverage range. By using standard dashboard cards, it is easy to visualize the current state of remote batteries.

<img width="702" height="350" alt="bms_ble" src="https://github.com/user-attachments/assets/69e4dccb-8cc4-43e3-ad86-83c70ed4ffb7" />

* [Features](#features)
* [Installation](#installation)
* [Removing the Integration](#removing-the-integration)
* [Troubleshooting](#troubleshooting)
    * [Known Issues](#known-issues)
    * [Device is not Recognized](#if-your-device-is-not-recognized--initialized)
    * [Support Issues](#in-case-you-have-troubles-youd-like-to-have-help-with)
* [Energy Dashboard Integration](#energy-dashboard-integration)
* [FAQ](#faq)
* [Outlook](#outlook)
* [Thanks to](#thanks-to)
* [References](#references)

## Features
- Zero configuration
- Auto detects compatible batteries
- Supports [ESPHome Bluetooth proxy][btproxy-url]
- Any number of batteries in parallel
- Native Home Assistant integration (works with all [HA installation methods](https://www.home-assistant.io/installation/#advanced-installation-methods))
- Readout of individual cell voltages to be able to judge battery health
- 100% test coverage

### Supported Devices
- 123\\SmartBMS gen3 (show up as `123\SmartBMS`)
- ABC/SOK BMS (show up as `ABC-`&#x2026;, `SOK-`&#x2026;)
- Allpowers power station
- ANT BMS (show up as `ANT-BLE`&#x2026;)
- Buknuwo batteries (show up as `CDZG`&#x2026;), MEYULMOL batteries (show up as `MEY-`&#x2026;)
- CBT Power BMS, Creabest batteries
- D-powercore BMS (show up as `DXB-`&#x2026;), Fliteboard batteries (show up as `TBA-`&#x2026;)
- Daly BMS (show up as `DL-`&#x2026;)
    - 100Balance BMS
    - Bulltron batteries
- Daren BMS (show up as `DWF`&#x2026;), JBD with modified FW
- Dometic Büttner Tempra batteries
- E&J Pro BMS (show up as `EJ`&#x2026;)
- E&J Technology BMS (show up as `libatt`&#x2026;)
    - AG Automotive batteries (show up as `AG...L`&#x2026;)
    - Chins batteries (show up as `G-..V...Ah`&#x2026;)
    - Elektronicx batteries (show up as `LT-`&#x2026;)
    - Lithtech batteries (show up as `LT-12V-`&#x2026; or `L-12V`&#x2026;)
    - Meritsun, PowerBoozt, Supervolt v1 (show up as `SV12V`&#x2026;), and Volthium (show up as `V-12V`&#x2026;) batteries
- ECO-WORTHY + BW02 adapter (show up as `ECO-WORTHY`&#x2026;)
    - DCHOUSE batteries (show up as `DCHOUSE`&#x2026;)
- Ective, Startcraft, Topband batteries (show up as `$PFLAC`&#x2026;, `NWJ20`&#x2026;, `ZM20`&#x2026;)
- EG4 LL BMS
    - Sungold batteries
- Eleksol batteries
- Epoch Pro BMS
- Felicity ESS (show up as `F10`&#x2026;) and FLB batteries (show up as `F07`&#x2026;)
- Gobel Power BMS (show up as `BMS-`&#x2026;)
    - Dyness AR1.2, Dyness AR2.5
- HumsiENK Smart BMS (show up as `HS`&#x2026;)
    - ECO-WORTHY (show up as `ECO....`)
- JBD BMS, Jiabaida, Xiaoxiang (show up as `JBD-`&#x2026;)
    - accurat batteries, Aolithium batteries, BasenGreen, Bulltron, CHINS, Cloud Energy, DCHOUSE, ECO-WORTHY, Epoch batteries
    - Eleksol, Elfhub, Fogstar, Fritz Berger, JavaEnegy, LANPWR, Liontron, Lossigy, Norström, OGRPHY, Perfektium, RVPOWER, Ultimatron batteries
    - SBL batteries (show up as `SBL-`&#x2026;), Supervolt v3 batteries (show up as `SX1`&#x2026;), Supervolt Jumbo (show up as `SJ-`&#x2026;), Titan batteries (show up as `TITAN-`&#x2026;)
    - Vanvolt batteries (show up as `Vanvolt+`&#x2026;), Vatrer batteries
- JK BMS, Jikong, (HW version &ge; 6 required)
- KS48x00 series BMS (show up as `BL-`&#x2026;, `HSKS-`&#x2026; or `KS-`&#x2026;)
    - BEMORY, Braun Power batteries
    - Docan Energy/power, Vanvolt Arctic Pro, VoltPolska batteries
- LiPower BMS
    - Ective batteries, Ective BM X monitor
- Lithionics NeverDie smart BMS (show up as `Li.-`&#x2026;)
- NEEY balancer (4th gen) (show up as `GW-24S`&#x2026;), NEEY BMS v2
- Offgridtec LiFePo4 Smart Pro: type A & B (show up as `SmartBat-A`&#x2026; or `SmartBat-B`&#x2026;)
- PaceEX BMS (show up as `PC-`&#x2026;)
- Pro BMS Smart Shunt
    - Foxwell BT630
    - Leagend CM100
- Pylontech RT series batteries (show up as `RT12`&#x2026;, `RT24`&#x2026;, `RT48`&#x2026;)
- Redodo BMS
    - ECO-WORTHY (show up as `T-12`&#x2026; or `T-24`&#x2026;), LiTime, Power Queen, Starry Sea batteries `S-*`&#x2026; or `SS-*`&#x2026;
- Renogy BMS, Renogy Pro BMS
- Rolls VB series BMS
- RoyPow (Fish) batteries
    - Lion Energy Safari
- Saftkiste BMS
- Saihang BMS (show up as `SH`&#x2026;)
    - Anenji, Aninerel, SANDISOLAR (show up as `HL`&#x2026;) batteries
- Seplos v2 (show up as `BP[0-2]?`)
- Seplos v3 (show up as `SP[00-199]B`&#x2026; or `CSY`&#x2026;)
    - CEG Carmine Energia Gratis (show up as `XZHX`&#x2026;)
- SOK BMS (show up as `SK12V`&#x2026; or `SK24V`&#x2026;)
- Super-B Epsilon BMS (show up as `Epsilon-`&#x2026;)
- Super-B Epsilon v2 BMS (show up as `Epsilon`&#x2026;)
- TDT BMS
    - Enerdrive B-TEC, GoKWh, Wattcycle batteries, Wattcycle Super Mini batteries
- TianPower BMS (show up as `TP_`&#x2026;)
- Topband BMS
    - Ective, Enerdrive B-TEC, KiloVault, LiFeBlue, Noovi, Startcraft, Wattstunde batteries
    - PowerXtreme batteries
- Vatrer BMS (show up as `YYMMDDVVVAAAAxx` (date, V, Ah))
    - C4S100 batteries (show up as `C4S100IE`&#x2026;)
- Volta Power Systems myVolta CAN BLE adapter (show up as `VPS-`&#x2026;)
- Wattstunde Nova Core

If you would like to get your battery/BMS supported please consider raising a pull request for [aiobmsble](https://github.com/patman15/aiobmsble) following the [contribution guidelines](https://github.com/patman15/aiobmsble?tab=contributing-ov-file) or raise [a new issue](https://github.com/patman15/BMS_BLE-HA/issues/new?assignees=&labels=question&projects=&template=feature_request.yml) giving your BMS/battery type in the title. Please provide the information requested by the template (see *additional context*).

### Provided Information
> [!CAUTION]
> This integration (including Home Assistant) **shall not be used for safety relevant operations**! The correctness or availability of data cannot be guaranteed (see [warranty section of the license](LICENSE)),
> since the implementation is mostly based on openly available information or non-validated vendor specifications.
> Further, issues with the Bluetooth connection, e.g. disturbances, can lead to unavailable or incorrect values.
> 
> **Do not rely** on the values to control actions that prevent battery damage, overheating (fire), or similar.

Platform | Entity | Unit | Description | Attributes
-- | -- | -- | -- | --
`binary_sensor` | battery charging | `bool` | Indicates whether the battery is charging | battery mode
`sensor` | battery level | `%` | State of charge: 100% is full and 0% is empty |
`sensor` | battery health | `%` | Battery health, when provided by the BMS |
`sensor` | current | `A` | Positive while charging and negative while discharging | balance current, heater current
`sensor` | cycles | `#` | Lifetime number of charge cycles |
`sensor` | power | `W` | Positive while charging and negative while discharging |
`sensor` | problem severity | `enum` | Worst reported problem level: `ok`, `info`, `warn`, `protect` or `fault` | problem code
`sensor` | problem description | `text` | Worst reported problem with severity, followed by a count of further problems (e.g. `Cell overvoltage (protect) +2`), or `OK` | count, problems (sorted worst first), kinds
`sensor` | runtime | `h` (native: `s`) | Remaining discharge time to 0% SoC; unavailable while idle or charging |
`sensor` | stored energy | `Wh` | Currently stored energy |
`sensor` | temperature | `°C` | Average cell temperature, or average of all temperatures if no cell temperatures are reported |
`sensor` | voltage | `V` | Overall battery voltage |
**Diagnostic Entities**

Platform | Entity | Unit | Description | Attributes
-- | -- | -- | -- | --
`binary_sensor`* | balancer | `bool` | Indicates whether the battery balancer is active | cell states
`binary_sensor`* | charge MOSFET | `bool` | Indicates whether the BMS charge MOSFET is activated |
`binary_sensor`* | discharge MOSFET | `bool` | Indicates whether the BMS discharge MOSFET is activated |
`binary_sensor`* | heater | `bool` | Indicates whether the battery is being heated |
`binary_sensor` | problem | `bool` | Indicates whether the BMS reports an issue or a plausibility check fails | problem code
`sensor` | delta cell voltage | `V` | Maximum difference between any two cell voltages | cell voltages
`sensor` | design capacity | `Ah` | Manufacturer design capacity, when provided by the BMS |
`sensor`* | protection limits | `V`, `A`, `°C` | Trip points configured in the BMS (cell/pack voltage, current, temperature); only when provided by the BMS. | release point, trip delay
`sensor`* | highest cell voltage | `V` | Highest cell voltage |
`sensor`* | highest cell voltage index | `#` | 1-based index of a cell at the highest voltage |
`sensor`* | lowest cell voltage | `V` | Lowest cell voltage |
`sensor`* | lowest cell voltage index | `#` | 1-based index of a cell at the lowest voltage |
`sensor`* | link quality | `%` | Successful BMS queries over the last 100 update periods |
`sensor`* | RSSI | `dBm` | Bluetooth received signal strength indicator |
`sensor`* | individual temperatures | `°C` | One diagnostic sensor per temperature probe; created when at least two probes are reported |

**Attributes** are only provided when reported by the BMS. Otherwise they are not generated.

When the BMS reports multiple battery packs, pack-level sensors are added to a child device for each pack. These include battery level, health (when provided), current, cycles, power, stored energy, temperature, voltage, design capacity (when provided), and cell voltage diagnostics where available.

*) Entities marked with an asterisk are disabled by default. If required, [enable the entities](https://www.home-assistant.io/common-tasks/general/#enabling-or-disabling-entities).

## Installation
BMS_BLE is a default repository on [Marketplace](https://my.home-assistant.io/redirect/marketplace_browse/?search=bms_ble). Please follow the [guidelines on how to use Marketplace](https://www.home-assistant.io/integrations/marketplace/) if you have questions regarding the usage. To add the integration to your Home Assistant instance, use this My button:

[![Open your Home Assistant instance and install the integration from the Home Assistant Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=patman15&repository=bms_ble-HA&category=integration)

<details><summary>Manual installation steps</summary>

1. Using the tool of choice open the directory (folder) for your HA configuration (where you find `configuration.yaml`).
1. If you do not have a `custom_components` directory (folder) there, you need to create it.
1. In the `custom_components` directory (folder) create a new folder called `bms_ble`.
1. Download _all_ the files from the `custom_components/bms_ble/` directory (folder) in this repository.
1. Place the files you downloaded in the new directory (folder) you created.
1. Restart Home Assistant
1. In the HA UI go to <a href="https://my.home-assistant.io/redirect/integrations"><b>Settings > Devices & services</b></a> click <a href="https://my.home-assistant.io/redirect/config_flow_start?domain=bms_ble">+ Add Integration</a> and [search](https://my.home-assistant.io/redirect/config_flow_start/?domain=bms_ble) for "BLE Battery Management"
</details>

## Removing the Integration
This integration follows standard integration removal. No extra steps are required.
<details><summary>To remove an integration instance from Home Assistant</summary>

1. Go to <a href="https://my.home-assistant.io/redirect/integrations">Settings > Devices & services</a> and select the integration card.
1. From the list of devices, select the integration instance you want to remove.
1. Next to the entry, select the three-dot menu. Then, select Delete.
</details>

## Troubleshooting

> [!NOTE]
> A lot of transient issues are due to problems with Bluetooth adapters. Most prominent example is the performance limitation of the [internal Raspberry Pi BT adapter](https://www.home-assistant.io/integrations/bluetooth/#cypress-based-adapters), resulting in, e.g., sometimes wrong data, when you have multiple devices. Please check the Home Assistant [Bluetooth integration](https://www.home-assistant.io/integrations/bluetooth/) page for known issues and consider using a [recommended high-performance adapter](https://www.home-assistant.io/integrations/bluetooth/#known-working-high-performance-adapters).

### Known Issues

<details><summary>Elektronicx, Lithtech batteries</summary>
Bluetooth is turned off, when there is no current. Thus, device will get unavailable / cannot be added.
</details>
<details><summary>Fogstar Drift batteries</summary>
The batteries require a PIN. Mostly it is <tt>000000</tt> not following the label on the battery itself.
</details>
<details><summary>Batteries with JBD BMS</summary>
JBD BMS detection unfortunately needs to rely mainly on name patterns. If you renamed your battery it most likely will not be detected. I do appreciate issues being raised for new vendor naming schemes to ease the life of other users. To help, please follow the instructions in the last list item for <a href="#if-your-device-is-not-recognized--initialized">non-detected devices</a>.

Some JBD boards are matched by MAC OUI. If config flow reports no devices while the pack is idle at 0&thinsp;A, BLE may not be
advertising (similar to Elektronicx/Lithtech). Close the phone app, wake the pack briefly, and retry while it appears connectable in the
<a href="https://my.home-assistant.io/redirect/bluetooth_advertisement_monitor/">advertisement monitor</a>.
</details>
<details><summary>Dometic Büttner</summary>
The device requires a password / token that you can retrieve with these <a href="https://github.com/MartinusTech/ESP32-BLE-Reader-for-Buettner-Dometic-Tempra-TLB150-BMS/blob/main/docs/find-aen-token.md">instructions</a>.
</details>
<details><summary>Dyness Junior Box</summary>
Although the box advertises via Bluetooth an <a href="https://github.com/patman15/BMS_BLE-HA/issues/633#issuecomment-6382939524">investigation</a> found no way to extract BMS data from that connection. Thus the box cannot be supported.
</details>
<details><summary>JK BMS firmware 19.30+</summary>
Newer firmware of JK BMS seems to have a bug that causes <a href="https://github.com/patman15/BMS_BLE-HA/issues/766#issuecomment-5337915104">incompatibility with the Linux Bluetooth stack BlueZ</a>. 
</details>
<details><summary>Liontron, MOBILEKTRO batteries</summary>
These batteries need a shorter interval between queries. Be a bit patient to get them added and set a <a href="https://github.com/patman15/BMS_BLE-HA#can-i-set-a-custom-polling-interval">custom interval</a> of about <tt>9s</tt> to keep a stable connection, for MOBILEKTRO about <tt>7s</tt> are required.
</details>
<details><summary>Litime batteries</summary>
Versions of these batteries support a "Bluetooth encryption" feature. When enabled you cannot connect using this integration. Remove the 6-digit Bluetooth password to get them working.
</details>
<details><summary>Seplos v2</summary>
The internal Bluetooth adapter issues <code>AT</code> commands in regular intervals which can interfere with BMS messages causing them to be corrupted. This impacts data availability (<code>link quality</code>).
</details>

### If your device is not recognized / initialized

1. Check that your BMS type is listed as [supported device](#supported-devices)
1. If a name detection pattern is listed ("show up as"), make sure your device matches it, by renaming the device in the vendor app.
1. Check the [known issues](#known-issues) for an entry for your BMS.
1. Make sure that no other device is connected to the BMS, e.g. app on your phone
1. Check that you are running the [latest release][releases] of the integration
1. Go to the [advertisement monitor](https://my.home-assistant.io/redirect/bluetooth_advertisement_monitor/) and verify that your device shows up there. Also, please ensure that your `RSSI` value is `>= -75 dBm`. If your device is missing or the `RSSI` value is `-80 dBm`or worse, please check your BT setup (is the device in range?).
1. If you use a BT proxy, make sure you have set [`active: true`](https://esphome.io/components/bluetooth_proxy/#configuration); check the logs of the proxy if the device is recognized. Note: The [Bluetooth proxy of Shelly devices](https://www.home-assistant.io/integrations/shelly/#bluetooth-support) does not support active connections and thus cannot be used.
1. Check that you do not exceed the number of connections of your adapter, see **[Settings](https://my.home-assistant.io/redirect/config/) > Bluetooth**
1. Try setting your adapter to [active scanning mode](https://www.home-assistant.io/integrations/bluetooth/#scanning-modes) as some BMSs do not correctly advertise information otherwise. Please note the impact on power consumption when switching away from `Auto`.
1. If above points did not help, please go to the [Bluetooth integration](https://my.home-assistant.io/redirect/integration/?domain=bluetooth). On your BT adapter select `configure`.
    1.  Verify that you have connection slots available.
    1.  Go to the [advertisement monitor](https://my.home-assistant.io/redirect/bluetooth_advertisement_monitor/) and click the device in question. Please provide the information in JSON format via the button **`copy to clipboard`** in a [new issue](https://github.com/patman15/BMS_BLE-HA/issues/new?assignees=&labels=question&projects=&template=feature_request.yml) giving your BMS/battery type in the title.

### Some/all sensors go `unavailable` temporarily or permanently
In case sensors are reported `unavailable` please enable the diagnostic sensors, i.e. `RSSI` and `link quality` and check your connection quality. The value of `link quality` results from (temporarily) bad `RSSI` values, which are impacted by disturbances of the Bluetooth communication. Your quality should be at least *fair* according to the following table:
 
Quality | link quality [%] | RSSI [dBm]
--  | -- | --
excellent | 98 to 100 | -60 to high
good | 90 to 98 | -60 to -75
fair | 80 to 90 | -75 to -80
weak | 60 to 80 | -80 to -90
bad | 0 to 60  | -90 to low

Verify that you have a proper Bluetooth setup according to the recommendations for the Home Assistant Bluetooth Integrations, see [this note](#troubleshooting).
In case your `RSSI` level is *fair* or better, but still the sensors show `unknown`, please follow the [instructions for opening an issue](#in-case-you-have-troubles-youd-like-to-have-help-with). Please attach
- a debug log  as a file,
- diagnosis data as a file, and
- a 24hrs diagram of `RSSI` and `link quality` sensor.

### In case you have troubles you'd like to have help with

- please [enable the debug protocol](https://www.home-assistant.io/docs/configuration/troubleshooting/#debug-logs-and-diagnostics) for the [BLE Battery Management integration](https://my.home-assistant.io/redirect/integration/?domain=bms_ble),
- restart Home Assistant, wait till it is fully started up,
- reproduce the issue,
- disable the log (Home Assistant will prompt you to download the log), and finally
- [open an issue](https://github.com/patman15/BMS_BLE-HA/issues/new?assignees=&labels=question&projects=&template=support.yml) with a good description of what your question/issue is and attach the log, or
- [open a bug](https://github.com/patman15/BMS_BLE-HA/issues/new?assignees=&labels=Bug&projects=&template=bug.yml) if you think the behaviour you see is caused by the integration, including a good description of what happened, your expectations, and attach the log.

## Energy Dashboard Integration

If you want your battery to be integrated with the Home Assistant [energy dashboard](https://my.home-assistant.io/redirect/energy/) you need to integrate the reported power value separately for charge and discharge power to two energy values. Here are the detailed steps for energy dashboard configuration in your `configuration.yaml` (you achieve the same result by configuring equivalent [helpers](https://my.home-assistant.io/redirect/helpers/)):
### Add two template sensors
```yaml
template:
  - sensor:
    - unique_id: charge_power
      state: "{{ [states('sensor.smartbat_..._power') | float, 0] | max}}"
      unit_of_measurement: 'W'
      state_class: measurement
      device_class: power
      availability: "{{ has_value('sensor.smartbat_..._power') }}"
    - unique_id: discharge_power
      state: "{{ [states('sensor.smartbat_..._power') | float, 0] | min | abs}}"
      unit_of_measurement: 'W'
      state_class: measurement
      device_class: power
      availability: "{{ has_value('sensor.smartbat_..._power') }}"
```
### Add two integration sensors
```yaml
sensor:
  - platform: integration
    name: energy_in
    source: sensor.template_charge_power
  - platform: integration
    name: energy_out
    source: sensor.template_discharge_power
```

Then go to the [energy dashboard configuration](https://my.home-assistant.io/redirect/config_energy/), add a battery system and set the two sensors `energy_in` and `energy_out`.

## FAQ
### My sensors show unknown/unavailable at startup!
The polling interval is 30 seconds. So at startup it takes a few minutes to detect the battery and query the sensors. Then data will be available.

### Why is the RSSI sensor not updated or is unavailable?
The `RSSI` value is only measured by Home Assistant when a device is not connected. Thus, you will see updates only in case a connection is lost or after a restart. The integration by default tries to maintain a permanent connection to improve data availability and avoid constant reconnect not appreciated by some BMSs.

### Can I set a custom polling interval?
Yes, but I strongly discourage that for stability reasons. If you still want to do so, please see the default way to define a [custom interval][custint-url] by Home Assistant. Note that Bluetooth discoveries can take up to a minute in worst case. Thus, please expect side effects, when changing the default of 30 seconds!

### Can I have the runtime in human readable format (using days)?
Yes, you can use a [template sensor](https://my.home-assistant.io/redirect/config_flow_start?domain=template) or a card to show templates, e.g. [Mushroom template card](https://github.com/piitaya/lovelace-mushroom) with the following template:<br>
`{{ timedelta(seconds=int(states("sensor.smartbat_..._runtime"), 0)) }}` results in e.g. `4 days, 4:20:00`

### How do I get the cell voltages as individual sensor for tracking?
The individual voltages are available as attribute to the `delta voltage` sensor. Click the sensor and at the bottom of the graph expand the `attribute` section. Alternatively, you can also find them in the [developer tools](https://my.home-assistant.io/redirect/developer_states/).
To create individual sensors, go to [Settings > Devices & Services > Helper](https://my.home-assistant.io/redirect/helpers) and [add a template sensor](https://my.home-assistant.io/redirect/config_flow_start?domain=template) for each cell you want to monitor. Fill the configuration for, e.g. the first cell (0), as follows:

Field | Content
-- | --
State template | ```{{ iif(has_value("sensor.smartbat_..._delta_cell_voltage"), state_attr("sensor.smartbat_..._delta_cell_voltage", "cell_voltages")[0], None) }}```<br>The index `[0]` can be in the range from 0 to the number of cells-1, i.e. 0-3 for a 4 cell battery.
Unit of measurement | `V`
Device class | `Voltage`
State class | `Measurement`
Device | `smartbat_...`

or add the following snippet to your `configuration.yaml`:
```yaml
template:
  - sensor:
    - name: cell_voltage_0
      state: >-
        {{ state_attr('sensor.smartbat_..._delta_cell_voltage', 'cell_voltages')[0] }}
      unit_of_measurement: 'V'
      state_class: measurement
      device_class: voltage
      availability: >- 
        {{ has_value('sensor.smartbat_..._delta_cell_voltage') }}
```
There are plenty more functions you can use, please see [templating](https://www.home-assistant.io/docs/configuration/templating/).

### I need a discharge sensor not the charging indicator, can I have that?
Sure, use, e.g. a [threshold sensor](https://my.home-assistant.io/redirect/config_flow_start/?domain=threshold) based on the current to/from the battery. Negative means discharging, positive is charging.

### How can I determine a faulty cell?

Setup a graph that shows the highest/lowest cell voltage together with the highest/lowest cell voltage index. That way you can determine over time, which cell deviates the most and when. See the example below.
<img width="474" height="468" alt="cell history graph" src="https://github.com/user-attachments/assets/5b8cbcb1-2234-465f-b173-9f4cf20d2623" />


### My BMS needs a pin, how can I enter it?

Then you need to pair your device first. This procedure is only required once for each device.
- Open a [terminal to Home Assistant](https://www.home-assistant.io/common-tasks/supervised/#installing-and-using-the-ssh-add-on).
- Use the command `bluetoothctl devices` to check that your device is detected and
- run `bluetoothctl pair <MAC_of_BMS>` to start pairing the device.

Once pairing is done, the integration should automatically detect the BMS.

### Can I have control functionality of my BMS integrated?
BMSs are [safety critical devices](#provided-information). Incorrect parameter settings can harm the battery, shorten its lifespan, or even cause severe damage to the device or its surroundings.

For that reason, I currently avoid implementing any control functions, as there is no official documentation available for them. This helps prevent unintended commands or side effects that could arise from firmware changes, Bluetooth issues, or similar factors. In addition, several manufacturers have expressed concerns about third‑party applications interfering with the intended use of their products. Consequently, I focus exclusively on monitoring functionality.

I would reconsider this position if vendors were to publish official documentation on their websites.

## Outlook
- Develop towards a [Home Assistant core integration](https://www.home-assistant.io/integrations/), support for https://github.com/home-assistant/core/pull/159556 needed!
- Improvements to fulfill the [Home Assistant quality scale](https://www.home-assistant.io/docs/quality_scale/)

## Thanks to
all [contributors of aiobmsble](https://github.com/patman15/aiobmsble?tab=readme-ov-file#thanks-to) (the BMS library) for helping with making the integration better.

## References
- [Home Assistant Add-on: BatMON](https://github.com/fl4p/batmon-ha)
- [ESPHome BMS components](https://github.com/syssi)

[license-shield]: https://img.shields.io/github/license/patman15/BMS_BLE-HA?style=for-the-badge&color=orange&cacheSeconds=86400
[releases-shield]: https://img.shields.io/github/release/patman15/BMS_BLE-HA.svg?style=for-the-badge&cacheSeconds=14400
[releases]: https://github.com/patman15/BMS_BLE-HA/releases
[effort-shield]: https://img.shields.io/badge/Effort%20spent-1394_hours-gold?style=for-the-badge&cacheSeconds=86400
[install-shield]: https://img.shields.io/badge/dynamic/json?style=for-the-badge&color=green&logo=home-assistant&logoColor=ccc&label=Marketplace&suffix=%20Installs&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=$.bms_ble.total&cacheSeconds=14400
[btproxy-url]: https://esphome.io/components/bluetooth_proxy
[custint-url]: https://www.home-assistant.io/common-tasks/general/#defining-a-custom-polling-interval
