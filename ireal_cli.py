#!/usr/bin/env python3
"""Import from iReal Pro (kept outside the app): python ireal_cli.py --help  (SPEC §9c)."""
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here / "src"), str(here / "tools")]

from ireal_import.cli import main  # noqa: E402

sys.exit(main())
