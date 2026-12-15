"""Shared build paths, font families and character metrics."""
from pathlib import Path
from unicodedata import category, east_asian_width

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text().strip()
MAJOR, MINOR, PATCH = map(int, VERSION.split("."))
if not (0 <= MINOR < 100 and 0 <= PATCH < 10):
    raise ValueError("The OpenType revision uses two minor digits and one patch digit")
REVISION = f"{MAJOR}.{MINOR:02}{PATCH}"
SRC = ROOT / "fonts"
OUT = ROOT / "dist"

FAMILIES = {"Neon": "Fluorine", "Argon": "Chlorine", "Krypton": "Bromine",
            "Xenon": "Iodine", "Radon": "Astatine"}
STYLES = ("Regular", "Bold", "Italic", "BoldItalic")
# Japanese glyph sources in priority order. Source Han Sans fills the few
# ideographs that Source Han Serif lacks, so every family keeps the same cmap.
HAN = {label: ("SourceHanSans",) for label in FAMILIES.values()}
HAN["Iodine"] = ("SourceHanSerif", "SourceHanSans")
HAN_NAMES = {"SourceHanSans": ("Source Han Sans", "源ノ角ゴシック"),
             "SourceHanSerif": ("Source Han Serif", "源ノ明朝")}
NERD = "SymbolsNerdFontMono-Regular.ttf"
NERD_ICON_SCALE = 1.5


CELL = 1240
TEXT_RISE = 100


def width(cp):
    char = chr(cp)
    if category(char) in ("Mn", "Me", "Cf"):
        return 0
    return CELL * (2 if east_asian_width(char) in "WF" else 1)
