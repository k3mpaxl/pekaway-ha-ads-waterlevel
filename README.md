<p align="center">
  <img src="https://raw.githubusercontent.com/k3mpaxl/pekaway-ha-ads-waterlevel/main/custom_components/ads_waterlevel/brand/icon@2x.png" width="120" alt="ADS1115 Water Level">
</p>

# ADS1115 Water Level for Home Assistant

**Know how much water is left in your tanks.**

Read up to four tank sensors through an ADS1115 converter and get the level in liters, calibrated with your own measured points. Everything is set up in the UI. One of the [Pekaway VAN PI CORE](https://github.com/k3mpaxl/pekaway-vanpi-homeassistant) integrations.

[![Add to HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=k3mpaxl&repository=pekaway-ha-ads-waterlevel&category=integration)

[![Release](https://img.shields.io/github/v/release/k3mpaxl/pekaway-ha-ads-waterlevel)](https://github.com/k3mpaxl/pekaway-ha-ads-waterlevel/releases)
[![Validate](https://github.com/k3mpaxl/pekaway-ha-ads-waterlevel/actions/workflows/validate.yml/badge.svg)](https://github.com/k3mpaxl/pekaway-ha-ads-waterlevel/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-%E2%89%A52024.12-blue)](https://www.home-assistant.io/)

## Features

- **Up to 4 tanks** on one ADS1115 (single-ended or differential channels)
- **Three sensor types** – voltage, resistive and capacitive
- **Level in liters** from a curve of measured points (`liters – volts`), or from a simple empty/full calibration
- **Pull-up resistor and voltage divider** settings for resistive sensors
- **Edit a tank later** in the options – new values apply at once, no restart
- **English and German** UI
- Set up completely in the UI, no YAML

## Why you need it

| ❌ Without | ✅ With |
| :--- | :--- |
| A tank sensor only gives a voltage, and its curve is not a straight line | Liters per tank, calibrated with a few measured points |
| You open the hatch to see how much is left | The level is on your dashboard, with history and alerts (e.g. "below 15 L") |

## Supported hardware

| Hardware | Notes |
| :--- | :--- |
| ADS1115 on the I²C bus | default bus `1`, default address `0x48`; e.g. the converter on the Pekaway VAN PI CORE board |
| Voltage, resistive and capacitive tank sensors | one per ADS1115 channel (1–4) |

Needs Home Assistant 2024.12 or newer, and on the Raspberry Pi `dtparam=i2c_vc=on`, `dtparam=i2c_arm=on` and the `i2c-dev` module – see the [VAN PI CORE setup guide](https://github.com/k3mpaxl/pekaway-vanpi-homeassistant#2-configtxt-anpassen).

## Quick start

1. Click **Add to HACS** above (or HACS → ⋮ → *Custom repositories* → `https://github.com/k3mpaxl/pekaway-ha-ads-waterlevel`, category *Integration*), download, restart Home Assistant.
2. **Settings → Devices & Services → Add integration → ADS1115 Water Level**, enter the I²C bus and address.
3. Add your tanks: name, channel, sensor mode and calibration. A level sensor in liters appears for each tank.

## Calibrating a tank

Either enter **measured points** (accurate over the whole range) or an **empty and full voltage** (quick, linear 0–100 L). Not both.

### Measured points

The field uses Home Assistant's built-in YAML/JSON editor. Each entry has two keys: `l` (liters) and `v` (volts).

```yaml
- l: 13
  v: 0.319
- l: 19.5
  v: 0.717
- l: 26
  v: 0.922
- l: 100
  v: 2.263
```

JSON works as well:

```json
[
  {"l": 13,   "v": 0.319},
  {"l": 19.5, "v": 0.717},
  {"l": 26,   "v": 0.922},
  {"l": 100,  "v": 2.263}
]
```

A dense table pays off around the quarter, half and three-quarter marks. A real-world example for a 100 L tank with 14 points:

```yaml
- l: 13
  v: 0.319
- l: 19.5
  v: 0.717
- l: 26
  v: 0.922
- l: 32.5
  v: 1.035
- l: 39
  v: 1.160
- l: 45.5
  v: 1.274
- l: 52
  v: 1.387
- l: 58.5
  v: 1.490
- l: 65
  v: 1.615
- l: 78
  v: 1.842
- l: 84.5
  v: 1.956
- l: 91
  v: 2.081
- l: 97.5
  v: 2.217
- l: 100
  v: 2.263
```

Rules:

- At least **2 points**
- Voltages must be **strictly increasing** (no duplicates)
- Points are sorted by voltage automatically
- Between points the level is interpolated linearly; outside the range the nearest value is held

### Empty and full voltage

- **Empty voltage** = measured voltage with the tank empty (0 L)
- **Full voltage** = measured voltage with the tank full (100 L)

## Changing a tank later

**Settings → Devices & Services → ADS1115 Water Level → Configure**, pick a tank and change:

- Channel (1–4)
- Sensor mode (`voltage`, `resistive`, `capacitive`)
- Maximum voltage (`v_max`) and the invert flag
- Voltage divider ratio
- Pull-up resistor and reference voltage (resistive mode)
- Calibration (measured points or empty/full voltage)

Saving reloads the integration, so the new values apply immediately.

- The **tank name** cannot be changed there – it identifies the entities. To rename a tank, remove and re-add the integration.
- The I²C **bus and address** are changed with **Reconfigure** on the integration, not in the options.

## Entities

For every tank:

- `sensor.<tank>_voltage` – input voltage after the divider correction
- `sensor.<tank>_level` – tank level in liters
- `sensor.<tank>_resistance` – calculated sensor resistance (resistive mode only, disabled by default)

## Removal

1. **Settings → Devices & Services** → open the integration → **Delete**.
2. Optionally uninstall it in HACS.

## Credits

Grew out of the `ads_waterlevel` component of [maxlin1's Pekaway repository](https://github.com/maxlin1/PekawayVANPICORE_homeassistant), rewritten as a UI-configured integration.

## License

MIT – see [LICENSE](./LICENSE).
