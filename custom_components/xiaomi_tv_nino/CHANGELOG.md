# Changelog

All notable changes to **Xiaomi TV 4S (ARU / NINO)** are documented in this file.

## - 2026-12-27 — "Italian Boutique" Grand Finale
### Added
- **Local App Artwork Proxy (`icons/`):** Automatically displays crisp local PNG artwork (`SmartTube`, `OTT Navigator`, `Kodi`, `VRadio`, `Solid Explorer`, `Xiaomi Home`, `TV Manager`, `Live TV / HDMI`) on the Media Player card when an app is running, while keeping the clean default TV icon on the Home Screen.
- **Documentation & Showcase:** Added full `README.md`, `LICENSE` (MIT), `CHANGELOG.md`, and ready-to-use Lovelace YAML dashboard.

### Changed
- **Boutique Monochrome Typography:** Separated Inputs (`◫ ▸ Live TV`, `◫ ▸ HDMI 1`, `◫ ▸ HDMI 2 (ARC)`, `◫ ▸ HDMI 3`) from Applications (`◳ ▸ ...`) so entities group cleanly without mixing alphabetically.
- **Mobile Glyph Polish:** Replaced system-colored mobile emojis (`⏺`, `⏹`, `⏯`, `🔇`, `🔉`, `🔊`, `📺`) with pure monochrome geometric glyphs (`●`, `■`, `▸‖`, `✕`, `−`, `+`).

## - 2026-12-27 — Smart Slot App Launcher
### Added
- **Zero-APK Smart Slot Launcher:** Added configurable launcher slots (`Slot 1`–`Slot 8` or `Disabled`) in Setup and Options for `OTT Navigator`, `VRadio`, `Xiaomi Home`, `TV Manager`, `Solid Explorer`, and `Kodi` with active-app protection (`current_app` check).

## - 2026-12-27 — Hardware Inputs & Instant Standby Wake
### Added
- **Direct MediaTek Passthrough Inputs:** Proven hardware URI switches for `Live TV`, `HDMI 1` (`HW2`), `HDMI 2 (ARC)` (`HW3`, waking PlayStation via HDMI-CEC), and `HDMI 3` (`HW4`).
- **Diagnostic Action (`xiaomi_tv_nino.send_raw`):** Added developer action for sending raw Android TV keycodes, deep-link URIs, or Input+OK macros.

### Fixed
- **Instant Standby Wake:** Added `KEYCODE_WAKEUP` alongside Wake-on-LAN Magic Packet to eliminate the 16-second dead zone when waking from Standby.

## - 2026-12-26 — Built-in Energy Ledger
### Added
- **Plug-and-Play Energy Ledger (`☇`):** Built-in kWh accumulator with automatic monthly rollover, persistent storage, and `☇ Check Consumption` persistent notification receipt.

## - 2026-12-26 — Initial Release
### Added
- Native local-push integration over Android TV Remote v2 (`:6466` / `:6467`) with zero ADB required, 17 remote buttons, direct `SmartTube` launcher, Wake-on-LAN, and smart-plug power-cycle fallback.
