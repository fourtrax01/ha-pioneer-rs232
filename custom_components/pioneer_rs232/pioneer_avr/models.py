"""Per-model capability definitions.

The VSX-92TXH is the original target. The Elite SC-65 shares the command set
but uses a 3-digit, 0.5 dB main-zone volume and 4-digit listening-mode codes.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .const import VOLUME_RAW_MAX, VOLUME_STEP_DB, VOLUME_ZERO_RAW, InputSource


@dataclass(frozen=True)
class ReceiverModel:
    """Capabilities of a particular Pioneer receiver."""

    key: str
    name: str
    input_sources: list[InputSource]
    # Zone 2 supports power, volume and source. Zone 3 is power + source only.
    has_zone_2: bool = True
    has_zone_3: bool = True
    # Main-zone volume scale (Zone 2 always uses the 2-digit, 1 dB scale).
    volume_digits: int = 2
    volume_zero_raw: int = VOLUME_ZERO_RAW
    volume_step_db: float = VOLUME_STEP_DB
    volume_raw_max: int = VOLUME_RAW_MAX
    # Digits in the XXXSR listening-mode set command (3 on the VSX-92TXH).
    listening_mode_digits: int = 3


VSX_92TXH = ReceiverModel(
    key="vsx_92txh",
    name="VSX-92TXH",
    input_sources=[
        InputSource.PHONO,
        InputSource.CD,
        InputSource.TUNER,
        InputSource.CDR,
        InputSource.DVD,
        InputSource.TV,
        InputSource.VIDEO_1,
        InputSource.MULTI_CH,
        InputSource.VIDEO_2,
        InputSource.DVR_1,
        InputSource.DVR_2,
        InputSource.IPOD,
        InputSource.XM,
        InputSource.HDMI_1,
        InputSource.HDMI_2,
        InputSource.HDMI_3,
        InputSource.BDP,
        InputSource.SIRIUS,
    ],
)

# Elite SC-65 (2012). Input list = the functions this unit reports; codes
# 06/22/23/24 were confirmed against the receiver over IP.
SC_65 = ReceiverModel(
    key="sc_65",
    name="SC-65",
    input_sources=[
        InputSource.PHONO,
        InputSource.CD,
        InputSource.TUNER,
        InputSource.CDR,
        InputSource.DVD,
        InputSource.TV,
        InputSource.SAT_CBL,
        InputSource.VIDEO_1,
        InputSource.MULTI_CH,
        InputSource.VIDEO_2,
        InputSource.DVR_1,
        InputSource.IPOD,
        InputSource.HDMI_1,
        InputSource.HDMI_2,
        InputSource.HDMI_3,
        InputSource.HDMI_4,
        InputSource.HDMI_5,
        InputSource.HDMI_6,
        InputSource.BDP,
        InputSource.NETWORK,
        InputSource.ADAPTER_PORT,
        InputSource.INTERNET_RADIO,
        InputSource.PANDORA,
        InputSource.MEDIA_SERVER,
        InputSource.FAVORITES,
        InputSource.MHL,
    ],
    volume_digits=3,
    volume_zero_raw=161,
    volume_step_db=0.5,
    volume_raw_max=185,
    listening_mode_digits=4,
)

DEFAULT_MODEL = VSX_92TXH.key
MODELS: dict[str, ReceiverModel] = {m.key: m for m in (VSX_92TXH, SC_65)}
