"""Command line: python -m modernsheet song.chs [options]"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import render_pdf
from .layout import PAGE_FITS, THEMES
from .formats import CURRENT, detect, label, upgrade
from .parser import parse

def main(argv=None):
    """Command line: render .chs files to PDF, validate them (--check), show or upgrade the format version
    (the chordsheet.com import is a separate tool: chordsheet_cli.py). Returns the exit status: 1 with --check
    if a file has warnings (so it can be used in scripts and CI), else 0."""
    ap = argparse.ArgumentParser(description="Render .chs chord sheets to PDF lead sheets. "
                                 "To import from chordsheet.com use chordsheet_cli.py.")
    ap.add_argument("files", nargs="+", help=".chs input files")
    ap.add_argument("-o", "--output", help="output PDF (single input) or folder")
    ap.add_argument("-t", "--transpose", type=int, default=0, help="semitones, e.g. 2 or -3")
    ap.add_argument("--bars-per-line", type=int, default=4, help="default bars per line (default 4)")
    ap.add_argument("--bar-width", choices=["uniform", "fit"], default="uniform",
                    help="uniform: same width for every bar (default); fit: each line fills the page")
    ap.add_argument("--row-spacing", default="normal", metavar="compact|normal|wide|extra|N%",
                    help="space between rows: a name or a percentage of the normal one (50%%-300%%)")
    ap.add_argument("--notation", choices=["staff", "both", "tab"], default="staff",
                    help="notated bars: staff (default), staff + guitar tablature, or tablature only")
    ap.add_argument("--paper", choices=["A4", "Letter"], default="A4")
    ap.add_argument("--theme", choices=list(THEMES), default="realbook",
                    help="realbook: the Fake Book look, handwritten (default); clean: plain sans-serif")
    ap.add_argument("--chord-symbols", choices=["text", "jazz"], default="text",
                    help="text: as written (Cmaj7, Cm7); jazz: CΔ7, C-7, Cø7, C°7")
    ap.add_argument("--note-names", choices=["letters", "italian"], default="letters",
                    help="letters: C D E (as written); italian: Do Re Mi (display only, the source keeps letters)")
    ap.add_argument("--label-colors", default="theme", metavar="theme|by_type|#RRGGBB",
                    help="section box colour: theme default, one colour per section type, or a fixed hex colour")
    for name, what in (("staff", "staff and notes"), ("chord", "chord symbols"), ("lyric", "lyrics"),
                       ("note", "annotations and text lines")):
        ap.add_argument(f"--{name}-size", type=int, default=100, metavar="PERCENT",
                        help=f"size of {what}, %% of the theme's (default 100)")
    ap.add_argument("--view", choices=["auto", "lead", "lyrics", "chords"], default="auto",
                    help="lead: lead sheet; lyrics: words with the chords above; chords: grid of chords, no notes or words; "
                         "auto: what the song says ({view})")
    ap.add_argument("--columns", choices=["auto", "1", "2"], default="auto",
                    help="one or two columns (lyrics view: the words run from one into the other; lead sheet: two pages "
                         "side by side on the sheet); auto: what the song says ({columns})")
    ap.add_argument("--orientation", choices=["auto", "portrait", "landscape"], default="auto",
                    help="the sheet upright or sideways; auto: what the song says ({orientation})")
    ap.add_argument("--font", choices=["hand", "brush", "sans", "engraved", "legible"], default="",
                    help="the theme's font: realbook hand (default) or brush; clean sans (default), engraved or legible")
    ap.add_argument("--chords", choices=["auto", "show", "hide"], default="auto",
                    help="lyrics view: hide the chords (the words alone, for singers); auto: what the song says ({chords})")
    ap.add_argument("--voicings", choices=["auto", "hide", "show", "all"], default="auto",
                    help="piano voicings on the sheet: show the written ones ($left/$right), all (each chord the first "
                         "time it comes); auto: what the song says ({voicings}, hidden by default)")
    ap.add_argument("--page-fit", choices=PAGE_FITS, default="none",
                    help="(before 0.68.1, still read) one: shrink everything so that the whole song is on one page; two: "
                         "the same as --columns 2 --orientation landscape")
    ap.add_argument("--check", action="store_true", help="only parse and report warnings")
    ap.add_argument("--musicxml", action="store_true",
                    help="write MusicXML (.musicxml) instead of PDF: chords over slashes, notes, repeats (transposed by -t)")
    fmt = ap.add_argument_group(".chs format versions")
    fmt.add_argument("--format-info", action="store_true",
                     help=f"print the format of each file (this version reads up to {label(CURRENT)})")
    fmt.add_argument("--upgrade", action="store_true",
                     help=f"rewrite the files in place in the current format ({label(CURRENT)})")
    args = ap.parse_args(argv)

    status = 0
    if args.format_info or args.upgrade:
        return formats(args)
    for f in args.files:
        src = Path(f)
        text = src.read_text(encoding="utf-8")
        song = parse(text, transpose=args.transpose, base_dir=src.parent)
        if args.check:
            print(f"{src}: {len(song.sections)} sections, {len(song.bars)} bars")
        elif args.musicxml:
            from .musicxml_out import to_musicxml
            out = output_path(args, src, ".musicxml")
            out.write_text(to_musicxml(song), encoding="utf-8")
            print(f"{src} -> {out}")
        else:
            out = output_path(args, src, ".pdf")
            render_pdf(song, str(out), source=(text, src.name), bars_per_line=args.bars_per_line, bar_width=args.bar_width, row_spacing=args.row_spacing, notation=args.notation,
                       staff_size=args.staff_size, chord_size=args.chord_size, lyric_size=args.lyric_size,
                       note_size=args.note_size, page_fit=args.page_fit, view=args.view, columns=args.columns,
                       orientation=args.orientation, chords=args.chords, font=args.font, voicings=args.voicings,
                       paper=args.paper, theme=args.theme, chord_symbols=args.chord_symbols,
                       note_names=args.note_names, label_colors=args.label_colors)
            print(f"{src} -> {out}")
        for w in song.warnings:
            print(f"  warning: {w}", file=sys.stderr)
            status = 1 if args.check else status
    return status




def formats(args) -> int:
    status = 0
    for f in args.files:
        src = Path(f)
        text = src.read_text(encoding="utf-8")
        info = detect(text)
        if args.format_info:
            state = "declared" if info.declared else "not declared, read as v1"
            newer = f" — newer than this version (up to {label(CURRENT)})" if info.version > CURRENT else ""
            print(f"{src}: format {label(info.version)} ({state}){newer}")
            if info.problem:
                print(f"  warning: {info.problem}", file=sys.stderr)
            continue
        new, old, to = upgrade(text)
        if old > CURRENT:
            print(f"{src}: format {label(old)} is newer than this version: not changed", file=sys.stderr)
            status = 1
        elif new == text:
            print(f"{src}: already {label(to)}")
        else:
            src.write_text(new, encoding="utf-8")
            print(f"{src}: {label(old)} -> {label(to)}")
    return status


def output_path(args, src: Path, suffix: str) -> Path:
    """-o can be a file or a folder (a folder if it exists, ends with '/', or there are several inputs).
    Missing folders are created."""
    if not args.output:
        return src.with_suffix(suffix)
    o = Path(args.output)
    if len(args.files) > 1 or o.is_dir() or args.output.endswith(("/", os.sep)) or not o.suffix:
        o.mkdir(parents=True, exist_ok=True)
        return o / (src.stem + suffix)
    o.parent.mkdir(parents=True, exist_ok=True)
    return o
