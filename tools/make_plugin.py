#!/usr/bin/env python3
"""make_plugin: a link import plugin (SPEC §9h) as the .zip to install in the app (Settings › Plugins › Install plugin…).

    python tools/make_plugin.py examples-import/esempio_plugin/plugin.json          # → esempio_plugin/… .zip next to it
    python tools/make_plugin.py mio_plugin.json -o ~/Desktop/                         # a folder, or a .zip name
    python tools/make_plugin.py mio_plugin.json --check                               # only check it

The JSON is checked as the app checks it (modernsheet.plugins.read_package: the fields it needs, every `match` pattern
on a named site, a known `as`), then written into the .zip as `plugin.json`, whatever the file's own name. The .zip is
named `<id>-<version>.zip`. Standard library and the app's engine only."""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from modernsheet import plugins  # noqa: E402


def build(source: Path, out: Path | None = None) -> Path:
    """The plugin's .zip from its JSON file; PluginError (or OSError) if it cannot be made."""
    data = source.read_bytes()
    plugin = plugins.read_package(data)                      # the app's own checks
    target = out or source.parent
    if target.suffix.lower() != ".zip":
        target = target / f"{plugin.id}-{plugin.version}.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(plugin.manifest, ensure_ascii=False, indent=2) + "\n"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(plugins.MANIFEST, text)
    plugins.read_package(target.read_bytes())               # and the .zip reads back
    return target


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="A Modern Sheet link import plugin (.zip) from its plugin JSON")
    ap.add_argument("json", type=Path, help="the plugin's JSON (plugin.json or any name)")
    ap.add_argument("-o", "--out", type=Path, help="a folder or a .zip file (default: next to the JSON)")
    ap.add_argument("--check", action="store_true", help="only check the JSON, write nothing")
    args = ap.parse_args(argv)
    try:
        if args.check:
            p = plugins.read_package(args.json.read_bytes())
            print(f"{args.json}: ok — {p.name} {p.version} ({p.id}), {', '.join(p.match)}")
            return 0
        target = build(args.json, args.out)
    except (plugins.PluginError, OSError) as err:
        print(f"{args.json}: {err}", file=sys.stderr)
        return 1
    print(target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
