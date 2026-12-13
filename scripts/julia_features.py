"""Import the lookup formats used by JuliaMono 0.63.2 into Long Momiage Mono."""
from fontTools import subset  # Registers the layout subsetting methods.
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from config import TEXT_RISE

TAGS = {
    f"{prefix}{i + 1:02}": private + chr(65 + i)
    for prefix, private, count in (("ss", "JSS", 20), ("cv", "JCV", 7))
    for i in range(count)
}


def remap_subtable(s, rename, gid, scale):
    if hasattr(s, "mapping"):
        s.mapping = {rename(k): rename(v) for k, v in s.mapping.items()}
    elif s.Format == 3:
        for coverage in s.BacktrackCoverage + s.InputCoverage + s.LookAheadCoverage:
            coverage.glyphs = sorted(map(rename, coverage.glyphs), key=gid)
    elif hasattr(s, "Value"):
        assert s.Format == 1 and s.ValueFormat == 1
        s.Value.XPlacement = round(s.Value.XPlacement * scale)
        s.Coverage.glyphs = sorted(map(rename, s.Coverage.glyphs), key=gid)
    else:
        # Format 1 rules are indexed by the position in sorted Coverage.
        assert s.Format == 1
        sets = s.ChainSubRuleSet if hasattr(s, "ChainSubRuleSet") else s.SubRuleSet
        pairs = list(zip(map(rename, s.Coverage.glyphs), sets, strict=True))
        pairs.sort(key=lambda pair: gid(pair[0]))
        s.Coverage.glyphs = [g for g, _ in pairs]
        sets[:] = [rules for _, rules in pairs]
        for rules in sets:
            for rule in getattr(rules, "ChainSubRule", None) or rules.SubRule:
                for field in ("Backtrack", "Input", "LookAhead"):
                    if hasattr(rule, field):
                        setattr(rule, field, list(map(rename, getattr(rule, field))))


def prepend_substitutions(base, private):
    # Explicit JuliaMono substitutions must run before Monaspace liga/calt.
    n = len(private.LookupList.Lookup)
    lookups = base.LookupList
    shifted = [None] * n + list(range(len(lookups.Lookup)))
    for lookup in lookups.Lookup:
        lookup.subset_lookups(shifted)
    lookups.Lookup[:0] = private.LookupList.Lookup
    lookups.LookupCount = len(lookups.Lookup)
    features = base.FeatureList
    for record in features.FeatureRecord:
        feature = record.Feature
        feature.LookupListIndex = [i + n for i in feature.LookupListIndex]
    # Uppercase tags precede the existing lowercase features in ASCII order.
    new = sorted(private.FeatureList.FeatureRecord, key=lambda r: r.FeatureTag)
    features.FeatureRecord[:0] = new
    features.FeatureCount = len(features.FeatureRecord)
    for record in base.ScriptList.ScriptRecord:
        script = record.Script
        for lang in [script.DefaultLangSys] + [r.LangSys for r in script.LangSysRecord]:
            if lang is None:
                continue
            if lang.ReqFeatureIndex != 0xFFFF:
                lang.ReqFeatureIndex += len(new)
            lang.FeatureIndex = list(range(len(new))) + [i + len(new) for i in lang.FeatureIndex]
            lang.FeatureCount = len(lang.FeatureIndex)


def import_julia_features(font, path, cell, skew=0):
    source = TTFont(path)
    outlines = source.getGlyphSet()
    glyf = font["glyf"]
    ids = {g: i for i, g in enumerate(glyf.glyphOrder)}
    cmap = font.getBestCmap()
    names = {g: cmap[cp] for cp, g in source.getBestCmap().items()}
    scale = cell / source["hmtx"][source.getBestCmap()[32]][0]

    def rename(name):
        if name not in names:
            # Unencoded alternates and intermediate glyphs need their own IDs.
            dest = f"jm{source.getGlyphID(name)}"
            outline = DecomposingRecordingPen(outlines)
            outlines[name].draw(outline)
            pen = TTGlyphPen(None)
            outline.replay(TransformPen(pen, (scale, 0, scale * skew, scale, -700 * skew, TEXT_RISE)))
            glyph = pen.glyph()
            glyph.recalcBounds(None)
            ids[dest] = len(glyf.glyphOrder)
            glyf[dest] = glyph
            font["hmtx"][dest] = cell, getattr(glyph, "xMin", 0)
            names[name] = dest
        return names[name]

    for tag in ("GSUB", "GPOS"):
        layout = source[tag]
        layout.subset_feature_tags(TAGS)
        layout.prune_lookups()
        for record in layout.table.FeatureList.FeatureRecord:
            record.FeatureTag = TAGS[record.FeatureTag]
            record.Feature.FeatureParams = None  # ssNN labels use source-local name IDs.
        for lookup in layout.table.LookupList.Lookup:
            assert lookup.LookupFlag == 0
            for subtable in lookup.SubTable:
                remap_subtable(subtable, rename, ids.__getitem__, scale)
        if tag == "GSUB":
            prepend_substitutions(font[tag].table, layout.table)
        else:
            assert tag not in font
            font[tag] = layout
    font.setGlyphOrder(glyf.glyphOrder)
