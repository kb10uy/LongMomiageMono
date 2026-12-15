"""Optional Japanese glyph distinctions, in the 2000 UPM output coordinates."""
from copy import deepcopy

from fontTools.otlLib.builder import buildLookup, buildSingleSubstSubtable
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables import otTables as ot

FEATURES = {"LSPC": "　", "LKAN": "ヘベペー", "LHAN": "一二工", "LWAV": "～"}
# Mincho ideographs already end their horizontal strokes with triangular terminals.
SERIF_UNCHANGED = "一二工"


def polygon(pen, points):
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()


def unslant(original, skew):
    return [(x - skew * (y - 700), y) for x, y in original.coordinates]


def left_accent(original, skew, stem):
    # Keep the source stroke and add a short vertical accent at its left end.
    pen = TTGlyphPen(None)
    original.draw(pen, None)
    upright = unslant(original, skew)
    left = min(x for x, _ in upright)
    top = max(y for x, y in upright if x < left + stem)
    draw = TransformPen(pen, (1, 0, skew, 1, -700 * skew, 0))
    polygon(draw, [(left, top - 60), (left, top + 255), (left + stem, top + 255),
                   (left + stem, top - 60)])
    return pen.glyph()


def terminals(original, bold, skew):
    # Add a Mincho-style triangle above the right end of each horizontal bar.
    # Straight on-curve top edges run rightward in clockwise TrueType contours.
    pen = TTGlyphPen(None)
    original.draw(pen, None)
    draw = TransformPen(pen, (1, 0, skew, 1, -700 * skew, 0))
    upright = unslant(original, skew)
    start = 0
    for end in original.endPtsOfContours:
        indices = [i for i in range(start, end + 1) if original.flags[i] & 1]
        start = end + 1
        for i, j in zip(indices, indices[1:] + indices[:1]):
            (x0, y0), (x, y) = upright[i], upright[j]
            # Some sources draw horizontal bars rising slightly to the right.
            if x - x0 < 500 or x < 1700 or abs(y - y0) > (x - x0) / 10:
                continue
            # Match the proportions of the Source Han Sans alternates.
            rise, span = (165, 380) if y > 1000 else (250 if bold else 225, 480)
            slope = (y - y0) / (x - x0)
            apex = x - round(span * 0.58)
            polygon(draw, [(x - span, y - span * slope - 30),
                           (apex, y - (x - apex) * slope + rise), (x, y - 30)])
    return pen.glyph()


def alternate(char, original, bold, skew, kind, stroke):
    pen = TTGlyphPen(None)
    draw = TransformPen(pen, (1, 0, skew, 1, -700 * skew, 0))
    if kind != "sans" and char in "ヘベペー":
        return left_accent(original, skew, (200 if bold else 130) if kind == "serif" else stroke)
    if kind == "other" and char in "一二工":
        return terminals(original, bold, skew)
    if char == "　":
        # Four inward-facing corners. Leave the center empty.
        w = 120 if bold else 90
        for sx in (-1, 1):
            for sy in (-1, 1):
                corner = [(0, 0), (0, 430), (w, 430), (w, w), (430, w), (430, 0)]
                if sx * sy < 0:
                    corner.reverse()
                polygon(pen, [(1240 + sx * (860 - x), 997 + sy * (740 - y)) for x, y in corner])
    elif char == "一":
        # A Mincho-style triangular terminal above the right end.
        h = 157 if bold else 98
        top = 993 + h
        polygon(draw, [(145, top), (1855, top), (2060, top + (250 if bold else 225)),
                       (2335, top), (2335, 993 - h), (145, 993 - h)])
    elif char in "二工":
        # Insert a smaller terminal on the upper stroke to keep the cap height.
        start = 0
        for end in original.endPtsOfContours:
            points = list(original.coordinates[start:end+1])
            start = end + 1
            contour = []
            for (x0, y0), (x, y) in zip(points[-1:] + points[:-1], points):
                # Only the rightward edges ending at the outside of a bar.
                if y0 == y and x - x0 > 700 and x > 1800:
                    upper = y > 1000
                    rise = 165 if upper else (250 if bold else 225)
                    span = 380 if upper else 480
                    contour.extend([(x - span, y), (x - round(span * 0.58) + skew * rise, y + rise)])
                contour.append((x, y))
            polygon(pen, contour)
    elif char == "ー":
        # Short vertical accent at the left edge of the prolonged sound mark.
        h = 175 if bold else 105
        left, right = (260, 2220) if bold else (285, 2195)
        stem = left + (260 if bold else 180)
        polygon(draw, [(left, 980+h+255), (stem, 980+h+255), (stem, 980+h),
                       (right, 980+h), (right, 980-h), (left, 980-h)])
    elif char == "～":
        # Keep the original wave direction and side bearings.
        glyph = deepcopy(original)
        glyph.coordinates.translate((0, 640))
        return glyph
    else:
        # The main stroke is the largest contour. Keep voiced marks unchanged.
        glyph = original
        ends = glyph.endPtsOfContours
        spans = list(zip([0] + [i+1 for i in ends], [i+1 for i in ends]))
        start, _ = max(spans, key=lambda pair: pair[1] - pair[0])
        # Match the left accent on ー, joining it to the rising diagonal.
        h = 224 if bold else 148
        if char != "ヘ":
            draw = TransformPen(draw, (1, 0, 0, 1, -20, -45))
        left = 120 if bold else 160
        stem = left + (260 if bold else 180)
        join = 1460 + h - (1030 - stem)
        polygon(draw, [(left, join + 255), (stem, join + 255), (stem, join),
                       (1030, 1460+h),
                       (2325+h*0.55, 120+h*0.55), (2325-h*0.55, 120-h*0.55),
                       (1030, 1460-h), (stem, join - 2*h), (left, join - 2*h)])
        if len(spans) > 1:
            # Copy the original accent contours in final (already slanted) coordinates.
            recorded = RecordingPen()
            glyph.draw(recorded, None)
            current = 0
            for op, args in recorded.value:
                if spans[current][0] != start:
                    getattr(pen, op)(*args)
                if op == "closePath":
                    current += 1
    return pen.glyph()


def add_accessibility(font, bold, skew, source="SourceHanSans"):
    # The original alternates are drawn for Source Han Sans. Other sources keep
    # their own strokes and only receive the distinguishing accents.
    kind = {"SourceHanSans": "sans", "SourceHanSerif": "serif"}.get(source, "other")
    serif = kind == "serif"
    glyf = font["glyf"]
    metrics = font["hmtx"].metrics
    cmap = font.getBestCmap().copy()
    bar = glyf[cmap[0x4E00]]
    stroke = bar.yMax - bar.yMin
    table = font["GSUB"].table
    records = table.FeatureList.FeatureRecord
    previous = records.copy()
    for tag, chars in FEATURES.items():
        mapping = {}
        for char in chars:
            if serif and char in SERIF_UNCHANGED:
                continue
            cp = ord(char)
            name = cmap[cp]
            if char in "　～一二工" or sum(n == name for n in cmap.values()) > 1:
                # Separate these inputs from Hangul fillers, U+301C, Kangxi radicals
                # and hiragana that some sources draw with the same glyph.
                alias = f"jp{cp:X}"
                glyf[alias] = deepcopy(glyf[name])
                metrics[alias] = metrics[name]
                name = cmap[cp] = alias
                for subtable in font["cmap"].tables:
                    if subtable.isUnicode() and cp in subtable.cmap:
                        subtable.cmap[cp] = alias
            dest = f"jp{cp:X}.alt"
            glyph = alternate(char, glyf[name], bold, skew, kind, stroke)
            glyph.recalcBounds(None)
            glyf[dest] = glyph
            metrics[dest] = metrics[name][0], glyph.xMin
            mapping[name] = dest
        if not mapping:
            continue
        record = ot.FeatureRecord()
        record.FeatureTag = tag
        record.Feature = ot.Feature()
        record.Feature.FeatureParams = None
        record.Feature.LookupListIndex = [len(table.LookupList.Lookup)]
        record.Feature.LookupCount = 1
        table.LookupList.Lookup.append(buildLookup([buildSingleSubstSubtable(mapping)]))
        records.append(record)
    font.setGlyphOrder(glyf.glyphOrder)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    records.sort(key=lambda record: record.FeatureTag)
    table.FeatureList.FeatureCount = len(records)
    index = {id(record): i for i, record in enumerate(records)}
    old = [index[id(record)] for record in previous]
    kept = {id(record) for record in previous}
    added = [i for i, record in enumerate(records) if id(record) not in kept]
    for entry in table.ScriptList.ScriptRecord:
        script = entry.Script
        for lang in [script.DefaultLangSys] + [r.LangSys for r in script.LangSysRecord]:
            if lang is None:
                continue
            if lang.ReqFeatureIndex != 0xFFFF:
                lang.ReqFeatureIndex = old[lang.ReqFeatureIndex]
            lang.FeatureIndex = sorted([old[i] for i in lang.FeatureIndex] + added)
            lang.FeatureCount = len(lang.FeatureIndex)
