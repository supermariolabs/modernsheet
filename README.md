<p align="center">
  <img src="docs/assets/img/logo.png" alt="Modern Sheet" width="96">
</p>

<p align="center"><b>English</b> · <a href="README.it.md">Italiano</a></p>

<h1 align="center">Modern Sheet</h1>

<p align="center">
  <b>Fake Book style lead sheets, from a plain text file.</b><br>
  Song library · editor with live preview · PDF · Google Drive sync
</p>

<p align="center">
  <a href="https://modernsheet.app/en/">modernsheet.app</a> ·
  <a href="https://modernsheet.app/en/guide/">Guide</a> ·
  <a href="https://modernsheet.app/en/format/">The .chs format</a>
</p>

<p align="center">
  <a href="https://github.com/supermariolabs/modernsheet/actions/workflows/tests.yml"><img src="https://github.com/supermariolabs/modernsheet/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-blue" alt="License GPL-3.0"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+">
</p>

<p align="center">
  <img src="docs/assets/img/app-editor-en.jpg" alt="The Modern Sheet editor: source on the left, sheet updated live on the right" width="860">
</p>

Write chords in a readable text format (`.chs`) and Modern Sheet lays them out like a Fake Book: staff, chord symbols with superscript extensions, coloured section boxes, repeats, endings, signs, lyrics. On screen, as you type, and as PDF.

## Features

**The `.chs` format**
- Plain text: chords in square brackets, bar lines, sections, lyrics; write it with any editor.
- Durations in beats, bars with or without bar lines, continuations (`%`), stops.
- Repeats (`x3`), 1st/2nd/3rd endings, Segno, Coda, To Coda, D.C./D.S. al Fine, references to sections already written with **automatic transposition**.
- Key changes (with courtesy naturals and the new key's name) and time changes, also in the middle of a row.
- Rhythm marks (pushes, ties, rhythm slashes, fermata, diamond), optional chords, annotations, text lines.
- **Guitar tablature** for the notated parts, under the staff or instead of it, with string and fret chosen by the app.
- **Real notes** for intros, riffs and heads, on the same page as the chord symbols: **written right in the `.chs`** (`| [Gm7] G8 Bb D F [C7] A G E C |`) or from MusicXML.
- **MIDI commands** sent when a song opens (sounds, banks, controllers, SysEx), to set up keyboards and sound modules on stage.
- Versioned format (`{format: v1}`): today's files will stay readable.

**The layout**
- **Fake Book** theme (handwritten, or jazz marker) or **Clean** (modern, classic engraving or highly legible); uniform bar grid, no overlaps.
- Transposition, standard or jazz chord symbols (Δ, –, ø, °), colours by section type.
- Adjustable sizes of staff, chords, lyrics and annotations, for every song or for one song.
- The same engine draws the app's screen and the PDF: what you see is what you print.

**The app** (Flet: macOS, Windows, Linux and Android; iPad and iPhone in beta)
- **Reference links** in the song (`{link: …}`: a video, a recording), opened with a tap and, if you like, in the PDF too.
- Library with cards, A–Z groups, sorting, folders (with renaming), search with `A*`, `*text*`, `#tag`, `&`, `|`.
- **Setlists** for playing live: the order of the songs, the key of the gig, date and notes, and the next song always in view.
- View mode, full screen by page (turned with a tap, the keyboard or a pedal) or continuous (scrolled, with zoom), whole page or width.
- **Lyrics view**: the words with the chords above, without a staff, also in two columns or without chords for singers.
- Dark editor with highlighting, changes shown in green until you save, undo/redo, directive suggestions, read-only MusicXML tabs (convertible to notes in the `.chs`), live preview with the block at the caret framed.
- **Key found from the chords**, with the key changes: in the editor beside the source, with where it disagrees with the key written and the chords out of the key in red; one tap writes it into songs that have none.
- Guided editor (*Insert* menu) and visual editors to change **chords and notes right on the sheet**; notes can be played on a **MIDI keyboard**, with pads and buttons mapped to durations, chords and editing commands (MIDI learn).
- Sizes of staff, chords, lyrics and annotations, for every song or for a single one.
- **Local-first** sync with Google Drive or a folder (iCloud, Dropbox…): works offline, loses nothing.
- Import of `.chs`, **ChordPro** and **chords-over-words text** files (`.txt`, chords in Do Re Mi too; on the command line with `chordpro_cli.py`), and of songs and playlists from **iReal Pro** (`irealb://` links or the exported HTML page; on the command line too, with `ireal_cli.py`); songs from **chordsheet.com** from a text file or a public link (a whole account with the command line tool `chordsheet_cli.py`).
- Interface in English and Italian.

<p align="center">
  <img src="docs/assets/img/sheet-blues-con-melodia.png" alt="A blues with its intro in notation from MusicXML" width="420">
  <img src="docs/assets/img/app-library-en.jpg" alt="The library with the song cards" width="420">
</p>

## An example

```
{format: v1}
{title: My song}
{key: G}
{time: 4/4}

{start_of_verse: Verse}
| [G]First line | [Em7]of the lyrics | [C]and the [D7]chords | [G] |
{end_of_verse}

{start_of_chorus: Chorus}
|: [C] | [D] | [Bm7] | [Em7] :|
{end_of_chorus}
```

The full reference is at [modernsheet.app/en/format](https://modernsheet.app/en/format/); the examples in [`src/examples/`](src/examples/) are a tutorial of 27 lessons, from `001_primi_accordi.chs` to `027_bozza_da_chordsheet.chs`, that show every feature, with their PDFs in [`examples-pdf/`](examples-pdf/).

## Quick start

You need **Python 3.10** or later.

```
git clone https://github.com/supermariolabs/modernsheet.git
cd modernsheet
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
tools/doctor.sh        # optional: says what is missing on this machine
flet run                           # the desktop app
```

Or download the ready-made app for macOS, Windows or Linux from the **[Download](https://modernsheet.app/en/download/)** page.

From the command line:

```
python modernsheet_cli.py src/examples/025_tutto_insieme.chs -o out/          # PDF of a song
python modernsheet_cli.py src/examples/*.chs --theme clean -t 3  # Clean theme, transposed by 3 semitones
python modernsheet_cli.py --check src/examples/*.chs             # check only
python chordsheet_cli.py convert --pdf song.txt                  # from a chordsheet.com text
python chordsheet_cli.py account EMAIL -o folder/                # from your chordsheet.com account
python ireal_cli.py "irealb://…" -o folder/                      # from an iReal Pro link or playlist
python modernsheet_cli.py --help
```

Built apps (`flet build`):

```
flet build macos      # needs full Xcode and CocoaPods (brew install cocoapods)
flet build windows    # needs Visual Studio with the C++ tools
flet build linux
flet build ipa        # iPad/iPhone: a Mac with Xcode and an Apple Developer account
flet build apk        # Android
flet run --ios        # preview on iPad with the "Flet" app from the store (same Wi-Fi network)
```

## Documentation

| | |
|---|---|
| [App guide](https://modernsheet.app/en/guide/) · [Guida all'app](https://modernsheet.app/it/guida/) | installation, library, editor, sync |
| [The .chs format](https://modernsheet.app/en/format/) · [Il formato .chs](https://modernsheet.app/it/formato/) | syntax reference |
| [`tools/chordsheet_import/`](tools/chordsheet_import/README.md) | importing songs from Chord Sheet Maker (chordsheet.com), command line tool |
| [`tools/ireal_import/`](tools/ireal_import/README.md) | importing songs and playlists from iReal Pro (`irealb://` links), command line tool |
| [`SPEC.md`](SPEC.md) | full specification: format, layout rules, architecture, app (in Italian) |

## Project structure

```
src/modernsheet/      engine: parser → layout (DisplayList) → PDF / Flet / SVG backends
src/main.py           Flet app: library, editor with preview, settings
src/assets/           fonts (MS Hand, MS Brush, MS Engraved, MS Serif, Hyperlegible Sans, DejaVu, FreeSerif), app icons, interface icons (lucide/)
src/examples/         example songs (.chs + MusicXML)
examples-pdf/         PDFs generated from the examples
modernsheet_cli.py    command line
tests/                regression tests (pytest)
tools/                make_icons.py (app icons), build_site.py (website)
site/  docs/          website sources (Markdown, it/en) and the generated site for GitHub Pages
```

## Development

```
pytest                                   # regression tests: they must always pass
python tools/build_site.py               # rebuilds the website in docs/ from site/
python tools/make_icons.py               # rebuilds the icons from "MS icon.jpeg"
tools/publish_github.sh                  # prepares a publication on the github branch
MODERNSHEET_LIBRARY=/some/folder flet run    # the app on a songs folder of your choice
```

In VS Code: *Python: Select Interpreter* → `.venv`; launch configurations are in `.vscode/launch.json`, tests in the *Testing* panel. The project rules (spec and code kept in step, examples, tests, regenerated PDFs) are in [`CLAUDE.md`](CLAUDE.md) (in Italian).

## License

Modern Sheet is free software, released under the **GNU General Public License v3.0 or later**: see [`LICENSE`](LICENSE).

The bundled fonts have their own licenses, in [`src/assets/fonts/`](src/assets/fonts/): MS Hand, MS Hand Script, MS Brush, MS Brush Text, MS Engraved and MS Serif, converted and renamed versions of Petaluma (Steinberg), MuseJazz (Abraham Lee, Torsten Hämmerle), Leland and Edwin (MuseScore), all SIL Open Font License (credits and changes in `FONTLOG.txt`), Hyperlegible Sans (Matthew Stephens, SIL Open Font License), DejaVu (Bitstream Vera/DejaVu license), FreeSerif (GNU FreeFont, GPL with font exception). The interface icons are from [Lucide](https://lucide.dev) (ISC license, in [`src/assets/lucide/`](src/assets/lucide/)). The examples are original songs or in the public domain.
