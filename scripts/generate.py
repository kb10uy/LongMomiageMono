from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from math import radians, tan
from multiprocessing import get_context
from unicodedata import category

from fontTools import subset
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from accessibility import add_accessibility
from config import CELL, FAMILIES, NERD, OUT, REVISION, ROOT, SRC, STYLES, TEXT_RISE, VERSION, width
from julia_features import import_julia_features
from release import package_release
from terminal import CENTER, POWERLINE, align_monaspace, position_above_marks, separator_transform


def supplement(font, weight, skew):
    # Share supplemental glyphs across the five families of a given style.
    seen = set(font.getBestCmap())
    seen.discard(0x0312)  # Krypton lacks this combining mark.
    files = [NERD, f"JuliaMono-{weight}.ttf", f"SourceHanSans-{weight}.otf"]
    for filename in files:
        source = TTFont(SRC / filename)
        glyphs = source.getGlyphSet()
        for cp, name in source.getBestCmap().items():
            if cp in seen or (filename == NERD and cp < 0xE000):
                continue
            seen.add(cp)
            advance = width(cp)
            original = glyphs[name].width
            scale = CELL / 1200
            if "CFF " in source:
                scale = 2
                if original >= 900:
                    scale = 2.4 if advance == 2 * CELL else 2.2
            if advance and original:
                scale = min(scale, advance / original)
            dx = (advance - original * scale) / 2
            dy = 57 if "CFF " in source else 0
            if filename.startswith("JuliaMono"):
                kind = category(chr(cp))
                if kind in ("Mn", "Me"):
                    # Preserve the source's cell-relative offsets over the preceding cell.
                    dx = -CELL
                if advance != 2 * CELL and kind != "Co":
                    dy = TEXT_RISE
            shear = skew
            if filename == NERD:
                shear = 0
                scale = CELL / original
                dx = 0
                dy = CENTER - scale * 614
            dx -= 700 * shear
            pen = TTGlyphPen(None)
            target = Cu2QuPen(pen, 1, reverse_direction=True) if "CFF " in source else pen
            outline = DecomposingRecordingPen(glyphs)
            glyphs[name].draw(outline)
            transform = (scale, 0, scale * shear, scale, dx, dy)
            if filename == NERD and cp in POWERLINE:
                transform = separator_transform(source, name, CELL)
            outline.replay(TransformPen(target, transform))
            glyph = pen.glyph()
            glyph.recalcBounds(None)
            yield cp, glyph, (advance, getattr(glyph, "xMin", 0))


def enable_code_ligatures(font):
    # Retain the individual stylistic sets and expose their lookups via liga.
    records = font["GSUB"].table.FeatureList.FeatureRecord
    features = {r.FeatureTag: r.Feature for r in records}
    liga = features["liga"]
    indices = set(liga.LookupListIndex)
    for number in range(1, 11):
        indices.update(features[f"ss{number:02}"].LookupListIndex)
    liga.LookupListIndex = sorted(indices)
    liga.LookupCount = len(indices)


def prune_unused(font):
    # Keep every encoded character, all layout features and composite dependencies.
    # Replacing the cmap and importing JuliaMono can leave unreachable glyphs.
    options = subset.Options()
    options.layout_features = ["*"]
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.notdef_outline = True
    keep = subset.Subsetter(options=options)
    keep.populate(unicodes=font.getBestCmap())
    before = len(font.getGlyphOrder())
    keep.subset(font)
    return before - len(font.getGlyphOrder())



def load_monaspace(source, weight, italic):
    font = TTFont(SRC / f"Monaspace {source} Var.ttf")
    axes = dict(wght=weight, wdth=100, slnt=-11 if italic else 0)
    instantiateVariableFont(font, axes, inplace=True)
    return font


def prepare_base(source, bold, italic):
    weight = 700 if bold else 400
    font = load_monaspace(source, weight, italic)
    del font["STAT"]
    # Free unused glyph IDs and replace overlapping private-use icons.
    options = subset.Options()
    options.layout_features = ["*"]
    options.name_IDs = ["*"]
    options.glyph_names = True
    keep = subset.Subsetter(options=options)
    icons = TTFont(SRC / NERD).getBestCmap()
    keep.populate(unicodes=set(font.getBestCmap()) - {i for i in icons if i >= 0xE000})
    keep.subset(font)
    space = font.getBestCmap()[32]
    assert font["hmtx"][space][0] == CELL and font["head"].unitsPerEm == 2000
    upright = load_monaspace(source, weight, False) if italic else font
    align_monaspace(font, upright, CELL)
    return font


def supplemental_glyphs(font, weight, skew):
    shared = {}
    extra = {}
    for cp, glyph, metric in supplement(font, weight, skew):
        name = f"lmm{cp:X}"
        # Preserve U+2800 as a distinct blank for the JSSQ braille lookup.
        if cp != 0x2800:
            name = shared.setdefault((glyph.compile(None), metric), name)
        extra[cp] = name, glyph, metric
    return extra


def merge_glyphs(font, extra):
    cmap = font.getBestCmap().copy()
    metrics = font["hmtx"].metrics
    glyf = font["glyf"]
    # Some fullwidth symbols share a base glyph with narrow characters.
    # Give each changed mapping its own outline so lookup targets stay intact.
    base = font.getGlyphSet()
    for cp, name in list(cmap.items()):
        advance = width(cp)
        old = metrics[name][0]
        if old == advance:
            continue
        outline = DecomposingRecordingPen(base)
        base[name].draw(outline)
        pen = TTGlyphPen(None)
        outline.replay(TransformPen(pen, (1, 0, 0, 1, (advance - old) / 2, 0)))
        glyph = pen.glyph()
        glyph.recalcBounds(None)
        alias = f"wide{cp:X}"
        cmap[cp] = alias
        glyf[alias] = glyph
        metrics[alias] = advance, getattr(glyph, "xMin", 0)
    for cp, (name, glyph, metric) in extra.items():
        if cp in cmap:
            continue
        cmap[cp] = name
        if name in glyf.glyphs:
            continue
        glyf.glyphs[name] = glyph
        glyf.glyphOrder.append(name)
        metrics[name] = metric
    font.setGlyphOrder(glyf.glyphOrder)
    FontBuilder(font=font).setupCharacterMap(cmap)
    return cmap


def set_metadata(font, family, style, bold, italic, skew):
    subfamily = style.replace("BoldItalic", "Bold Italic")
    ps = family.replace(" ", "") + "-" + style
    names = font["name"]
    designers = ["kb10uy", names.getDebugName(9)]
    names.names = [n for n in names.names if n.nameID >= 256]
    for path in ("JuliaMono-Regular.ttf", "SourceHanSans-Regular.otf"):
        with TTFont(SRC / path) as source:
            designers.append(source["name"].getDebugName(9))
    values = {
        0: (ROOT / "OFL.txt").read_text().split("\n\n", 1)[0],
        1: family,
        2: subfamily,
        3: f"{VERSION};{ps}",
        4: f"{family} {subfamily}",
        5: f"Version {REVISION}; {VERSION}",
        6: ps,
        8: "kb10uy",
        9: ", ".join(filter(None, designers)),
        10: (f"{family} is a monospaced programming font for Japanese and Latin text. "
             "It combines Monaspace, Source Han Sans and JuliaMono with Nerd Fonts icons."),
        11: "https://github.com/kb10uy/LongMomiageMono",
        12: "https://github.com/kb10uy",
        13: "SIL Open Font License 1.1. See OFL.txt and licenses/ for credits and terms.",
        14: "https://openfontlicense.org/",
        16: family,
        17: subfamily,
    }
    names.setName(
        f"{family} は、日本語と欧文を併記できるプログラミング用等幅フォントです。"
        "Monaspace、源ノ角ゴシック、JuliaMono を合成し、Nerd Fonts のアイコンを収録しています。",
        10, 3, 1, 0x411,
    )
    for key, value in values.items():
        names.setName(value, key, 3, 1, 0x409)
    font["head"].fontRevision = float(REVISION)
    os2 = font["OS/2"]
    os2.achVendID = "NONE"
    os2.fsType = 0
    # Halfwidth and fullwidth glyphs have distinct advances.
    font["post"].isFixedPitch = 0
    font["head"].macStyle = int(bold) | (int(italic) << 1)
    font["post"].formatType = 3.0
    font["post"].italicAngle = -11 if italic else 0
    font["hhea"].caretSlopeRise = 1000
    font["hhea"].caretSlopeRun = round(1000 * skew)
    os2.fsSelection = 128 | (32 if bold else 0) | int(italic) | (64 if style == "Regular" else 0)
    os2.usWeightClass = 700 if bold else 400
    font.recalcTimestamp = False
    os2.recalcUnicodeRanges(font)
    os2.recalcCodePageRanges(font)
    # Share the text line center with the terminal graphics.
    os2.sTypoAscender, os2.sTypoDescender = CENTER + 1000, CENTER - 1000
    font["hhea"].ascent, font["hhea"].descent = CENTER + 1300, CENTER - 1300
    glyf = font["glyf"]
    os2.sTypoLineGap = font["hhea"].lineGap = 0
    os2.usWinAscent = max(getattr(g, "yMax", 0) for g in glyf.glyphs.values())
    os2.usWinDescent = -min(getattr(g, "yMin", 0) for g in glyf.glyphs.values())
    return ps


def build_style(style):
    bold = style in ("Bold", "BoldItalic")
    italic = style in ("Italic", "BoldItalic")
    weight = "Bold" if bold else "Regular"
    skew = tan(radians(11)) if italic else 0
    extra = None
    for source, label in FAMILIES.items():
        family = "Long Momiage Mono " + label
        font = prepare_base(source, bold, italic)
        if extra is None:
            extra = supplemental_glyphs(font, weight, skew)
        cmap = merge_glyphs(font, extra)
        enable_code_ligatures(font)
        # Reclaim replaced glyphs before Iodine temporarily crosses 65535 IDs.
        removed = prune_unused(font)
        import_julia_features(font, SRC / f"JuliaMono-{weight}.ttf", CELL, skew)
        add_accessibility(font, bold, skew)
        position_above_marks(font, CELL, skew)
        removed += prune_unused(font)
        total = len(font.getGlyphOrder())
        print(f"{family} {style}: {total} glyphs ({removed} unused removed)", flush=True)
        if total > 65535:
            raise ValueError(f"{family} {style} exceeds the glyph limit by {total - 65535}")
        ps = set_metadata(font, family, style, bold, italic, skew)
        path = OUT / (ps + ".ttf")
        font.save(path)
        with TTFont(path) as check:
            if check.getBestCmap().keys() != cmap.keys():
                raise ValueError(f"{path.name}: character map changed on save")


def main():
    parser = ArgumentParser(description="Build and package all 20 Long Momiage Mono TTFs.")
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 5))
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context("spawn")) as pool:
        list(pool.map(build_style, STYLES))
    package_release()


if __name__ == "__main__":
    main()
