"""Import from iReal Pro into .chs: a command-line tool kept outside the app (SPEC §9c). It reads irealb://
links (one song or a whole playlist, also from the HTML page iReal Pro exports) and writes one .chs per song.
Run it with `python ireal_cli.py --help`."""
from .convert import Conversion, Tune, links, parse_link, scramble, to_chs, unscramble

__all__ = ["Conversion", "Tune", "links", "parse_link", "scramble", "to_chs", "unscramble"]
