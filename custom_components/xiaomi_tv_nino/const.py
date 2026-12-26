from __future__ import annotations

DOMAIN = "xiaomi_tv_nino"
CONF_HOST = "host"
CONF_NAME = "name"
CONF_WAKE_ENTITY = "wake_entity"
CONF_POWER_CYCLE_WAKE = "power_cycle_wake"
CONF_POWER_SENSOR = "power_sensor"
CONF_IPTV_URL = "iptv_url"

DEFAULT_NAME = "Xiaomi TV 4S"
DEFAULT_PORT_REMOTE = 6466
DEFAULT_PORT_PAIRING = 6467
DEFAULT_IPTV_URL = "intent:#Intent;package=studio.scillarium.ottnavigator;end"

SCAN_INTERVAL_SLEEP = 25
POWER_CYCLE_DELAY = 4
WAKE_COOLDOWN_SECONDS = 20
POWER_ON_THRESHOLD_WATTS = 20.0

CERT_FILE = "xiaomi_tv_nino_cert.pem"
KEY_FILE = "xiaomi_tv_nino_key.pem"

REMOTE_KEYS: dict[str, tuple[str, str, str]] = {
    "power_off": ("Power Off", "POWER", "mdi:power"),
    "up": ("Up", "DPAD_UP", "mdi:chevron-up"),
    "down": ("Down", "DPAD_DOWN", "mdi:chevron-down"),
    "left": ("Left", "DPAD_LEFT", "mdi:chevron-left"),
    "right": ("Right", "DPAD_RIGHT", "mdi:chevron-right"),
    "select": ("Select (OK)", "DPAD_CENTER", "mdi:check-circle-outline"),
    "back": ("Back", "BACK", "mdi:arrow-left"),
    "home": ("Home", "HOME", "mdi:home"),
    "apps": ("Apps", "LONG_HOME", "mdi:apps"),
    "volume_up": ("Volume Up", "VOLUME_UP", "mdi:volume-plus"),
    "volume_down": ("Volume Down", "VOLUME_DOWN", "mdi:volume-minus"),
    "mute": ("Mute", "VOLUME_MUTE", "mdi:volume-off"),
    "channel_up": ("Channel Up", "CHANNEL_UP", "mdi:chevron-up-box"),
    "channel_down": ("Channel Down", "CHANNEL_DOWN", "mdi:chevron-down-box"),
    "play_pause": ("Play / Pause", "MEDIA_PLAY_PAUSE", "mdi:play-pause"),
    "stop": ("Stop", "MEDIA_STOP", "mdi:stop"),
}

APP_BUTTONS: dict[str, tuple[str, str, str]] = {
    "hdmi_cec": ("HDMI-CEC", "intent:#Intent;package=com.mediatek.wwtv.tvcenter;end", "mdi:hdmi-port"),
    "settings": ("Settings", "intent:#Intent;action=android.settings.SETTINGS;end", "mdi:cog"),
    "launch_ott": ("OTT Navigator", "intent:#Intent;package=studio.scillarium.ottnavigator;end", "mdi:television-classic"),
    "launch_smarttube": ("SmartTube", "https://youtube.com", "mdi:youtube"),
    "launch_vradio": ("VRadio", "intent:#Intent;package=com.ilv.vradio;end", "mdi:radio"),
    "launch_xiaomi_home": ("Xiaomi Home", "intent:#Intent;package=com.xiaomi.smarthome.tv.global4;end", "mdi:home-automation"),
    "launch_tv_manager": ("TV Manager", "intent:#Intent;package=com.xiaomi.mitv.tvmanager;end", "mdi:shield-check"),
    "launch_solid_explorer": ("Solid Explorer", "intent:#Intent;package=pl.solidexplorer2;end", "mdi:folder-open"),
    "launch_kodi": ("Kodi", "intent:#Intent;package=org.xbmc.kodi;end", "mdi:kodi"),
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
    "com.mediatek.wwtv.tvcenter": "HDMI-CEC",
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
