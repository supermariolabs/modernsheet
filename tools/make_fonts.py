#!/usr/bin/env python3
"""The fonts of the sheet, from the original font files (SPEC §7): OpenType CFF → TrueType, under our own names.

    python tools/make_fonts.py ORIGINALS_DIR        # writes src/assets/fonts/MS*.ttf

ORIGINALS_DIR holds the files as their authors publish them (all SIL Open Font License 1.1); in the MuseScore repository
(https://github.com/musescore/MuseScore, branch deprecated_master, folder fonts/) they are:

    petaluma/Petaluma.otf  petaluma/PetalumaScript.otf     Steinberg
    musejazz/MuseJazz.otf  musejazz/MuseJazzText.otf       Abraham Lee, Torsten Hämmerle
    leland/Leland.otf                                      MuseScore Limited
    edwin/Edwin-Roman.otf  edwin/Edwin-Bold.otf  edwin/Edwin-Italic.otf    MuseScore Limited

(the file name alone is enough: they are looked for anywhere under ORIGINALS_DIR). A .ttf already converted can stand in
for an .otf (Petaluma.ttf: the files the app had before 0.67, renamed only, so the sheets keep their exact measures).

Why: reportlab embeds only TrueType outlines in the PDF, so the CFF fonts are converted (cubic → quadratic curves). For
the OFL a change of format makes a Modified Version, and a Modified Version may not use the Reserved Font Names
(Petaluma, MuseJazz, Leland, Edwin; OFL-FAQ 2.2, 5.3): each font gets a name of ours inside (family, full and PostScript
names) and on disk. The copyright notice stays, with a line about the change; licence texts and acknowledgements are in
src/assets/fonts/FONTLOG.txt and LICENSE-*.txt.
"""
from __future__ import annotations

import sys
from pathlib import Path

from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "assets" / "fonts"

# our file → (original file(s), family, subfamily, PostScript name, reserved name to take out)
FONTS = {
    "MSHand.ttf": (("Petaluma.ttf", "Petaluma.otf"), "MS Hand", "Regular", "MSHand", "Petaluma"),
    "MSHandScript.ttf": (("PetalumaScript.ttf", "PetalumaScript.otf"), "MS Hand Script", "Regular", "MSHandScript",
                         "Petaluma"),
    "MSBrush.ttf": (("MuseJazz.otf",), "MS Brush", "Regular", "MSBrush", "MuseJazz"),
    "MSBrushText.ttf": (("MuseJazzText.otf",), "MS Brush Text", "Regular", "MSBrushText", "MuseJazz"),
    "MSEngraved.ttf": (("Leland.otf",), "MS Engraved", "Regular", "MSEngraved", "Leland"),
    "MSSerif.ttf": (("Edwin-Roman.otf",), "MS Serif", "Regular", "MSSerif-Regular", "Edwin"),
    "MSSerif-Bold.ttf": (("Edwin-Bold.otf",), "MS Serif", "Bold", "MSSerif-Bold", "Edwin"),
    "MSSerif-Italic.ttf": (("Edwin-Italic.otf",), "MS Serif", "Italic", "MSSerif-Italic", "Edwin"),
}
NOTE = " Modified by Modern Sheet (converted to TrueType and renamed, 2026)."
KEEP = {0, 7, 13, 14}           # copyright, trademark, licence and its URL stay as they are (OFL-FAQ 3.1, 3.7)


def to_truetype(font: TTFont) -> None:
    """CFF outlines → TrueType ones, as fontTools' otf2ttf snippet does (max error 1 unit)."""
    order = font.getGlyphOrder()
    glyph_set = font.getGlyphSet()
    glyphs = {}
    for name in order:
        pen = TTGlyphPen(glyph_set)
        glyph_set[name].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyphs[name] = pen.glyph()
    font["loca"] = newTable("loca")
    font["glyf"] = glyf = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = glyphs
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    glyf.compile(font)
    hmtx = font["hmtx"]
    for name, g in glyf.glyphs.items():
        if hasattr(g, "xMin"):
            hmtx[name] = (hmtx[name][0], g.xMin)
    font["maxp"] = maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    for attr in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs",
                 "maxStackElements", "maxSizeOfInstructions", "maxComponentElements"):
        setattr(maxp, attr, 1 if attr == "maxZones" else 0)
    maxp.compile(font)
    post = font["post"]
    post.formatType, post.extraNames, post.mapping, post.glyphOrder = 2.0, [], {}, order
    font.sfntVersion = "\x00\x01\x00\x00"


def rename(font: TTFont, family: str, style: str, ps: str, reserved: str) -> None:
    names = font["name"]
    full = family if style == "Regular" else f"{family} {style}"
    values = {1: family, 2: style, 3: f"ModernSheet: {ps}", 4: full, 6: ps, 16: family, 17: style}
    for rec in list(names.names):
        if rec.nameID in values:
            names.setName(values[rec.nameID], rec.nameID, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID == 0:
            text = rec.toUnicode()
            if NOTE.strip() not in text:
                names.setName(text + NOTE, 0, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID not in KEEP and reserved.lower() in rec.toUnicode().lower():
            names.removeNames(nameID=rec.nameID, platformID=rec.platformID, platEncID=rec.platEncID, langID=rec.langID)
    font["OS/2"].achVendID = "MSHT"
    left = [r.nameID for r in names.names if r.nameID not in KEEP and reserved.lower() in r.toUnicode().lower()]
    assert not left, f"{ps}: {reserved} still in name records {left}"


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    src = Path(argv[0]).expanduser()
    OUT.mkdir(parents=True, exist_ok=True)
    for target, (originals, family, style, ps, reserved) in FONTS.items():
        found = next((p for name in originals for p in sorted(src.rglob(name))), None)
        if found is None:
            print(f"skip {target}: none of {', '.join(originals)} under {src}")
            continue
        font = TTFont(str(found))
        if "CFF " in font:
            to_truetype(font)
        rename(font, family, style, ps, reserved)
        font.save(str(OUT / target))
        print(f"{found.name} → {OUT / target}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
