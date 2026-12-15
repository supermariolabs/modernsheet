"""modernsheet — engine for the .chs chord-sheet format.

Three layers:
    1. parser / model    parse(text) -> Song                      (parser.py, model.py, musicxml.py, theory.py)
    2. layout            layout(song, **opts) -> DisplayList       (layout.py, fonts.py, display.py)
    3. backends          write_pdf / pdf_bytes (pdf.py), Flet canvas (flet_view.py), SVG (svg.py)

Typical use:
    from modernsheet import parse, layout, render_pdf
    song = parse(open("song.chs").read(), transpose=2, base_dir=".")
    dl = layout(song, theme="realbook")          # pages of drawing operations
    render_pdf(song, "song.pdf")                  # or: write_pdf(dl, "song.pdf")
"""
from __future__ import annotations

from .display import DisplayList
from .layout import THEMES, Layout, layout_class, layout_fitted, layout_sheets
from .model import Bar, Event, Section, Song
from .parser import parse

__version__ = "0.117.2"


def layout(song: Song, *, page_fit: str = "none", view: str = "auto", columns: str = "auto",
           orientation: str = "auto", **opts) -> DisplayList:
    """Lay out a parsed song. Options: bars_per_line, bar_width (uniform|fit), row_spacing (compact|normal|
    wide|extra or a factor / percentage), notation (staff|both|tab: guitar tablature), paper (A4|Letter),
    theme (realbook|clean), chord_symbols (text|jazz), note_names (letters|italian: Do Re Mi), label_colors (theme|by_type|#RRGGBB).
    view (auto|lead|lyrics): the lead sheet, or words with the chords above; auto: what the song says ({view}).
    columns (auto|1|2) and orientation (auto|portrait|landscape): the page (SPEC §4.2); auto: what the song says
    ({columns}, {orientation}), else 1 and portrait. page_fit (none|one|two), from before 0.68.1 and still read: one,
    shrink everything so that the whole song is on one page; two, the same as two columns in landscape."""
    for k in ("theme", "font", "chord_symbols", "note_names"):      # the song's own {theme} … over the options (SPEC §2.2)
        if k in song.meta:
            opts[k] = song.meta[k]
    page_fit = song.meta.get("page_fit", page_fit)
    if page_fit == "one":
        return layout_fitted(song, page_fit, view=view, **opts)
    cols = song.meta.get("columns", "1") if columns in ("auto", None, "") else str(columns)
    turn = song.meta.get("orientation", "portrait") if orientation in ("auto", None, "") else orientation
    if page_fit == "two":                                           # the old "2 side by side"
        cols, turn = "2", "landscape"
    return layout_sheets(song, columns=cols, orientation=turn, view=view, **opts)


def render_pdf(song: Song, target, source: tuple[str, str] | None = None, **opts) -> DisplayList:
    """Lay out and write a PDF to a path or binary file object; returns the DisplayList. source: (the .chs text, its
    file name), attached to the PDF if the song stands by itself (pdf_source)."""
    from .pdf import write_pdf
    dl = layout(song, **opts)
    write_pdf(dl, target, source)
    return dl


__all__ = ["parse", "layout", "render_pdf", "Layout", "DisplayList", "Song", "Section", "Bar", "Event", "THEMES"]
