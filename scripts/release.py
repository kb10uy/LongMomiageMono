"""Validate the current TTF build and prepare local distribution archives."""
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import ots
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from accessibility import FEATURES, SERIF_UNCHANGED
from config import FAMILIES, HAN, HAN_NAMES, NERD, OUT, REVISION, ROOT, SRC, STYLES, VERSION, width
from julia_features import TAGS
from terminal import BOTTOM, POWERLINE, TOP

DEST = OUT / "release" / VERSION
JULIA_SAMPLES = "g @ Jj 0 * a ` -> f r ` ==== <!-- == 𝒜 () ⠁ 𝒜 EME (_) 3 7 ~ l <= i ,".split()


def validate(path, family, style, icons):
    def require(condition, reason):
        if not condition:
            raise ValueError(f"{path.name}: {reason}")

    result = ots.sanitize(str(path), capture_output=True)
    require(result.returncode == 0, result.stderr.decode(errors="replace"))
    f = TTFont(path)
    require("fvar" not in f and "glyf" in f, "static TrueType outlines")
    feature_tags = {r.FeatureTag for r in f["GSUB"].table.FeatureList.FeatureRecord}
    serif = HAN[family][0] == "SourceHanSerif"
    # Mincho ideographs need no LHAN alternates, so serif families omit the feature.
    tags = {tag for tag, chars in FEATURES.items() if not (serif and chars == SERIF_UNCHANGED)}
    require(set(TAGS.values()) | tags <= feature_tags, "GSUB features")
    require("JSSS" in {r.FeatureTag for r in f["GPOS"].table.FeatureList.FeatureRecord}, "GPOS features")
    cmap = f.getBestCmap()
    metrics = f["hmtx"].metrics
    names = f["name"]
    require(names.getDebugName(1) == "Long Momiage Mono " + family, "family")
    require(names.getDebugName(2) == style.replace("BoldItalic", "Bold Italic"), "style")
    require(names.getDebugName(6) == path.stem, "PostScript name")
    require(names.getDebugName(5) == f"Version {REVISION}; {VERSION}", "version")
    require(names.getDebugName(0) == (ROOT / "OFL.txt").read_text().split("\n\n", 1)[0], "copyright")
    require(names.getDebugName(8) == "kb10uy", "manufacturer")
    designers = names.getDebugName(9) or ""
    for designer in ("kb10uy", "Lettermatic", "cormullion", "西塚涼子"):
        require(designer in designers, f"designer {designer}")
    for lang, keyword in zip((0x409, 0x411), HAN_NAMES[HAN[family][0]]):
        description = names.getName(10, 3, 1, lang)
        require(description and keyword in description.toUnicode(), f"description {lang:#x}")
    require(names.getDebugName(11) == "https://github.com/kb10uy/LongMomiageMono", "project URL")
    require(names.getDebugName(12) == "https://github.com/kb10uy", "designer URL")
    for key in (1, 2):
        require(names.getDebugName(key + 15) == names.getDebugName(key), f"typographic name {key + 15}")
    require(f["OS/2"].achVendID == "NONE" and f["OS/2"].fsType == 0, "vendor or embedding flags")
    require(f["post"].isFixedPitch == 0, "dual-width pitch")
    require(abs(f["head"].fontRevision - float(REVISION)) < 0.00002, "revision")
    bold, italic = "Bold" in style, "Italic" in style
    require(f["head"].macStyle == (2 * italic + bold), "macStyle")
    require(f["OS/2"].usWeightClass == (700 if bold else 400), "weight")
    require(f["OS/2"].fsSelection == (128 | (32 if bold else 0) | italic |
                                       (64 if style == "Regular" else 0)), "style linking")
    require(len(cmap) == 64791 and icons <= cmap.keys(), "character coverage")
    require(all(metrics[n][0] == width(cp) for cp, n in cmap.items()), "advance widths")
    require(f["maxp"].numGlyphs <= 65535, "glyph count")
    os2, hhea = f["OS/2"], f["hhea"]
    require((os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap) == (TOP, BOTTOM, 0),
            "OS/2 terminal line metrics")
    require((hhea.ascent, hhea.descent, hhea.lineGap) == (TOP, BOTTOM, 0),
            "hhea terminal line metrics")
    require((os2.usWinAscent, os2.usWinDescent) == (TOP, -BOTTOM), "OS/2 Windows line metrics")
    for cp in ({0x2502, 0x2588} | POWERLINE) & cmap.keys():
        g = f["glyf"][cmap[cp]]
        require(abs(g.yMin - BOTTOM) <= 1 and abs(g.yMax - TOP) <= 1,
                f"terminal height U+{cp:04X}")

    font = hb.Font(hb.Face(path.read_bytes()))

    def shape(text, **features):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, features)
        return [g.codepoint for g in buf.glyph_infos], buf.glyph_positions

    def ids(text, **features):
        glyphs, positions = shape(text, **features)
        require(sum(pos.x_advance for pos in positions) ==
                sum(width(ord(c)) for c in text), f"shaped width {text!r}")
        return glyphs

    for text in ("==", "->", "!=", "=>"):
        require(ids(text) != ids(text, liga=False, calt=False), text)
    for tag, text in zip(TAGS.values(), JULIA_SAMPLES, strict=True):
        require(ids(text) != ids(text, **{tag: True}), tag)
    sample = "A　Bへヘべベぺペ一ー二ニ工エ〜～~"
    base = ids(sample)
    for tag, chars in FEATURES.items():
        alt = ids(sample, **{tag: True})
        expected = set(chars) - set(SERIF_UNCHANGED if serif else "")
        require(len(alt) == len(base) == len(sample), tag)
        require({c for c, a, b in zip(sample, base, alt) if a != b} == expected, tag)
    for text in ("x̂y", "x̄y", "x⃗y", "a̲b", "X̂Y", "A⃗B", "α⃗β"):
        gids, pos = shape(text)
        require(len(gids) == 3 and pos[1].x_advance == 0, text)
        mark = f["glyf"][f.getGlyphName(gids[1])]
        x = (mark.xMin + mark.xMax) / 2 + pos[0].x_advance + pos[1].x_offset
        require(250 < x < 990, f"mark placement {text}")
    print(f"OK {path.name} ({f['maxp'].numGlyphs} glyphs)", flush=True)


def write_zip(path, files):
    with ZipFile(path, "w") as archive:
        for member, source in files.items():
            info = ZipInfo(member)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(path) as archive:
        if set(archive.namelist()) != set(files) or archive.testzip() is not None:
            raise ValueError(f"Invalid archive: {path}")


def package_release():
    icons = TTFont(SRC / NERD).getBestCmap().keys()
    families = {}
    for family in FAMILIES.values():
        families[family] = {}
        for style in STYLES:
            name = f"LongMomiageMono{family}-{style}.ttf"
            validate(OUT / name, family, style, icons)
            families[family][name] = OUT / name
    files = {name: ROOT / name for name in ("README.md", "OFL.txt", "LICENSE")}
    if (ROOT / "CREDITS.md").is_file():
        files["CREDITS.md"] = ROOT / "CREDITS.md"
    files["docs/BUILD.md"] = ROOT / "docs/BUILD.md"
    for source in sorted((ROOT / "docs/images").glob("*.png")):
        files[source.relative_to(ROOT).as_posix()] = source
    for source in sorted((ROOT / "licenses").rglob("*")):
        if source.is_file() and source.suffix in (".txt", ".md"):
            files[source.relative_to(ROOT).as_posix()] = source
    for name in ("Monaspace", "JuliaMono", "SourceHanSans", "SourceHanSerif", "Stick",
                 "ZenMaruGothic", "SymbolsNerdFontMono", "NerdFonts"):
        if f"licenses/{name}.txt" not in files:
            raise FileNotFoundError(name)
    if "licenses/icons/SOURCES.md" not in files:
        raise FileNotFoundError("Missing icon credits")
    families["All"] = {k: v for group in families.values() for k, v in group.items()}
    DEST.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DEST) as tmp:
        lines = []
        for family, fonts in families.items():
            path = Path(tmp) / f"LongMomiageMono-{VERSION}-{family}.zip"
            write_zip(path, files | fonts)
            with path.open("rb") as stream:
                lines.append(f"{file_digest(stream, 'sha256').hexdigest()}  {path.name}\n")
        checksum = Path(tmp) / "SHA256SUMS"
        checksum.write_text("".join(sorted(lines)), encoding="utf-8", newline="\n")
        for item in Path(tmp).glob("*.zip"):
            item.replace(DEST / item.name)
        checksum.replace(DEST / checksum.name)
    print(DEST)


if __name__ == "__main__":
    package_release()
