"""Font registry and text metrics (pure Python, via fontTools).

The layout layer measures text here, so it does not depend on reportlab: the same
metrics drive the PDF backend and the on-screen (Flet) backend.
"""
from __future__ import annotations

import sys
from pathlib import Path

FONT_FILES = {
    # clean theme
    "Sym": "FreeSerif.ttf",
    "Sans": "DejaVuSans.ttf",
    "SansB": "DejaVuSans-Bold.ttf",
    "SansI": "DejaVuSans-Oblique.ttf",
    "Mono": "DejaVuSansMono.ttf",         # the text of a draft (SPEC §2.2c): columns as typed
    # our names for the OFL fonts converted to TrueType (tools/make_fonts.py, FONTLOG.txt): the realbook theme's
    "Hand": "MSHand.ttf",                # SMuFL music glyphs, handwritten (from Petaluma, Steinberg)
    "HandScript": "MSHandScript.ttf",    # handwritten text and chord symbols (from Petaluma Script)
    "Brush": "MSBrush.ttf",              # SMuFL, jazz brush (from MuseJazz, Abraham Lee)
    "BrushText": "MSBrushText.ttf",      # jazz brush text (from MuseJazz Text)
    # and the clean theme's classic engraving
    "Engraved": "MSEngraved.ttf",        # SMuFL, engraved (from Leland, MuseScore)
    "Serif": "MSSerif.ttf",              # serif text (from Edwin, MuseScore)
    "SerifB": "MSSerif-Bold.ttf",
    "SerifI": "MSSerif-Italic.ttf",
    # and its legible one: Hyperlegible Sans, as its authors publish it (SIL OFL, no Reserved Font Name, unmodified)
    "Legible": "HyperlegibleSans-Regular.ttf",
    "LegibleB": "HyperlegibleSans-Bold.ttf",
    "LegibleI": "HyperlegibleSans-Italic.ttf",
}

# the fonts of each theme, the first one its own (SPEC §4): {font: …}, the option and the Appearance panel choose
THEME_FONTS = {"realbook": ("hand", "brush"), "clean": ("sans", "engraved", "legible"), "grid": ("brush", "hand")}
# what a font changes in the theme (layout.Theme fields); the first font of a theme changes nothing. time_digits and
# symbol_scale: the SMuFL fonts drawn at their standard size (MS Hand's digits and notes are not)
FACES = {
    ("realbook", "brush"): dict(text="BrushText", title="BrushText", chord="BrushText", label="BrushText",
                                note="BrushText", music="Brush", smufl_font="Brush", time_digits=1.0),
    ("clean", "engraved"): dict(text="Serif", title="SerifB", chord="SerifB", label="SerifB", note="SerifI",
                                music="Engraved", smufl=True, smufl_font="Engraved", time_digits=1.0,
                                symbol_scale=0.62),
    # grid: its own font written out too, so that fonts_for_theme loads it
    ("grid", "brush"): dict(title="BrushText", chord="BrushText"),
    ("grid", "hand"): dict(title="HandScript", chord="HandScript"),
    ("clean", "legible"): dict(text="Legible", title="LegibleB", chord="LegibleB", label="LegibleB", note="LegibleI"),
}
ALL_FONTS = tuple(f for fs in THEME_FONTS.values() for f in fs)


def font_choice(theme: str, font: str | None) -> str:
    """The font asked for, if the theme has it; else the theme's own."""
    own = THEME_FONTS.get(theme, ("",))
    return font if font in own else own[0]


_HERE = Path(__file__).resolve().parent
FONT_DIRS = [
    _HERE.parent / "assets" / "fonts",       # src/assets/fonts (shared with the Flet app)
    _HERE / "fonts",
    Path("/usr/share/fonts/truetype/freefont"),
    Path("/usr/share/fonts/truetype/dejavu"),
    Path.home() / "Library/Fonts",
    Path("/Library/Fonts"),
    Path("C:/Windows/Fonts"),
]


def fonts_for_theme(theme: str, font: str | None = None) -> set[str]:
    """The faces a theme draws with, with one of its fonts; MS Hand is always there (the music glyphs any font lacks)."""
    base = {"Sans", "SansB", "Sym", "Hand"} | ({"SansI"} if theme == "clean" else {"HandScript"})
    extra = FACES.get((theme, font_choice(theme, font)), {})
    return base | {v for k, v in extra.items() if isinstance(v, str) and v in FONT_FILES}


class _Face:
    """Just what the layout needs from a font: character coverage, advances, ascent/descent."""

    def __init__(self, path: Path):
        from fontTools.ttLib import TTFont
        f = TTFont(str(path), lazy=True)
        self.path = path
        self.upm = f["head"].unitsPerEm
        cmap = f.getBestCmap()
        hmtx = f["hmtx"]
        scale = 1000.0 / self.upm
        # widths in 1/1000 em, rounded like reportlab does: PDF output stays identical
        self.charToGlyph = cmap
        self.widths = {cp: int(round(hmtx[g][0] * scale)) for cp, g in cmap.items()}
        notdef = f.getGlyphOrder()[0]
        self.missing_width = int(round(hmtx[notdef][0] * scale))
        hhea = f["hhea"]
        self.ascent = hhea.ascent / self.upm
        self.descent = hhea.descent / self.upm      # negative
        os2 = f["OS/2"] if "OS/2" in f else None
        if os2 is not None and os2.fsSelection & (1 << 7):    # USE_TYPO_METRICS
            asc, desc = os2.sTypoAscender, os2.sTypoDescender
        else:
            asc, desc = hhea.ascent, hhea.descent
        # where the baseline falls inside a line box of height 1 em (Flutter, height=1.0)
        self.baseline_ratio = asc / (asc - desc)
        self.family = f["name"].getDebugName(1)
        sub = (f["name"].getDebugName(2) or "").lower()
        self.bold = "bold" in sub
        self.italic = "italic" in sub or "oblique" in sub
        f.close()


class _FontRef:
    def __init__(self, face: _Face):
        self.face = face


class _Faces(dict):
    """The loaded faces; one asked for and not loaded yet is loaded then (a font of the panel, of another theme)."""

    def __init__(self, registry: "FontRegistry"):
        super().__init__()
        self.registry = registry

    def __missing__(self, name):
        self.registry.load([name])
        return dict.__getitem__(self, name)


class FontRegistry:
    """name → font file; string widths in points."""

    def __init__(self):
        self.faces: dict[str, _Face] = _Faces(self)

    def load(self, names) -> "FontRegistry":
        for name in names:
            if dict.__contains__(self.faces, name):
                continue
            file = FONT_FILES[name]
            path = next((d / file for d in FONT_DIRS if (d / file).exists()), None)
            if path is None:
                sys.exit(f"Font {file} not found. Put it in {FONT_DIRS[0]} (see SPEC.md §7).")
            self.faces[name] = _Face(path)
        return self

    def paths(self) -> dict[str, str]:
        return {n: str(f.path) for n, f in self.faces.items()}

    # reportlab-compatible API used by the layout code
    def getFont(self, name: str) -> _FontRef:
        return _FontRef(self.faces[name])

    def stringWidth(self, text: str, name: str, size: float) -> float:
        face = self.faces[name]
        w = face.widths
        return sum(w.get(ord(ch), face.missing_width) for ch in text) * size * 0.001

    def ascent(self, name: str) -> float:
        return self.faces[name].ascent

    def descent(self, name: str) -> float:
        return self.faces[name].descent


_REGISTRY: FontRegistry | None = None


def registry(theme: str = "realbook", font: str | None = None) -> FontRegistry:
    """Shared registry with the fonts of a theme loaded (any other face loads when it is first asked for)."""
    global _REGISTRY
    if _REGISTRY is None:
        _REGISTRY = FontRegistry()
    return _REGISTRY.load(fonts_for_theme(theme, font))
