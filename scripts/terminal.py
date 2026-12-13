"""Align marks and terminal graphics in the 2000 UPM, 1240-unit cell."""
from copy import deepcopy
from unicodedata import category, combining

from fontTools.otlLib.builder import buildAnchor, buildLookup, buildMarkBasePosSubtable
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables import otTables as ot

from config import NERD_ICON_SCALE, TEXT_RISE, width

CENTER = 997
HEIGHT = round(2000 * 19 / 14)
BOTTOM = CENTER - HEIGHT // 2
TOP = BOTTOM + HEIGHT
POWERLINE = set(range(0xE0B0, 0xE0CF)) | {0xE0D2, 0xE0D4}
NERD_CENTER = 614


def nerd_icon_transform(source, cp, name, cell):
    if cp in POWERLINE:
        return separator_transform(source, name, cell)

    # Scale around the cell center. Keep the other Powerline Extras graphics
    # in their original positions so they still align with their neighbors.
    growth = 1 if 0xE0B0 <= cp <= 0xE0D7 else NERD_ICON_SCALE
    scale = cell / source["hmtx"][name][0] * growth
    dx = cell / 2 * (1 - growth)
    return scale, 0, 0, scale, dx, CENTER - scale * NERD_CENTER


def separator_transform(source, name, cell):
    # Symbols Nerd Font Mono has square cells. Fill the terminal row, retaining
    # the bleed on the solid edges of Powerline separators.
    glyph = source["glyf"][name]
    left = max(0, glyph.xMin)
    right = min(source["hmtx"][name][0], glyph.xMax)
    sx = cell / (right - left)
    sy = HEIGHT / (glyph.yMax - glyph.yMin)
    return sx, 0, 0, sy, -left * sx, BOTTOM - glyph.yMin * sy


def align_monaspace(font, upright, cell):
    # Work from decomposed copies, as some input glyphs reference each other.
    cmap = font.getBestCmap()
    upright_cmap = upright.getBestCmap()
    base = font.getGlyphSet()
    straight = upright.getGlyphSet()
    glyf = font["glyf"]
    block = upright_cmap[0x2588]
    bounds = upright["glyf"][block]
    sy = HEIGHT / (bounds.yMax - bounds.yMin)
    result = {}
    graphics = {cmap[cp]: upright_cmap[cp] for cp in range(0x2500, 0x25A0)}
    fixed = {name for cp, name in cmap.items() if width(cp) == 2 * cell or category(chr(cp)) == "Co"}
    # Include Monaspace's unencoded .case, .italic and stacked mark forms.
    for name, (advance, _) in font["hmtx"].metrics.items():
        if name in graphics:
            glyphs, src = straight, graphics[name]
            transform = (1, 0, 0, sy, 0, BOTTOM - bounds.yMin * sy)
        elif name in fixed:
            continue
        else:
            glyph = glyf[name]
            if advance and not glyph.isComposite():
                if glyph.numberOfContours:
                    # Keep the original contour flags and starting points.
                    glyph = deepcopy(glyph)
                    glyph.coordinates.translate((0, TEXT_RISE))
                    glyph.recalcBounds(glyf)
                    result[name] = glyph
                continue
            glyphs, src = base, name
            # Monaspace draws above the following cell despite zero advance.
            transform = (1, 0, 0, 1, -cell if advance == 0 else 0, TEXT_RISE)
        outline = DecomposingRecordingPen(glyphs)
        glyphs[src].draw(outline)
        pen = TTGlyphPen(None)
        outline.replay(TransformPen(pen, transform))
        glyph = pen.glyph()
        glyph.recalcBounds(None)
        result[name] = glyph
    for name, glyph in result.items():
        glyf[name] = glyph
        font["hmtx"][name] = font["hmtx"][name][0], glyph.xMin


def position_above_marks(font, cell, skew):
    # The fallback outlines already sit over a lowercase letter. Use mark-to-base
    # positioning to clear ascenders, capitals and tall mathematical symbols.
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    marks, bases = {}, {}
    for cp, name in cmap.items():
        if combining(chr(cp)) == 230 and (0x0300 <= cp <= 0x036F or 0x20D0 <= cp <= 0x20FF):
            if glyf[name].yMin >= 1000 + TEXT_RISE:
                marks[name] = (0, buildAnchor(-cell // 2, 0))
        elif cp < 0x530 or 0x2100 <= cp <= 0x22FF or 0x1D400 <= cp <= 0x1D7FF:
            if font["hmtx"][name][0] == cell:
                dy = max(0, getattr(glyf[name], "yMax", 0) + 120 - (1250 + TEXT_RISE))
                bases[name] = {0: buildAnchor(cell // 2 + round(skew * dy), dy)}

    table = font["GPOS"].table
    sub = buildMarkBasePosSubtable(marks, bases, font.getReverseGlyphMap())
    record = ot.FeatureRecord()
    record.FeatureTag = "mark"
    record.Feature = ot.Feature()
    record.Feature.FeatureParams = None
    record.Feature.LookupCount = 1
    record.Feature.LookupListIndex = [len(table.LookupList.Lookup)]
    table.LookupList.Lookup.append(buildLookup([sub]))
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    # The only imported positioning feature is JSSS, which sorts before mark.
    table.FeatureList.FeatureRecord.append(record)
    table.FeatureList.FeatureCount = len(table.FeatureList.FeatureRecord)
    for entry in table.ScriptList.ScriptRecord:
        script = entry.Script
        for lang in [script.DefaultLangSys] + [r.LangSys for r in script.LangSysRecord]:
            if lang is not None:
                lang.FeatureIndex.append(table.FeatureList.FeatureCount - 1)
                lang.FeatureCount = len(lang.FeatureIndex)
