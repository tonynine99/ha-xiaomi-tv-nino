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
DEFAULT_IPTV_URL = "ottnavigator://"
DEFAULT_SMARTTUBE_URL = "https://youtube.com"

SCAN_INTERVAL_SLEEP = 25
POWER_CYCLE_DELAY = 4
WAKE_COOLDOWN_SECONDS = 20
POWER_ON_THRESHOLD_WATTS = 20.0

CERT_FILE = "xiaomi_tv_nino_cert.pem"
KEY_FILE = "xiaomi_tv_nino_key.pem"

REMOTE_KEYS: dict[str, tuple[str, str, str]] = {
    "power_off": ("Power Off", "POWER", "mdi:power"),
    "home": ("Home", "HOME", "mdi:home"),
    "back": ("Back", "BACK", "mdi:arrow-left"),
    "menu": ("Menu", "MENU", "mdi:menu"),
    "settings": ("Settings", "SETTINGS", "mdi:cog"),
    "input": ("Input Source", "TV_INPUT", "mdi:video-input-hdmi"),
    "up": ("Up", "DPAD_UP", "mdi:chevron-up"),
    "down": ("Down", "DPAD_DOWN", "mdi:chevron-down"),
    "left": ("Left", "DPAD_LEFT", "mdi:chevron-left"),
    "right": ("Right", "DPAD_RIGHT", "mdi:chevron-right"),
    "select": ("Select (OK)", "DPAD_CENTER", "mdi:check-circle-outline"),
    "volume_up": ("Volume Up", "VOLUME_UP", "mdi:volume-plus"),
    "volume_down": ("Volume Down", "VOLUME_DOWN", "mdi:volume-minus"),
    "mute": ("Mute", "VOLUME_MUTE", "mdi:volume-off"),
    "channel_up": ("Channel Up", "CHANNEL_UP", "mdi:chevron-up-box"),
    "channel_down": ("Channel Down", "CHANNEL_DOWN", "mdi:chevron-down-box"),
    "play_pause": ("Play / Pause", "MEDIA_PLAY_PAUSE", "mdi:play-pause"),
    "stop": ("Stop", "MEDIA_STOP", "mdi:stop"),
}

DIGIT_KEYS: dict[str, tuple[str, str, str]] = {
    f"digit_{d}": (f"Digit {d}", f"KEYCODE_{d}", f"mdi:numeric-{d}-box-outline")
    for d in range(10)
}

KNOWN_APPS: dict[str, str] = {
    "studio.scillarium.ottnavigator": "OTT Navigator",
    "com.liskovsoft.smarttubetv.beta": "SmartTube",
    "com.liskovsoft.smarttubetv.stable": "SmartTube",
    "com.google.android.youtube.tv": "YouTube",
    "com.google.android.tvlauncher": "Home Screen",
    "com.xiaomi.mitv.tvhome": "Xiaomi Home",
    "com.android.tv.settings": "TV Settings",
    "ru.kinopoisk.tv": "Kinopoisk",
    "ru.ivi.client": "Ivi",
    "org.videolan.vlc": "VLC Player",
}
