# Scentiment Diffuser (BLE) for Home Assistant

Local Bluetooth Low Energy (BLE) custom integration for Scentiment smart diffusers. Control power, switch between Low/Medium/High intensity presets, and monitor oil level directly over Bluetooth—with zero cloud dependency.

## Features

- **100% Local Push:** Communicates directly with the diffuser over BLE using Home Assistant's native Bluetooth stack (works with local Bluetooth adapters and ESPHome Bluetooth Proxies).
- **Automatic Discovery:** Automatically discovers nearby Scentiment diffusers advertising as `Scentiment-*`.
- **Fan Entity:** Turn the diffuser on/off and select **Low**, **Medium**, or **High** intensity presets.
- **Oil Level Sensor:** Reads the diffuser's reported oil percentage locally from BLE telemetry.

## Tested Models

- Scentiment Diffuser Pro 2 (Firmware `2.34`)

*Other Scentiment BLE diffusers using the same GATT protocol (`0xFEF4` / `0xFEF3` / `0xDEAD`) may also work—feel free to open an issue to report compatibility.*

## Requirements

- Home Assistant `2024.8.0` or newer
- A working Bluetooth adapter on your Home Assistant host **or** an [ESPHome Bluetooth Proxy](https://esphome.io/projects/?type=bluetooth) within range of the diffuser
- **Important:** Close the Scentiment mobile app while Home Assistant is connected. The diffuser only accepts one active BLE connection at a time.

## Installation

### Home Assistant Marketplace (Home Assistant 2026.11+)

1. Open **Settings > Marketplace** in Home Assistant.
2. Open the menu (top-right) and select **Custom repositories** (or add via repository link).
3. Enter `https://github.com/provokingchaos/ha-scentiment-ble` with category **Integration**.
4. Install **Scentiment Diffuser (BLE)**.

### HACS (Home Assistant 2024.8 – 2026.10)

1. Open **HACS** in Home Assistant.
2. Click the menu (top-right) and select **Custom repositories**.
3. Add `https://github.com/provokingchaos/ha-scentiment-ble` as an **Integration**.
4. Download **Scentiment Diffuser (BLE)** and restart Home Assistant.

### Manual Installation

1. Download the latest release from GitHub.
2. Copy `custom_components/scentiment` into your Home Assistant `config/custom_components/` directory.
3. Restart Home Assistant.

## Configuration

1. If your diffuser is within Bluetooth range, Home Assistant will automatically discover it under **Settings > Devices & services**. Click **Configure** to add it.
2. To add it manually, go to **Settings > Devices & services > Add Integration**, search for **Scentiment Diffuser**, and select your device (or enter its Bluetooth MAC address).

## Entities

| Entity | Platform | Description |
| :--- | :--- | :--- |
| **Diffuser** | `fan` | Power control (`ON`/`OFF`) and intensity preset mode (`Low`, `Medium`, `High`). |
| **Oil Level** | `sensor` | Current fragrance oil level (`%`) reported locally via BLE telemetry. |

## Troubleshooting

- **Device shows Unavailable:** Ensure the Scentiment mobile app is fully closed on your phone/tablet so it isn't holding the diffuser's single BLE connection slot, and verify your Bluetooth adapter or ESPHome Bluetooth Proxy is within range.
- **Oil Level is Unknown on first connect:** The diffuser transmits its full telemetry frame (including oil percentage) after a state change or command. Toggle the diffuser once to populate the initial reading.
