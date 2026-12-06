"""Constants, enums and conversions for the Pioneer VSX-92TXH RS-232 protocol.

All values are taken from vsx92txh_rs232c_commands.csv. The receiver speaks
ASCII commands terminated with a carriage return at 9600 baud, 8N1.
"""

from __future__ import annotations

from enum import Enum

# --- Serial defaults --------------------------------------------------------

DEFAULT_PORT = "/dev/ttyS0"
DEFAULT_BAUD = 9600

# --- Volume -----------------------------------------------------------------
#
# The VSX-92TXH master volume (and every model's Zone 2 volume) uses a
# 2-digit value in 1 dB steps:
#   00 = Mute, 01 = -80 dB, 81 = 0 dB, 93 = +12 dB
# Newer units such as the Elite SC-65 use a 3-digit main-zone value in 0.5 dB
# steps instead:
#   000 = Mute, 001 = -80 dB, 161 = 0 dB, 185 = +12 dB
# Both scales are described by (zero_raw, step_db, raw_max); the defaults
# below are the 2-digit scale. See ReceiverModel for the per-model values.
VOLUME_RAW_MIN = 1            # -80 dB (0 is the mute sentinel) on both scales
VOLUME_RAW_MAX = 93           # 93 = +12 dB on the 2-digit scale
VOLUME_ZERO_RAW = 81          # raw step that equals 0 dB on the 2-digit scale
VOLUME_STEP_DB = 1.0
MIN_VOLUME_DB = -80.0
MAX_VOLUME_DB = 12.0
VOLUME_DB_RANGE = MAX_VOLUME_DB - MIN_VOLUME_DB  # 92.0


def raw_to_db(
    raw: int, zero_raw: int = VOLUME_ZERO_RAW, step_db: float = VOLUME_STEP_DB
) -> float:
    """Convert a raw volume step into decibels."""
    return (raw - zero_raw) * step_db


def db_to_raw(
    db: float,
    zero_raw: int = VOLUME_ZERO_RAW,
    step_db: float = VOLUME_STEP_DB,
    raw_max: int = VOLUME_RAW_MAX,
) -> int:
    """Convert decibels into the nearest raw volume step (clamped)."""
    raw = round(db / step_db + zero_raw)
    return max(VOLUME_RAW_MIN, min(raw_max, raw))


# --- Input sources (FN / Z2F / Z3F function codes) --------------------------


class InputSource(Enum):
    """Selectable input function. Value is the 2-digit FN code."""

    PHONO = "00"
    CD = "01"
    TUNER = "02"
    CDR = "03"
    DVD = "04"
    TV = "05"
    SAT_CBL = "06"
    VIDEO_1 = "10"
    MULTI_CH = "12"
    VIDEO_2 = "14"
    DVR_1 = "15"
    DVR_2 = "16"
    IPOD = "17"
    XM = "18"
    HDMI_1 = "19"
    HDMI_2 = "20"
    HDMI_3 = "21"
    HDMI_4 = "22"
    HDMI_5 = "23"
    HDMI_6 = "24"
    BDP = "25"
    NETWORK = "26"
    SIRIUS = "27"
    HDMI_CYCLIC = "31"
    ADAPTER_PORT = "33"
    INTERNET_RADIO = "38"
    PANDORA = "41"
    MEDIA_SERVER = "44"
    FAVORITES = "45"
    MHL = "48"


# Map FN code -> InputSource for fast reply parsing.
INPUT_BY_CODE: dict[str, InputSource] = {src.value: src for src in InputSource}

# Human-friendly slug used as the Home Assistant `source` string.
INPUT_SOURCE_SLUGS: dict[InputSource, str] = {
    InputSource.PHONO: "phono",
    InputSource.CD: "cd",
    InputSource.TUNER: "tuner",
    InputSource.CDR: "cdr",
    InputSource.DVD: "dvd",
    InputSource.TV: "tv",
    InputSource.SAT_CBL: "sat_cbl",
    InputSource.VIDEO_1: "video_1",
    InputSource.MULTI_CH: "multi_ch",
    InputSource.VIDEO_2: "video_2",
    InputSource.DVR_1: "dvr_1",
    InputSource.DVR_2: "dvr_2",
    InputSource.IPOD: "ipod",
    InputSource.XM: "xm",
    InputSource.HDMI_1: "hdmi_1",
    InputSource.HDMI_2: "hdmi_2",
    InputSource.HDMI_3: "hdmi_3",
    InputSource.HDMI_4: "hdmi_4",
    InputSource.HDMI_5: "hdmi_5",
    InputSource.HDMI_6: "hdmi_6",
    InputSource.BDP: "bdp",
    InputSource.NETWORK: "network",
    InputSource.SIRIUS: "sirius",
    InputSource.HDMI_CYCLIC: "hdmi_cyclic",
    InputSource.ADAPTER_PORT: "adapter_port",
    InputSource.INTERNET_RADIO: "internet_radio",
    InputSource.PANDORA: "pandora",
    InputSource.MEDIA_SERVER: "media_server",
    InputSource.FAVORITES: "favorites",
    InputSource.MHL: "mhl",
}
SLUG_TO_INPUT: dict[str, InputSource] = {
    slug: src for src, slug in INPUT_SOURCE_SLUGS.items()
}


# --- Simple on/off style enums ----------------------------------------------


class Power(Enum):
    """Power reply digit (0 = ON, 1 = OFF/standby) per the protocol."""

    ON = "0"
    OFF = "1"


# --- Tone / bass / treble ---------------------------------------------------
#
# BA/TR use a 2-digit code: 00 = +6, 06 = 0 (flat), 12 = -6.
def tone_code_to_db(code: int) -> int:
    """Convert a BA/TR code (00..12) to decibels (+6 .. -6)."""
    return 6 - code


def tone_db_to_code(db: int) -> int:
    """Convert a bass/treble decibel value (+6 .. -6) to a BA/TR code."""
    return max(0, min(12, 6 - db))
