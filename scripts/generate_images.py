from argparse import ArgumentParser
from functools import cache
from pathlib import Path

import freetype
import uharfbuzz as hb
from PIL import Image

from config import FAMILIES, OUT, ROOT

DEST = ROOT / "docs"

NAVY = "#27304a"
PEACH = "#ffd09a"
WHITE = "#eef2fd"
PALE_BLUE = "#b9cdf3"
BANDS = {"Fluorine": "#e6eefc", "Chlorine": "#cbdcf8", "Bromine": "#afc8f3",
         "Iodine": "#8fb3ed", "Astatine": "#6e9ce3"}
SAMPLE = "イーハトーヴォのquick brown fox"
IDENTITY = freetype.Matrix(0x10000, 0, 0, 0x10000)


@cache
def load_font(path):
    return freetype.Face(str(path)), hb.Font(hb.Face(path.read_bytes()))


class Canvas:
    def __init__(self, size, background, fonts):
        self.image = Image.new("RGB", size, background)
        self.fonts = fonts

    def fill(self, box, color):
        self.image.paste(color, box)

    def text(self, text, x, baseline, size, color, family="Fluorine", style="Regular", right=False):
        face, font = load_font(self.fonts / f"LongMomiageMono{family}-{style}.ttf")
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        scale = size / face.units_per_EM
        if right:
            x -= sum(pos.x_advance for pos in buf.glyph_positions) * scale
        face.set_char_size(round(size * 64))
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
            left = round((x + pos.x_offset * scale) * 64)
            rise = round((pos.y_offset * scale - baseline) * 64)
            face.set_transform(IDENTITY, freetype.Vector(left % 64, rise % 64))
            face.load_glyph(info.codepoint, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP)
            glyph = face.glyph
            glyph.render(freetype.FT_RENDER_MODE_NORMAL)
            bitmap = glyph.bitmap
            if bitmap.width and bitmap.rows:
                mask = Image.frombytes("L", (bitmap.width, bitmap.rows), bytes(bitmap.buffer),
                                       "raw", "L", bitmap.pitch)
                self.image.paste(color, (left // 64 + glyph.bitmap_left, -(rise // 64) - glyph.bitmap_top), mask)
            x += pos.x_advance * scale
        return x

    def save(self, path):
        self.image.save(path, optimize=True)
        print(path)


def social_card(fonts):
    width, height, margin, header, band = 1280, 640, 64, 165, 95
    canvas = Canvas((width, height), NAVY, fonts)
    x = canvas.text("Long", margin, 90, 84, PEACH, style="Bold")
    canvas.text(" Momiage Mono", x, 90, 84, WHITE, style="Bold")
    x = canvas.text("日本語コーディングフォント", margin, 142, 26, WHITE)
    canvas.text("Japanese coding font in five styles", x + 36, 142, 26, PALE_BLUE)
    for i, family in enumerate(FAMILIES.values()):
        top = header + band * i
        canvas.fill((0, top, width, top + band), BANDS[family])
        canvas.text(SAMPLE, margin, top + 71, 50, NAVY, family, "Bold")
        canvas.text(family, width - margin, top + 58, 25, NAVY, family, "Bold", right=True)
    canvas.save(DEST / "social-card.png")


def main():
    parser = ArgumentParser()
    parser.add_argument("--fonts", type=Path, default=OUT)
    args = parser.parse_args()
    social_card(args.fonts)


if __name__ == "__main__":
    main()
