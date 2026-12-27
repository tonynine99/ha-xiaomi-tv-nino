<p align="center">
  <img src="custom_components/xiaomi_tv_nino/logo.png" alt="Xiaomi TV 4S (ARU / NINO)" width="180">
</p>

<h1 align="center">Xiaomi TV 4S (ARU / NINO) for Home Assistant</h1>

<p align="center">
  <strong>Zero-ADB · Local Push · Instant WoL &amp; Standby Wake · Direct HDMI Inputs · Smart Slot Launcher · Hardware Reboot · Built-in Energy Ledger</strong>
</p>

<p align="center">
  <a href="https://github.com"><img src="https://shields.io" alt="HACS Custom"></a>
  <img src="https://shields.io" alt="Home Assistant 2024.1+">
  <img src="https://shields.io" alt="Local Push">
  <img src="https://shields.io" alt="Zero ADB">
  <img src="https://shields.io" alt="MIT License">
  <img src="https://shields.io" alt="Independent / Freedom">
</p>

---

## Overview

**Xiaomi TV 4S (ARU / NINO)** is a rock-solid, 100% local Home Assistant integration engineered specifically for **Xiaomi Mi TV 4S (`MiTV-MSSP1` / `L55M5-5ARU`)** and MediaTek-based Android TV 9 sets.

It communicates directly over the native **Android TV Remote Service v2 (`TCP :6466` & `:6467`)** with **zero ADB**, **zero cloud dependencies**, and **zero third-party APKs required on your TV**.

---

## Key Features

- **Instant Wake from Both `Deep Sleep` & `Standby`:** Combines `KEYCODE_WAKEUP`, `Wake-on-LAN (Magic Packet)`, and an optional smart-plug power-cycle fallback so your TV wakes immediately without the notorious 16-second dead zone.
- **Proven Hardware HDMI & Live TV Switching (`◫`):** Direct MediaTek `TvContract` passthrough URIs for `Live TV`, `HDMI 1`, `HDMI 2 (ARC)` *(wakes PlayStation / soundbars via HDMI-CEC)*, and `HDMI 3`.
- **Zero-APK Smart Slot App Launcher (`◳`):** Launches `OTT Navigator`, `VRadio`, `Xiaomi Home`, `TV Manager`, `Solid Explorer`, `Kodi`, and `Settings ⚙️` via configurable Home Screen slots (`Slot 1`–`Slot 8` or `Disabled`) with active-app protection (`current_app` check), plus instant direct `SmartTube` launch (`https://youtube.com`).
- **Local App Artwork Proxy (`icons/`):** Automatically displays local PNG artwork on the Home Assistant Media Player card whenever an app or HDMI input is active, while preserving the clean default TV icon on the Home Screen.
- **18 Native Remote Buttons & Hardware Reboot:** Full D-Pad navigation, Long-Press `Apps`, Volume, Mute, Channel Up/Down, Media Transport, discrete `Power On` / `Power Off`, and one-tap hardware **`◲ ↻ Reboot TV`** (`LONG_POWER` → `DOWN` → `OK`) styled with monochrome Italian-boutique typography.
- **Built-in Energy Ledger (`☇`):** Tracks real-time wattage from any smart plug (`sensor.*`), accumulates monthly and all-time `kWh` with automatic month rollover, and generates an instant `☇ Check Consumption` persistent notification receipt.
- **Developer Diagnostic Action (`xiaomi_tv_nino.send_raw`):** Built-in Home Assistant action for testing raw Android TV keycodes, deep-link URIs, or Input+OK macros.

---

## Reference Hardware Setup

Tested and proven on production hardware:
- **TV:** Xiaomi Mi TV 4S 55" (`L55M5-5ARU` / `MiTV-MSSP1`, Android TV 9, PatchWall disabled, standard Leanback Launcher)
- **Network:** Wired Ethernet (100 Mbps) with Wake-on-LAN enabled
- **HDMI 2 (ARC):** PlayStation console with HDMI-CEC enabled
- **Power Monitoring:** Zigbee / Wi-Fi smart plug providing a `W` power sensor

---

## Installation via HACS

1. Open **HACS** in Home Assistant → click the three dots (`⋮`) in the top right → **Custom repositories**.
2. Add `https://github.com` with category **Integration**.
3. Search for **Xiaomi TV 4S (ARU / NINO)**, click **Download**, and restart Home Assistant.
4. Go to **Settings → Devices & Services → Add Integration → Xiaomi TV 4S (ARU / NINO)**, enter your TV's IP address (and optional MAC address / power sensor), and complete the 6-digit PIN pairing shown on your TV screen.

---

## Smart Slot Launcher Order

For out-of-the-box launching without changing slot numbers, arrange your favorite apps on the Android TV Leanback Home Screen from left to right as:
1. **Slot 1:** OTT Navigator
2. **Slot 2:** SmartTube *(uses direct instant launch)*
3. **Slot 3:** VRadio
4. **Slot 4:** Xiaomi Home
5. **Slot 5:** TV Manager
6. **Slot 6:** Solid Explorer
7. **Slot 7:** Kodi
- **Settings ⚙️:** Located in the top system bar (`4` steps right from Home by default).

You can customize any slot (`Slot 1`–`Slot 8`), adjust `Settings` top-bar steps, or set any app to **`Disabled (Hidden)`** at any time via **Settings → Devices & Services → Xiaomi TV 4S → Configure**.

---

## Entities Created

| Group | Entities |
| :--- | :--- |
| **Media Player** | `media_player.<tv_name>` (`TV` device class, live app name & local PNG icon artwork, volume, mute, transport) |
| **◈ Navigation** | `◈ ▲ Up`, `◈ ▼ Down`, `◈ ◀ Left`, `◈ ▶ Right`, `◈ ● Select (OK)`, `◈ ↩ Back`, `◈ ⌂ Home`, `◈ ⊞ Apps` |
| **◉ Channels & Audio** | `◉ △ Channel Up`, `◉ ▽ Channel Down`, `◉ ✕ Mute`, `◉ − Volume Down`, `◉ + Volume Up` |
| **◫ Inputs** | `◫ ▸ Live TV`, `◫ ▸ HDMI 1`, `◫ ▸ HDMI 2 (ARC)`, `◫ ▸ HDMI 3` |
| **◰ Media** | `◰ ▸‖ Play / Pause`, `◰ ■ Stop` |
| **◲ Power** | `◲ ⏻ Power On`, `◲ ⏻ Power Off`, `◲ ↻ Reboot TV` |
| **◳ Applications** | `◳ ▸ SmartTube`, `◳ ▸ OTT Navigator`, `◳ ▸ VRadio`, `◳ ▸ Xiaomi Home`, `◳ ▸ TV Manager`, `◳ ▸ Solid Explorer`, `◳ ▸ Kodi`, `◳ ▸ Settings` |
| **☇ Energy** | `☇ Power Now`, `☇ Monthly Energy`, `☇ Total Energy`, `☇ Check Consumption` |
| **Diagnostics** | `Online`, `Connection Status`, `Current App`, `Volume Level`, `Model Info`, `Remote Service Version`, `Last Seen`, `Connection Errors` |

---

## Ready-to-Use Lovelace Dashboard Card

Copy and paste into a **Manual Card** on your Home Assistant dashboard. The template below uses the default `xiaomi_tv_4s` entity prefix — if you set a custom device name during setup, replace `xiaomi_tv_4s` with your device slug shown in **Settings → Devices & Services → Xiaomi TV 4S → Entities**:

````yaml
type: vertical-stack
cards:
  - type: media-control
    entity: media_player.xiaomi_tv_4s

  - type: grid
    columns: 4
    square: false
    cards:
      - type: button
        name: Power On
        icon: mdi:power-plug
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_power_on
      - type: button
        name: Power Off
        icon: mdi:power
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_power_off
      - type: button
        name: Reboot TV
        icon: mdi:restart
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_reboot_tv
      - type: button
        name: Mute
        icon: mdi:volume-off
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_mute

  - type: grid
    columns: 4
    square: false
    cards:
      - type: button
        name: HDMI 1
        icon: mdi:hdmi-port
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_hdmi_1
      - type: button
        name: HDMI 2 (ARC)
        icon: mdi:sony-playstation
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_hdmi_2_arc
      - type: button
        name: HDMI 3
        icon: mdi:hdmi-port
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_hdmi_3
      - type: button
        name: Live TV
        icon: mdi:television-classic
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_live_tv

  - type: grid
    columns: 3
    square: false
    cards:
      - type: button
        name: Back
        icon: mdi:arrow-left
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_back
      - type: button
        name: Up
        icon: mdi:chevron-up
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_up
      - type: button
        name: Home
        icon: mdi:home
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_home
      - type: button
        name: Left
        icon: mdi:chevron-left
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_left
      - type: button
        name: OK
        icon: mdi:check-circle-outline
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_select_ok
      - type: button
        name: Right
        icon: mdi:chevron-right
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_right
      - type: button
        name: Vol -
        icon: mdi:volume-minus
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_volume_down
      - type: button
        name: Down
        icon: mdi:chevron-down
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_down
      - type: button
        name: Vol +
        icon: mdi:volume-plus
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_volume_up

  - type: grid
    columns: 4
    square: false
    cards:
      - type: button
        name: SmartTube
        icon: mdi:youtube
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_smarttube
      - type: button
        name: OTT Nav
        icon: mdi:television-play
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_ott_navigator
      - type: button
        name: VRadio
        icon: mdi:radio
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_vradio
      - type: button
        name: Kodi
        icon: mdi:kodi
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_kodi
      - type: button
        name: Xiaomi Home
        icon: mdi:home-automation
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_xiaomi_home
      - type: button
        name: TV Manager
        icon: mdi:tune-variant
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_tv_manager
      - type: button
        name: Solid Exp
        icon: mdi:folder-multiple
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_solid_explorer
      - type: button
        name: Settings
        icon: mdi:cog
        tap_action:
          action: call-service
          service: button.press
          target:
            entity_id: button.xiaomi_tv_4s_settings
````

---

## Trademark Disclaimer

All product names, logos, and brands (`Xiaomi`, `Mi Home`, `Kodi`, `SmartTube`, `OTT Navigator`, `VRadio`, `Solid Explorer`, `Android TV`) are property of their respective owners and are used strictly for local device and application identification within Home Assistant. This project is an independent open-source integration and is not affiliated with or endorsed by Xiaomi Inc.

---

## Credits & License

- Built on top of the open-source [androidtvremote2](https://github.com) library by [@tronikos](https://github.com).
- Created and maintained by **@tonynine99** — Independent / Freedom Open Source under the **MIT License**.
