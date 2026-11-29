"""Icons of the app: Lucide (https://lucide.dev, ISC license), one SVG per icon in src/assets/lucide/.

Every icon of the interface comes from here, so the whole app has one style: outline, 2 px stroke,
round caps. Flet's own icons (Material) are not used. An SVG is drawn with `ft.Image` and tinted
with a colour, which works wherever Flet takes an icon control (IconButton, FilledButton,
TextButton, PopupMenuButton, PopupMenuItem…).

An image is not dimmed by a disabled button the way a Material icon is: `set_enabled` does it.
Only the icons listed in `NAMES` are bundled; tests check that every name used exists.
"""
from __future__ import annotations

from pathlib import Path

import flet as ft

FOLDER = "lucide"                    # under src/assets
ASSETS = Path(__file__).resolve().parent.parent / "assets" / FOLDER

# sizes (logical pixels): app bar and toolbars, inline with text, decorative (empty states)
SIZE = 20
SMALL = 16
LARGE = 56

COLOR = ft.Colors.ON_SURFACE_VARIANT
DISABLED_OPACITY = 0.38              # Material's opacity for disabled content


def icon(name: str, size: float = SIZE, color: str | None = COLOR, tooltip: str | None = None) -> ft.Image:
    """The Lucide icon `name` (file name without .svg) as a tinted image."""
    return ft.Image(src=f"{FOLDER}/{name}.svg", width=size, height=size, color=color, tooltip=tooltip)


def button(name: str, tooltip: str, on_click=None, color: str | None = COLOR, size: float = SIZE,
           **kw) -> ft.IconButton:
    """An icon-only button: always with a tooltip, which is also its accessible name."""
    return ft.IconButton(icon(name, size, color), tooltip=tooltip, on_click=on_click, **kw)


def set_icon(btn: ft.IconButton, name: str, color: str | None = None):
    """Change the icon of a button made with `button` (keeps its size and, unless given, its colour)."""
    img = btn.icon
    img.src = f"{FOLDER}/{name}.svg"
    if color is not None:
        img.color = color


def set_enabled(btn: ft.Control, enabled: bool):
    """Enable or disable a button and dim its image icon like a disabled Material icon."""
    btn.disabled = not enabled
    img = getattr(btn, "icon", None)
    if isinstance(img, ft.Image):
        img.opacity = 1.0 if enabled else DISABLED_OPACITY


NAMES = sorted(p.stem for p in ASSETS.glob("*.svg")) if ASSETS.is_dir() else []
