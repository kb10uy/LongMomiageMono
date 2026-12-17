import re
from argparse import ArgumentParser
from functools import cache
from pathlib import Path

import freetype
import uharfbuzz as hb
from PIL import Image

from config import FAMILIES, HAN, HAN_NAMES, OUT, ROOT

DOCS = ROOT / "docs"
IMAGES = DOCS / "images"

NAVY = "#27304a"
SLATE = "#3d4a70"
PEACH = "#ffd09a"
WHITE = "#eef2fd"
PALE_BLUE = "#b9cdf3"
PAPER = "#f8faff"
BANDS = {"Fluorine": "#e6eefc", "Chlorine": "#cbdcf8", "Bromine": "#afc8f3",
         "Iodine": "#8fb3ed", "Astatine": "#6e9ce3"}
OFF, ON = BANDS["Fluorine"], BANDS["Iodine"]

WIDTH = 1600
MARGIN = 64
GUTTER = 32
TITLE_HEIGHT = 92
TILE_WIDTH, TILE_GAP = 366, 24

IDENTITY = freetype.Matrix(0x10000, 0, 0, 0x10000)
NO_LIGATURES = {"liga": False, "calt": False}

HAN_LABELS = {name: japanese for name, (_, japanese) in HAN_NAMES.items()} | {"Stick": "Stick"}

LEAN_CODE = """\
def Implies (𝒫 𝒬 : Prop) : Prop := 𝒫 → 𝒬
infixr:25 " ⟹ " => Implies

theorem impTrans {𝒫 𝒬 𝒮 : Prop}
    (h₁ : 𝒫 ⟹ 𝒬) (h₂ : 𝒬 ⟹ 𝒮) :
    𝒫 ⟹ 𝒮 :=
  fun h => h₂ (h₁ h)"""
LEAN_KEYWORDS = {"def", "infixr", "theorem", "fun", "Prop"}
LEAN_SYMBOLS = "𝒫𝒬𝒮⟹"

CONFUSABLES = (("LKAN", "ひらがなとカタカナ", "へヘ"), ("LHAN", "漢数字と長音符", "一ー"),
               ("LWAV", "波ダッシュと全角チルダ", "〜～"), ("LSPC", "全角スペース", "[　]"))
MONASPACE_FEATURES = (("ss01", 1, "!= ==="), ("ss02", 1, "<= >="), ("ss03", 1, "-> ~>"), ("ss04", 1, "</ />"),
                      ("ss05", 1, "|> <|"), ("ss09", 1, "<=> >>"), ("cv01", 2, "0"), ("cv31", 1, "*"))
JULIA_FEATURES = (("JSSB", 1, "@"), ("JSSD", 1, "0"), ("JSSF", 1, "a"), ("JSSP", 1, "() {}"),
                  ("JSSO", 1, "𝒜ℬ"), ("JSSQ", 1, "⠁⠃⠿"), ("JCVE", 1, "<= >="), ("JCVB", 1, "7"))
JAPANESE_FEATURES = (("LSPC", "全角スペース", "[　]", 206), ("LKAN", "仮名と長音符", "へヘ べベ ぺペ ー", 464),
                     ("LHAN", "漢字とカタカナ", "一ー 二ニ 工エ", 390), ("LWAV", "全角チルダ", "～〜", 180))


@cache
def load_font(path):
    font = hb.Font(hb.Face(path.read_bytes()))
    return freetype.Face(str(path)), font


class Canvas:
    def __init__(self, width, height, fonts):
        self.image = Image.new("RGB", (width, height), NAVY)
        self.fonts = fonts

    def fill(self, x, y, width, height, color):
        self.image.paste(color, (x, y, x + width, y + height))

    def shape(self, text, size, family, style, features):
        face, font = load_font(self.fonts / f"LongMomiageMono{family}-{style}.ttf")
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, features)
        return face, buf, size / face.units_per_EM

    def measure(self, text, size, family="Fluorine", style="Regular", features=None):
        _, buf, scale = self.shape(text, size, family, style, features)
        return sum(pos.x_advance for pos in buf.glyph_positions) * scale

    def text(self, text, x, middle, size, color=NAVY, family="Fluorine", style="Regular", features=None, align=0):
        face, buf, scale = self.shape(text, size, family, style, features)
        x -= sum(pos.x_advance for pos in buf.glyph_positions) * scale * align
        baseline = round(middle + (face.ascender + face.descender) / 2 * scale)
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

    def name(self, x, middle, size):
        x = self.text("Long", x, middle, size, PEACH, style="Bold")
        self.text(" Momiage Mono", x, middle, size, WHITE, style="Bold")

    def title(self, text, note="Fluorine Regular"):
        self.text(text, MARGIN, TITLE_HEIGHT / 2, 34, WHITE, style="Bold")
        self.text(note, WIDTH - MARGIN, TITLE_HEIGHT / 2, 24, PALE_BLUE, align=1)

    def feature_heading(self, tag, description, x, y, width, padding):
        self.fill(x, y, width, 96, SLATE)
        self.text(tag, x + padding, y + 33, 30, WHITE, style="Bold")
        self.text(description, x + padding, y + 66.75, 22, PALE_BLUE)

    def save(self, path):
        self.image.save(path, optimize=True)
        print(path)


def tile_position(index):
    return GUTTER + (TILE_WIDTH + TILE_GAP) * (index % 4), index // 4


def social_card(fonts):
    width, height, header, band = 1280, 640, 165, 95
    canvas = Canvas(width, height, fonts)
    canvas.name(MARGIN, 48, 84)
    x = canvas.text("日本語コーディングフォント", MARGIN, 129, 26, WHITE)
    canvas.text("Japanese coding font in five styles", x + 36, 129, 26, PALE_BLUE)
    for i, family in enumerate(FAMILIES.values()):
        top = header + band * i
        canvas.fill(0, top, width, band, BANDS[family])
        canvas.text("イーハトーヴォのquick brown fox", MARGIN, top + 46, 50, family=family, style="Bold")
        canvas.text(family, width - MARGIN, top + 46, 25, family=family, style="Bold", align=1)
    canvas.save(DOCS / "social-card.png")


def header(fonts):
    canvas = Canvas(WIDTH, 400, fonts)
    canvas.name(MARGIN - 4, 93.4, 139)
    sources = (("Monaspace", "Fluorine"), ("JuliaMono", "Fluorine"), ("源ノ角ゴシック", "Fluorine"),
               ("源ノ明朝", "Iodine"), ("Stick", "Bromine"), ("Zen Maru Gothic", "Astatine"))
    runs = [run for text, family in sources for run in (("+", "Fluorine", PEACH), (text, family, WHITE))][1:]
    used = sum(canvas.measure(text, 36, family) for text, family, _ in runs)
    gap = (WIDTH - 2 * MARGIN - used) / (len(runs) - 1)
    x = MARGIN
    for text, family, color in runs:
        x = canvas.text(text, x, 223.3, 36, color, family) + gap
    canvas.text("...comes with Nerd Fonts Patch!", WIDTH - MARGIN, 290.1, 30, PALE_BLUE, "Astatine", align=1)
    for i, color in enumerate(BANDS.values()):
        canvas.fill(320 * i, 352, 320, 48, color)
    canvas.save(IMAGES / "header.png")


def variants(fonts):
    heading, band, columns = 76, 140, (MARGIN, 380, 1364)
    canvas = Canvas(WIDTH, heading + band * len(FAMILIES), fonts)
    for x, text in zip(columns, ("スタイル", "サンプル・Regular", "字形の比較"), strict=True):
        canvas.text(text, x, heading / 2, 26, WHITE, style="Bold")
    for i, (monaspace, family) in enumerate(FAMILIES.items()):
        top = heading + band * i
        canvas.fill(0, top, WIDTH, band, BANDS[family])
        canvas.text(family, columns[0], top + 41.4, 40, family=family, style="Bold")
        canvas.text(f"Monaspace {monaspace}", columns[0], top + 80.7, 21)
        canvas.text(HAN_LABELS[HAN[family][0]], columns[0], top + 109.3, 21)
        canvas.text("イーハトーヴォのquick brown fox及びlazy dogが、", columns[1], top + 48.2, 32, family=family)
        canvas.text("コンピューターの世界を広げたWindowsをもたらし、", columns[1], top + 91.8, 32, family=family)
        canvas.text("0O 1Il", columns[2], top + 70, 46, family=family)
    canvas.save(IMAGES / "variants.png")


def highlight_lean(fonts):
    split, band = 1136, 115
    canvas = Canvas(WIDTH, TITLE_HEIGHT + band * len(LEAN_SYMBOLS), fonts)
    canvas.text("Lean 4", MARGIN, TITLE_HEIGHT / 2, 34, WHITE, style="Bold")
    for i, line in enumerate(LEAN_CODE.splitlines()):
        x = MARGIN
        for token in re.findall(rf"[{LEAN_SYMBOLS}]|\w+|[^\w{LEAN_SYMBOLS}]+", line):
            color = PEACH if token in LEAN_SYMBOLS else ON if token in LEAN_KEYWORDS else WHITE
            x = canvas.text(token, x, 145.25 + 58.5 * i, 39, color, features=NO_LIGATURES)
    canvas.text("JuliaMono 由来の字形", split + 40, TITLE_HEIGHT / 2, 27, WHITE, style="Bold")
    for i, (symbol, color) in enumerate(zip(LEAN_SYMBOLS, BANDS.values())):
        top = TITLE_HEIGHT + band * i
        canvas.fill(split, top, WIDTH - split, band, color)
        canvas.text(symbol, split + 40, top + band / 2, 68)
        canvas.text(f"U+{ord(symbol):04X}", split + 160, top + band / 2, 32)
    canvas.save(IMAGES / "highlight-lean.png")


def highlight_japanese(fonts):
    half = 156
    canvas = Canvas(WIDTH, TITLE_HEIGHT + 96 + 2 * half + GUTTER, fonts)
    canvas.title("日本語の紛らわしい文字")
    for i, (tag, description, sample) in enumerate(CONFUSABLES):
        x, _ = tile_position(i)
        canvas.feature_heading(tag, description, x, TITLE_HEIGHT, TILE_WIDTH, GUTTER)
        for j, (label, features, color) in enumerate((("標準", None, OFF), ("オン", {tag: 1}, ON))):
            top = TITLE_HEIGHT + 96 + half * j
            canvas.fill(x, top, TILE_WIDTH, half, color)
            canvas.text(label, x + GUTTER, top + 72, 24)
            canvas.text(sample, x + TILE_WIDTH - GUTTER, top + 72, 84, features=features, align=1)
    canvas.save(IMAGES / "highlight-japanese.png")


def feature_tiles(fonts, title, items, off_label, base, filename):
    heading, half = 56, 92
    tile = heading + 2 * half
    canvas = Canvas(WIDTH, TITLE_HEIGHT + 2 * tile + TILE_GAP + GUTTER, fonts)
    canvas.title(title)
    for i, (tag, value, sample) in enumerate(items):
        x, row = tile_position(i)
        y = TITLE_HEIGHT + (tile + TILE_GAP) * row
        canvas.fill(x, y, TILE_WIDTH, heading, SLATE)
        canvas.text(tag if value == 1 else f"{tag} = {value}", x + GUTTER, y + heading / 2, 28, WHITE, style="Bold")
        for j, (label, features, color) in enumerate(((off_label, base, OFF), ("オン", base | {tag: value}, ON))):
            top = y + heading + half * j
            canvas.fill(x, top, TILE_WIDTH, half, color)
            canvas.text(label, x + GUTTER, top + half / 2, 24)
            canvas.text(sample, x + (TILE_WIDTH + 64) / 2, top + half / 2, 54, features=features, align=0.5)
    canvas.save(IMAGES / filename)


def features_monaspace(fonts):
    feature_tiles(fonts, "プログラミング合字と代替字形", MONASPACE_FEATURES, "オフ", NO_LIGATURES, "features-monaspace.png")


def features_juliamono(fonts):
    feature_tiles(fonts, "JuliaMono 由来の代替字形", JULIA_FEATURES, "標準", {}, "features-juliamono.png")


def features_japanese(fonts):
    heading, band, label_width = 96, 92, 232
    rows = [("タグなし", "Fluorine", PAPER, False), *((name, name, BANDS[name], True) for name in FAMILIES.values())]
    canvas = Canvas(WIDTH, 2 * GUTTER + heading + band * len(rows), fonts)
    canvas.text("ファミリー", MARGIN, GUTTER + heading / 2, 26, WHITE, style="Bold")
    for i, (label, family, color, enabled) in enumerate(rows):
        top = GUTTER + heading + band * i
        canvas.fill(GUTTER, top, label_width, band, color)
        canvas.text(label, MARGIN, top + band / 2, 36 if enabled else 32, family=family, style="Bold")
    x = GUTTER + label_width + 16
    for tag, description, sample, width in JAPANESE_FEATURES:
        canvas.feature_heading(tag, description, x, GUTTER, width, 20)
        for i, (_, family, color, enabled) in enumerate(rows):
            top = GUTTER + heading + band * i
            canvas.fill(x, top, width, band, color)
            if enabled and tag == "LHAN" and HAN[family][0] == "SourceHanSerif":
                canvas.text("対象外（明朝体）", x + 20, top + band / 2, 24)
            else:
                canvas.text(sample, x + 20, top + band / 2, 40, family=family, features={tag: enabled})
        x += width + 16
    canvas.save(IMAGES / "features-japanese.png")


def main():
    parser = ArgumentParser()
    parser.add_argument("--fonts", type=Path, default=OUT)
    args = parser.parse_args()
    for draw in (social_card, header, variants, highlight_lean, highlight_japanese,
                 features_monaspace, features_juliamono, features_japanese):
        draw(args.fonts)


if __name__ == "__main__":
    main()
