"""Import from Chord Sheet Maker (chordsheet.com) into .chs: the command-line tool (SPEC §9). The
converter is modernsheet.chordsheet_com, which the app uses too; the login (account.py) stays outside the app. `convert` turns the text of the "Chords" field into a .chs; `account` logs in to the site and
downloads the songs of an account. Run it with `python chordsheet_cli.py --help`."""
from modernsheet.chordsheet_com import Conversion, convert as from_chordsheet_com

__all__ = ["Conversion", "from_chordsheet_com"]
