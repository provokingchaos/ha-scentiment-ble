# Scentiment Diffuser (BLE) for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![release](https://img.shields.io/github/v/release/provokingchaos/ha-scentiment-ble)](https://github.com/provokingchaos/ha-scentiment-ble/releases)

A local Bluetooth Low Energy (BLE) Home Assistant integration for **Scentiment Diffuser** devices. Uses Home Assistant's native Bluetooth stack (works with built-in/USB adapters and ESPHome Bluetooth Proxies) with zero cloud dependency.

## Features

- **100% Local Push:** Maintains a single persistent BLE GATT connection using `bleak-retry-connector` and listens passively for `0xFEF3` notifications (no active polling).
- **Automatic Discovery:** Discovers `Scentiment-*` devices automatically via Bluetooth, with manual MAC address setup as a fallback.
- **Fan Entity (HomeKit Bridge Ready):** Exposes power (`ON`/`OFF`) and a 3-step speed slider (`33%` / `67%` / `100%`) using `FanEntityFeature.SET_SPEED` so HomeKit Bridge renders **one** fan tile with a speed slider instead of extra preset switches.
- **Oil Level Sensor:** Tracks remaining oil percentage (`%`) locally from JSON `{"data":[...]}` telemetry frames.

## Compatibility

- **Tested Device:** Scentiment Diffuser Pro 2 (Firmware `2.34`)
- **Home Assistant:** `2024.8.0` or newer
- **Bluetooth Stack:** Built-in/USB Bluetooth adapter or ESPHome Bluetooth Proxy

> **Important:** The diffuser only supports **one active BLE connection at a time**. Close the Scentiment mobile app while Home Assistant is connected; otherwise Home Assistant may disconnect and show the device as `unavailable` until the app closes and HA reconnects.

## Installation

### HACS (Recommended)

1. Open **HACS** in Home Assistant.
2. Click the three-dot menu (**⋮**) in the top right → **Custom repositories**.
3. Add `https://github.com/provokingchaos/ha-scentiment-ble` with category **Integration**.
4. Search for **Scentiment Diffuser** and click **Download**.
5. **Restart Home Assistant**.

### Manual Installation

1. Download the latest release from [GitHub Releases](https://github.com/provokingchaos/ha-scentiment-ble/releases).
2. Copy `custom_components/scentiment` into your Home Assistant `config/custom_components/` directory.
3. **Restart Home Assistant**.

## Setup

1. Go to **Settings > Devices & services**.
2. If your diffuser is in range, it should appear automatically under **Discovered** — click **Configure**.
3. Otherwise, click **+ Add Integration**, search for **Scentiment Diffuser**, and select it from the list or enter its Bluetooth MAC address.

## Entities

| Entity | Platform | Description |
| :--- | :--- | :--- |
| `fan.<name>` | Fan | Power (`ON`/`OFF`) and 3-step intensity (`33%` = Low, `67%` = Medium, `100%` = High). |
| `sensor.<name>_oil_level` | Sensor | Remaining oil level in percent (`%`). Shows `unknown` until the first telemetry frame is received. |

## HomeKit Bridge

Because the fan entity exposes `SET_SPEED` (3 speeds) without `preset_modes`, HomeKit Bridge exposes a single fan accessory with a speed slider in Apple Home rather than creating extra switch tiles for each preset.

After updating from `v1.0.x` to `v1.1.0`, reload **HomeKit Bridge** (**Settings > Devices & services > HomeKit Bridge > ⋮ > Reload**) to remove any old preset switches from Apple Home.

## Breaking Changes in `v1.1.0`

- Replaced `PRESET_MODE` (`Low` / `Medium` / `High`) with `SET_SPEED` (`33%` / `67%` / `100%`) for clean HomeKit Bridge slider support.
- Update any automations or scripts calling `fan.set_preset_mode` to use `fan.set_percentage`:

```yaml
action: fan.set_percentage
target:
  entity_id: fan.scentiment_diffuser
data:
  percentage: 67 # 33 = Low, 67 = Medium, 100 = High
```

## Troubleshooting

- **Oil Level stays `unknown`:** Toggle the diffuser once so it pushes a `{"data":[...]}` telemetry frame.
- **Device shows `unavailable`:** Make sure the Scentiment mobile app is fully closed on your phone and that the diffuser is within range of your Bluetooth adapter or ESPHome Bluetooth Proxy.
- **Debug Logging:** Enable debug logs in `configuration.yaml` to inspect raw `0xFEF3` notifications and outbound commands:

```yaml
logger:
  logs:
    custom_components.scentiment: debug
```
