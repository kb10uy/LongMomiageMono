"""Derived source fonts that are generated from the downloaded ones."""
from array import array
from ctypes import byref

import freetype
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

from config import SRC, STROKE_ADJUST

LOAD_FLAGS = freetype.FT_LOAD_NO_SCALE | freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP


def adjust_strokes(source, target, strength):
    # FreeType's synthetic emboldening, applied in font units to every glyph.
    # Composite glyphs are flattened, and the hinting is dropped.
    font = TTFont(source)
    face = freetype.Face(str(source))
    glyf = font["glyf"]
    metrics = font["hmtx"].metrics
    for gid, name in enumerate(font.getGlyphOrder()):
        face.load_glyph(gid, LOAD_FLAGS)
        slot = face.glyph
        glyph = Glyph()
        if slot.outline.n_points:
            error = freetype.FT_Outline_Embolden(byref(slot._FT_GlyphSlot.contents.outline), strength)
            if error:
                raise freetype.FT_Exception(error)
            outline = slot.outline
            glyph.numberOfContours = len(outline.contours)
            glyph.endPtsOfContours = list(outline.contours)
            # FreeType grows the outline towards the top right. Shift it back by
            # half the strength so that the glyph keeps its centre.
            glyph.coordinates = GlyphCoordinates(outline.points)
            glyph.coordinates.translate((-strength / 2, -strength / 2))
            glyph.coordinates.toInt()
            glyph.flags = array("B", [tag & 1 for tag in outline.tags])
            glyph.program = Program()
            glyph.program.fromBytecode(b"")
            glyph.recalcBounds(glyf)
        glyf[name] = glyph
        metrics[name] = metrics[name][0], getattr(glyph, "xMin", 0)
    for tag in ("fpgm", "prep", "cvt ", "hdmx", "LTSH", "VDMX", "DSIG"):
        if tag in font:
            del font[tag]
    font.save(target)


def prepare_sources():
    for target, (source, strength) in STROKE_ADJUST.items():
        path = SRC / target
        if not path.is_file() or path.stat().st_mtime < (SRC / source).stat().st_mtime:
            adjust_strokes(SRC / source, path, strength)
            print(f"{target}: {source} with strokes adjusted by {strength}", flush=True)


if __name__ == "__main__":
    prepare_sources()
