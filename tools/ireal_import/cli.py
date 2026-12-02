"""Command line of the iReal Pro import (SPEC §9c):

  python ireal_cli.py LINK_OR_FILE … [-o DIR] [--list] [--match TEXT] [--pdf] [--literal]

Each argument is an irealb:// (or irealbook://) link, or a file that contains links (the HTML page iReal Pro
exports a playlist to, or a text file). Every song becomes a .chs in the output folder, never overwriting."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from modernsheet import parse, render_pdf
from modernsheet.library import new_song_path

from modernsheet.ireal import links, parse_link, to_chs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ireal_cli.py",
                                 description="Convert iReal Pro songs and playlists (irealb:// links) into Modern Sheet .chs files.")
    ap.add_argument("sources", nargs="+", help="irealb:// links, or files containing them (HTML export, text)")
    ap.add_argument("-o", "--output", default=".", help="folder for the .chs files (default: current folder)")
    ap.add_argument("--list", action="store_true", help="only list the songs")
    ap.add_argument("--match", default="", help="only songs whose title or composer contains this text")
    ap.add_argument("--pdf", action="store_true", help="also render each song as PDF")
    ap.add_argument("--literal", action="store_true",
                    help="keep the chart's structure as written in the link (no repeats or {ref} added for "
                         "repeated bars and sections)")
    args = ap.parse_args(argv)
    tunes = []
    for src in args.sources:
        found = links(src) if "://" in src else links(Path(src).read_text(encoding="utf-8", errors="replace"))
        if not found:
            print(f"{src}: no iReal Pro link found", file=sys.stderr)
            return 1
        for link in found:
            tunes += parse_link(link)
    q = args.match.casefold()
    tunes = [t for t in tunes if q in f"{t.title} {t.composer}".casefold()]
    if args.list:
        for t in tunes:
            print(" — ".join(x for x in (t.title, t.composer, t.style) if x))
        print(f"{len(tunes)} songs")
        return 0
    dest = Path(args.output)
    dest.mkdir(parents=True, exist_ok=True)
    warn = 0
    for t in tunes:
        conv = to_chs(t, literal=args.literal)
        path = new_song_path(dest, t.title or "iReal Pro")      # never overwrites
        path.write_text(conv.chs, encoding="utf-8")
        song = parse(conv.chs, base_dir=dest)
        problems = conv.notes + [str(w) for w in song.warnings]
        warn += bool(problems)
        print(f"{t.title} -> {path.name}" + ("  (to check)" if problems else ""))
        for n in problems:
            print(f"  {n}", file=sys.stderr)
        if args.pdf:
            render_pdf(song, str(path.with_suffix(".pdf")))
    print(f"{len(tunes)} converted into {dest}" + (f", {warn} to check" if warn else ""))
    return 0
