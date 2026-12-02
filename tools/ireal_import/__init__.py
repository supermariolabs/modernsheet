"""Import from iReal Pro into .chs from the command line (SPEC §9c); the converter is modernsheet.ireal, which
the app uses too. It reads irealb://
links (one song or a whole playlist, also from the HTML page iReal Pro exports) and writes one .chs per song.
Run it with `python ireal_cli.py --help`."""
from modernsheet.ireal import Conversion, Tune, links, parse_link, scramble, to_chs, unscramble

__all__ = ["Conversion", "Tune", "links", "parse_link", "scramble", "to_chs", "unscramble"]
