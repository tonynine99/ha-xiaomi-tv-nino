from __future__ import annotations

DOMAIN = "xiaomi_tv_nino"
CONF_HOST = "host"
CONF_NAME = "name"
CONF_MAC = "mac"
CONF_WAKE_ENTITY = "wake_entity"
CONF_POWER_CYCLE_WAKE = "power_cycle_wake"
CONF_POWER_SENSOR = "power_sensor"

CONF_SLOT_OTT = "slot_ott"
CONF_SLOT_VRADIO = "slot_vradio"
CONF_SLOT_XIAOMI_HOME = "slot_xiaomi_home"
CONF_SLOT_TV_MANAGER = "slot_tv_manager"
CONF_SLOT_SOLID_EXPLORER = "slot_solid_explorer"
CONF_SLOT_KODI = "slot_kodi"
CONF_SETTINGS_STEPS = "settings_steps"

DEFAULT_NAME = "Xiaomi TV 4S"
DEFAULT_PORT_REMOTE = 6466
DEFAULT_PORT_PAIRING = 6467

POWER_CYCLE_DELAY = 4
WAKE_COOLDOWN_SECONDS = 20

CERT_FILE = "xiaomi_tv_nino_cert.pem"
KEY_FILE = "xiaomi_tv_nino_key.pem"
ENERGY_FILE = "xiaomi_tv_nino_energy.json"

REMOTE_KEYS: dict[str, tuple[str, str, str]] = {
    "up": ("◈ ▲ Up", "DPAD_UP", "mdi:chevron-up"),
    "right": ("◈ ▶ Right", "DPAD_RIGHT", "mdi:chevron-right"),
    "down": ("◈ ▼ Down", "DPAD_DOWN", "mdi:chevron-down"),
    "left": ("◈ ◀ Left", "DPAD_LEFT", "mdi:chevron-left"),
    "select": ("◈ ● Select (OK)", "DPAD_CENTER", "mdi:check-circle-outline"),
    "back": ("◈ ↩ Back", "BACK", "mdi:arrow-left"),
    "home": ("◈ ⌂ Home", "HOME", "mdi:home"),
    "apps": ("◈ ⊞ Apps", "LONG_HOME", "mdi:apps"),
    "channel_up": ("◉ △ Channel Up", "CHANNEL_UP", "mdi:chevron-up-box"),
    "channel_down": ("◉ ▽ Channel Down", "CHANNEL_DOWN", "mdi:chevron-down-box"),
    "mute": ("◉ ✕ Mute", "VOLUME_MUTE", "mdi:volume-off"),
    "volume_down": ("◉ − Volume Down", "VOLUME_DOWN", "mdi:volume-minus"),
    "volume_up": ("◉ + Volume Up", "VOLUME_UP", "mdi:volume-plus"),
    "play_pause": ("◰ ▸‖ Play / Pause", "MEDIA_PLAY_PAUSE", "mdi:play-pause"),
    "stop": ("◰ ■ Stop", "MEDIA_STOP", "mdi:stop"),
    "power_on": ("◲ ⏻ Power On", "POWER_ON", "mdi:power-plug"),
    "power_off": ("◲ ⏻ Power Off", "POWER", "mdi:power"),
    "reboot_tv": ("◲ ↻ Reboot TV", "REBOOT_TV", "mdi:restart"),
}

APP_BUTTONS: dict[str, tuple[str, str, str]] = {
    "launch_smarttube": ("◳ ▸ SmartTube", "https://youtube.com", "mdi:youtube"),
    "launch_live_tv": ("◫ ▸ Live TV", "content://android.media.tv/channel/1", "mdi:television-classic"),
    "launch_hdmi_1": (
        "◫ ▸ HDMI 1",
        "content://android.media.tv/passthrough/com.mediatek.tvinput%2F.hdmi.HDMIInputService%2FHW2",
        "mdi:hdmi-port",
    ),
    "launch_hdmi_2": (
        "◫ ▸ HDMI 2 (ARC)",
        "content://android.media.tv/passthrough/com.mediatek.tvinput%2F.hdmi.HDMIInputService%2FHW3",
        "mdi:hdmi-port",
    ),
    "launch_hdmi_3": (
        "◫ ▸ HDMI 3",
        "content://android.media.tv/passthrough/com.mediatek.tvinput%2F.hdmi.HDMIInputService%2FHW4",
        "mdi:hdmi-port",
    ),
}

SLOT_APP_BUTTONS: dict[str, tuple[str, str, str, str, int]] = {
    "launch_ott": (
        "◳ ▸ OTT Navigator",
        CONF_SLOT_OTT,
        "studio.scillarium.ottnavigator",
        "mdi:television-play",
        1,
    ),
    "launch_vradio": (
        "◳ ▸ VRadio",
        CONF_SLOT_VRADIO,
        "com.ilv.vradio",
        "mdi:radio",
        3,
    ),
    "launch_xiaomi_home": (
        "◳ ▸ Xiaomi Home",
        CONF_SLOT_XIAOMI_HOME,
        "com.xiaomi.smarthome.tv.global4",
        "mdi:home-automation",
        4,
    ),
    "launch_tv_manager": (
        "◳ ▸ TV Manager",
        CONF_SLOT_TV_MANAGER,
        "com.xiaomi.mitv.tvmanager",
        "mdi:tune-variant",
        5,
    ),
    "launch_solid_explorer": (
        "◳ ▸ Solid Explorer",
        CONF_SLOT_SOLID_EXPLORER,
        "pl.solidexplorer2",
        "mdi:folder-multiple",
        6,
    ),
    "launch_kodi": (
        "◳ ▸ Kodi",
        CONF_SLOT_KODI,
        "org.xbmc.kodi",
        "mdi:kodi",
        7,
    ),
}

APP_ICONS: dict[str, str] = {
    "studio.scillarium.ottnavigator": "ottnavigator.png",
    "org.smarttube.stable": "smarttube.png",
    "com.liskovsoft.smarttubetv.beta": "smarttube.png",
    "com.liskovsoft.smarttubetv.stable": "smarttube.png",
    "com.google.android.youtube.tv": "smarttube.png",
    "com.ilv.vradio": "vradio.png",
    "com.xiaomi.smarthome.tv.global4": "xiaomihome.png",
    "com.xiaomi.smarthome": "xiaomihome.png",
    "com.xiaomi.mitv.tvmanager": "tvmanager.png",
    "pl.solidexplorer2": "solidexplorer.png",
    "org.xbmc.kodi": "kodi.png",
    "com.mediatek.wwtv.tvcenter": "hdmi.png",
    "com.mediatek.tvinput": "hdmi.png",
    "com.android.tv.settings": "settings.png",
}

KNOWN_APPS: dict[str, str] = {
    "studio.scillarium.ottnavigator": "OTT Navigator",
    "org.smarttube.stable": "SmartTube",
    "com.liskovsoft.smarttubetv.beta": "SmartTube",
    "com.liskovsoft.smarttubetv.stable": "SmartTube",
    "com.ilv.vradio": "VRadio",
    "com.xiaomi.smarthome.tv.global4": "Xiaomi Home",
    "com.xiaomi.smarthome": "Xiaomi Home",
    "com.xiaomi.mitv.tvmanager": "TV Manager",
    "pl.solidexplorer2": "Solid Explorer",
    "org.xbmc.kodi": "Kodi",
    "com.mediatek.wwtv.tvcenter": "Live TV / HDMI",
    "com.mediatek.tvinput": "HDMI Input",
    "com.google.android.youtube.tv": "YouTube",
    "com.google.android.tvlauncher": "Home Screen",
    "com.xiaomi.mitv.tvhome": "Xiaomi PatchWall",
    "com.android.tv.settings": "Settings",
    "com.android.vending": "Google Play",
    "ru.kinopoisk.tv": "Kinopoisk",
    "ru.ivi.client": "Ivi",
    "org.videolan.vlc": "VLC Player",
}

def format_app_name(package_name: str | None) -> str | None:
    if not package_name:
        return None
    if package_name in KNOWN_APPS:
        return KNOWN_APPS[package_name]
    ignored = {"com", "org", "net", "ru", "pl", "tv", "android", "google", "app", "client", "stable", "beta", "global", "global4"}
    parts = [p for p in package_name.split(".") if p.lower() not in ignored]
    raw = parts[-1] if parts else package_name.split(".")[-1]
    return raw.replace("_", " ").replace("-", " ").title()
