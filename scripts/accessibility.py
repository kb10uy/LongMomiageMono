"""Optional Japanese glyph distinctions, in the 2000 UPM output coordinates."""
from copy import deepcopy
from math import hypot

from fontTools.otlLib.builder import buildLookup, buildSingleSubstSubtable
from fontTools.pens.basePen import BasePen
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


class SamplePen(BasePen):
    """Flatten each contour into points about every few font units."""

    def __init__(self):
        super().__init__(None)
        self.contours = []

    def _moveTo(self, pt):
        self.contours.append([pt])

    def _lineTo(self, pt):
        (x0, y0), (x1, y1) = self.contours[-1][-1], pt
        steps = max(1, round(hypot(x1 - x0, y1 - y0) / 10))
        self.contours[-1].extend((x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps)
                                 for i in range(1, steps + 1))

    def _qCurveToOne(self, pt1, pt2):
        (x0, y0), (x1, y1), (x2, y2) = self.contours[-1][-1], pt1, pt2
        for i in range(1, 17):
            t = i / 16
            u = 1 - t
            self.contours[-1].append((u * u * x0 + 2 * u * t * x1 + t * t * x2,
                                      u * u * y0 + 2 * u * t * y1 + t * t * y2))

    def _curveToOne(self, pt1, pt2, pt3):
        raise NotImplementedError("TrueType outlines have no cubic curves")


def outline_samples(original, skew):
    sampler = SamplePen()
    original.draw(TransformPen(sampler, (1, 0, -skew, 1, 700 * skew, 0)), None)
    return sampler.contours


def crossings(points, x):
    # Heights where a closed polyline crosses a vertical line.
    return [y0 + (y1 - y0) * (x - x0) / (x1 - x0)
            for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1])
            if (x0 - x) * (x1 - x) < 0]


def bar_thickness(original, skew):
    # Vertical thickness of a horizontal bar such as ー, measured at its middle.
    points = max(outline_samples(original, skew), key=len)
    middle = sum(x for x, _ in points) / len(points)
    heights = crossings(points, middle)
    return max(heights) - min(heights)


def stroke_accent(original, skew, thickness):
    # Keep the source strokes and add the vertical accent of the Source Han Sans
    # alternates at the start of the stroke that reaches furthest left: from the
    # bottom of the stroke end to a little above its top edge.
    pen = TTGlyphPen(None)
    original.draw(pen, None)
    points = min(outline_samples(original, skew), key=lambda c: min(x for x, _ in c))
    left = min(x for x, _ in points)
    stem = round(thickness * 0.85)
    bottom = min(y for x, y in points if x <= left + stem)
    top = max(crossings(points, left + stem)) + round(thickness * 1.2)
    draw = TransformPen(pen, (1, 0, skew, 1, -700 * skew, 0))
    polygon(draw, [(left, bottom), (left, top), (left + stem, top), (left + stem, bottom)])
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


def alternate(char, original, bold, skew, kind, thickness):
    pen = TTGlyphPen(None)
    draw = TransformPen(pen, (1, 0, skew, 1, -700 * skew, 0))
    if kind == "serif" and char in "ヘベペー":
        return left_accent(original, skew, 200 if bold else 130)
    if kind == "other" and char in "ヘベペー":
        return stroke_accent(original, skew, thickness)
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
    thickness = bar_thickness(glyf[cmap[0x30FC]], skew) if kind == "other" else None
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
            glyph = alternate(char, glyf[name], bold, skew, kind, thickness)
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
