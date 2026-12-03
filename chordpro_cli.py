#!/usr/bin/env python3
"""Text with the chords over the words → ChordPro (.cho), or straight to .chs (SPEC §9e).

    python chordpro_cli.py song.txt                    # song.cho next to it
    python chordpro_cli.py *.txt -o out/               # in a folder
    python chordpro_cli.py song.txt --chs -o library/  # a .chs in the lyrics view, as the app's import does
    python chordpro_cli.py song.txt --title "My song" --artist "Me" --stdout
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from modernsheet import chordpro, chords_over  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Text with the chords over the words → ChordPro (.cho) or .chs")
    ap.add_argument("files", nargs="+", type=Path, help="text files (.txt)")
    ap.add_argument("-o", "--out", type=Path, help="folder for the results (default: next to each file)")
    ap.add_argument("--chs", action="store_true", help="write a .chs (lyrics view) instead of a .cho")
    ap.add_argument("--title", help="title (default: the file name)")
    ap.add_argument("--artist", help="artist")
    ap.add_argument("--stdout", action="store_true", help="print the ChordPro text instead of writing files")
    ap.add_argument("--force", action="store_true", help="convert even a text that does not look like chords over words")
    args = ap.parse_args(argv)
    failed = 0
    for f in args.files:
        try:
            text = chordpro.decode(f.read_bytes())
        except OSError as err:
            print(f"{f}: {err}", file=sys.stderr)
            failed += 1
            continue
        if not args.force and not chords_over.looks_like(text):
            print(f"{f}: no lines of chords over the words (--force to convert it anyway)", file=sys.stderr)
            failed += 1
            continue
        title = args.title or f.stem[:1].upper() + f.stem[1:]
        cho = chords_over.to_chordpro(text, title, args.artist or "")
        dest = args.out or f.parent
        if args.stdout:
            sys.stdout.write(cho)
            continue
        dest.mkdir(parents=True, exist_ok=True)
        if args.chs:
            paths, to_check = chordpro.import_text(dest, cho, title)
            for p in paths:
                print(f"{f} → {p}" + (" (to check)" if to_check else ""))
        else:
            out = dest / (f.stem + ".cho")
            out.write_text(cho, encoding="utf-8")
            print(f"{f} → {out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
