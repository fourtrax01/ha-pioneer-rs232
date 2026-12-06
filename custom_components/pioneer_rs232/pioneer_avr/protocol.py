"""Command builders and reply parser for the Pioneer VSX-92TXH.

Commands are plain ASCII strings; the carriage-return terminator is added by
the transport layer. Replies are decoded into ``(field, value)`` updates that
the receiver applies to its state.
"""

from __future__ import annotations

from typing import Any

from .const import INPUT_BY_CODE, InputSource, Power
from .modes import LISTENING_MODE_NAMES, LISTENING_MODE_NAMES_4, SET_LISTENING_MODES

# --- Read-only status queries ----------------------------------------------
#
# Sent on demand to populate state (never on connect — that wakes standby).
# Order is roughly the
# order a human would read the front panel.
QUERIES: dict[str, str] = {
    "power": "?P",
    "volume": "?V",
    "mute": "?M",
    "source": "?F",
    "listening_mode": "?L",
    "listening_mode_set": "?S",
    "tone": "?TO",
    "bass": "?BA",
    "treble": "?TR",
    "tuner_preset": "?PR",
    "tuner_freq": "?FR",
    "phase_control": "?IS",
    "sb_processing": "?EX",
    "mcacc": "?MC",
    "zone2_power": "?AP",
    "zone2_source": "?ZS",
    "zone2_volume": "?ZV",
    "zone3_power": "?BP",
    "zone3_source": "?ZT",
}


# --- Command builders -------------------------------------------------------


def power(on: bool, zone: str = "main") -> str:
    """Build a power on/off command for the given zone."""
    return {
        "main": ("PO", "PF"),
        "zone2": ("APO", "APF"),
        "zone3": ("BPO", "BPF"),
    }[zone][0 if on else 1]


def volume_step(up: bool, zone: str = "main") -> str:
    """Build a single volume up/down step command."""
    return {"main": ("VU", "VD"), "zone2": ("ZU", "ZD")}[zone][0 if up else 1]


def volume_set(raw: int, zone: str = "main", digits: int = 2) -> str:
    """Build an absolute volume command from a raw step.

    ``digits`` is the main-zone width (2 on the VSX-92TXH, 3 on the SC-65,
    e.g. ``161VL`` = 0 dB). Zone 2 (``ZV``) is always 2 digits.
    """
    if zone == "main":
        return f"{raw:0{digits}d}VL"
    return f"{raw:02d}ZV"


def mute(on: bool) -> str:
    """Build a (main-zone) mute on/off command."""
    return "MO" if on else "MF"


def select_source(source: InputSource, zone: str = "main") -> str:
    """Build an input-function-select command for the given zone."""
    suffix = {"main": "FN", "zone2": "ZS", "zone3": "ZT"}[zone]
    return f"{source.value}{suffix}"


def listening_mode(code: str, digits: int = 3) -> str:
    """Build a listening-mode-set command from an SR code.

    Codes are stored 3-digit; models with 4-digit codes (SC-65: ``0019SR``)
    get them zero-padded.
    """
    return f"{int(code):0{digits}d}SR" if code.isdigit() else f"{code}SR"


# Tone controls (main zone only).
TONE_TOGGLE = "TO"
BASS_UP = "BI"
BASS_DOWN = "BD"
TREBLE_UP = "TI"
TREBLE_DOWN = "TD"
STATUS_DISPLAY = "STS"


def phase_control(value: int) -> str:
    """Build a phase-control set command (0=off, 1=on, 2=full band)."""
    return f"{value}IS"


def sb_processing(value: int) -> str:
    """Build a surround-back processing set command (0=off, 1=on, 2=auto)."""
    return f"{value}EX"


def mcacc(value: int) -> str:
    """Build an MCACC memory-position set command (0=off, 1..6=memory)."""
    return f"{value}MC"


# --- Reply parser -----------------------------------------------------------
#
# Each entry: prefix -> (field, value-length, decoder). Longest/most-specific
# prefixes must be tried first; the table below is ordered accordingly.
def parse_reply(line: str) -> tuple[str, Any] | None:
    """Decode one reply line into a ``(field, value)`` state update.

    Returns ``None`` for blank lines or replies we do not track. Tolerates a
    few bytes of leading line-noise: as the RS-232 line settles on power-up the
    receiver can prepend junk to the first message (observed: ``P\\x00PWR0``).
    """
    r = _clean(line)
    if not r:
        return None
    for start in range(min(len(r), 6)):
        if (result := _parse_token(r[start:])) is not None:
            return result
    return None


def _clean(line: str) -> str:
    """Upper-case and drop non-printable bytes (e.g. NULs, replacement chars)."""
    return "".join(c for c in line.strip().upper() if 0x20 <= ord(c) <= 0x7E)


def _power(ch: str) -> Power | None:
    """Map a power digit to Power, or None if it isn't 0/1."""
    return {"0": Power.ON, "1": Power.OFF}.get(ch)


def _parse_token(r: str) -> tuple[str, Any] | None:
    """Decode a single (already-cleaned) reply token."""
    if not r:
        return None

    # Error replies: E04, E06, B00, etc. (E + 2 digits, or B00).
    if (len(r) == 3 and r[0] == "E" and r[1:].isdigit()) or r == "B00":
        return ("error", r)

    # 3-character prefixes first so they win over their 2-char neighbours.
    if r.startswith("PWR") and len(r) > 3:
        return ("power", p) if (p := _power(r[3])) else None
    if r.startswith("VOL"):
        # Raw step, kept as-is: 2- or 3-digit depending on the model. The
        # receiver converts it with the model's scale (see ReceiverModel).
        return ("volume_raw", _int(r[3:]))
    if r.startswith("MUT") and len(r) > 3:
        # 0 = mute ON (muted), 1 = mute OFF.
        return ("mute", r[3] == "0")
    if r.startswith("APR") and len(r) > 3:
        return ("zone2_power", p) if (p := _power(r[3])) else None
    if r.startswith("BPR") and len(r) > 3:
        return ("zone3_power", p) if (p := _power(r[3])) else None
    if r.startswith("Z2F"):
        return ("zone2_source", INPUT_BY_CODE.get(r[3:5]))
    if r.startswith("Z3F"):
        return ("zone3_source", INPUT_BY_CODE.get(r[3:5]))

    # 2-character prefixes.
    if r.startswith("FN"):
        return ("source", INPUT_BY_CODE.get(r[2:4]))
    if r.startswith("LM"):
        digits = r[2:]
        if len(digits) >= 4:
            # 4-digit status code (SC-65 and later, e.g. LM0101). Never fall
            # back to the 3-digit table: LM0101 is not VSX code "010".
            code = digits[:4]
            return ("listening_mode", LISTENING_MODE_NAMES_4.get(code, f"LM{code}"))
        code = digits[:3]
        return ("listening_mode", LISTENING_MODE_NAMES.get(code, f"LM{code}"))
    if r.startswith("SR"):
        raw = r[2:]
        # The ?S status reply zero-pads the set code to 4 digits (e.g. SR0006),
        # but the set-command table is keyed by 3-digit codes (006). Normalise.
        code = f"{int(raw):03d}" if raw.isdigit() else raw
        return ("listening_mode_set", SET_LISTENING_MODES.get(code, f"SR{raw}"))
    if r.startswith("TO") and len(r) > 2:
        return ("tone", r[2] == "1")
    if r.startswith("BA"):
        return ("bass_code", _int(r[2:]))
    if r.startswith("TR"):
        return ("treble_code", _int(r[2:]))
    if r.startswith("ZV"):
        return ("zone2_volume_raw", _int(r[2:]))
    if r.startswith("PR"):
        return ("tuner_preset", r[2:])
    if r.startswith("FR"):
        return ("tuner_freq", r[2:])
    if r.startswith("MC"):
        return ("mcacc", r[2:])
    if r.startswith("EX"):
        return ("sb_processing", r[2:])
    if r.startswith("IS"):
        return ("phase_control", r[2:])
    if r.startswith("XM"):
        return ("xm_channel", r[2:])
    if r.startswith("SI"):
        return ("sirius_channel", r[2:])

    return None


def _int(text: str) -> int | None:
    """Best-effort int parse; returns None on garbage."""
    try:
        return int(text)
    except ValueError:
        return None
