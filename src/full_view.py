"""The sheet in full screen (SPEC §8.2), a part of main.App. Two modes, each with two fits (the whole page on the screen,
or as wide as the screen):
- by page: turned with keys, pedal, the ‹ › buttons and taps (upper half of the screen back, lower half on), never
  scrolled nor zoomed; as wide as the screen it goes on by portions, cut between rows of bars (full_portions);
- continuous: the pages one under the other, scrolled; − and + zoom from the fit, drawing the pages again at the new size
  so they stay sharp. While the pages are not wider than the screen they move only up and down, then in every direction.
Two fingers never zoom: on tablets that was hard to start and mixed up with scrolling."""
from __future__ import annotations

import asyncio
import contextlib

import flet as ft

from modernsheet import ui_icons as ic
from modernsheet.i18n import tr

PAGE_PADDING = 10                                    # Flet's own, around everything on a page
SCREENFUL = 0.85                                     # of the screen: what a key or the pedal scrolls when enlarged
ZOOMS = (1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)        # of the size that fits: the whole page on the screen
EDGE = 16                                            # over and under the pages when they are taller than the screen


class FullView:
    def build_full_view(self):
        self.zoom = 1.0                              # continuous: times the whole-page size
        self.zoom_custom = False                     # continuous: − or + pressed (else the zoom follows the fit)
        self.full_fit = "page"                       # "page": the whole page on the screen; "width": as wide as the screen
        self.full_size = (0.0, 0.0)                  # of what is in the viewer
        self.full_gap = 0.0                          # between its pages
        self.viewer = ft.InteractiveViewer(content=ft.Container(), expand=True, scale_enabled=False, pan_enabled=True,
                                           constrained=False, boundary_margin=ft.Margin.all(0),
                                           on_transform_changed=self.on_full_moved,
                                           on_interaction_start=self.on_full_touched, on_size_change=self.on_full_size)
        self.full_tells = True                       # the client can say where the sheet is (not before Flet 1.1.x)
        self.full_x, self._drag = 0.0, None
        self.full_room: tuple[float, float] | None = None          # its real size on the screen, once Flet has told it
        self.full_start: int | None = None           # the page to show, until the reader moves the sheet
        self.full_edge = float(EDGE)
        self.full_y = 0.0                            # how far down it was moved, as last told by the viewer
        self.zoom_text = ft.Container(ft.Text("100%", size=13, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.CENTER), width=46,
                                      tooltip=tr("ed.zoom_fit"), on_click=lambda e: self.run(self.set_zoom(1.0)))
        # back and on, as the keys and the pedal: a page (a screen if enlarged), and in a setlist the song before or after
        self.back_btn = ic.button("chevron-left", tr("ed.turn_back"), lambda e: self.run(self.turn_page(-1)), size=24)
        self.on_btn = ic.button("chevron-right", tr("ed.turn_on"), lambda e: self.run(self.turn_page(1)), size=24)
        self.turn_bar = ft.Container(
            bgcolor=ft.Colors.with_opacity(0.85, ft.Colors.OUTLINE_VARIANT), border_radius=20, height=40,
            content=ft.Row(tight=True, spacing=4, controls=[self.back_btn, self.on_btn]))
        # the mode and the fit, as in the Settings (a choice here is kept there too)
        def seg(values, on):
            return ft.SegmentedButton(
                selected=[values[0][0]], show_selected_icon=False,
                segments=[ft.Segment(value=v, label=ft.Text(text, size=12, no_wrap=True)) for v, text in values],
                style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=6), visual_density=ft.VisualDensity.COMPACT),
                on_change=lambda e: self.run(on(e.control.selected[0])))
        self.mode_seg = seg([("single", tr("opt.turn.single")), ("scroll", tr("opt.turn.scroll"))], self.set_full_mode)
        self.fit_seg = seg([("page", tr("opt.fit.page")), ("width", tr("opt.fit.width"))], self.choose_fit)
        self.view_bar = ft.Container(
            bgcolor=ft.Colors.with_opacity(0.85, ft.Colors.OUTLINE_VARIANT), border_radius=20, height=40,
            padding=ft.Padding.symmetric(horizontal=6),
            content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                           controls=[self.mode_seg, self.fit_seg]))
        self.zoom_bar = ft.Container(
            bgcolor=ft.Colors.with_opacity(0.85, ft.Colors.OUTLINE_VARIANT), border_radius=20, height=40,
            content=ft.Row(tight=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.button("minus", tr("ed.zoom_out"), lambda e: self.run(self.step_zoom(-1)), size=18), self.zoom_text,
                ic.button("plus", tr("ed.zoom_in"), lambda e: self.run(self.step_zoom(1)), size=18)]))

    def full_view(self) -> ft.Control:
        """The viewer as the full screen shows it; a tap turns the page, at 100%."""
        return ft.GestureDetector(expand=True, content=self.viewer, on_scroll=self.on_full_wheel, on_tap_up=self.on_single_tap)

    def viewport(self) -> tuple[float, float]:
        """The room of the sheet: as measured by Flet; before that, the window without the system's areas and the strip of
        the live mode."""
        if self.full_room:
            return self.full_room
        from setlist_view import STRIP_H
        w, h = (self.page.width or 1000) - 2 * PAGE_PADDING, (self.page.height or 800) - 2 * PAGE_PADDING
        insets = getattr(getattr(self.page, "media", None), "padding", None)
        if insets is not None:
            w -= (insets.left or 0) + (insets.right or 0)
            h -= (insets.top or 0) + (insets.bottom or 0)
        return w, h - (STRIP_H if self.live else 0)

    def draw_full(self, gap: float):
        """Put the pages (page_views, already at the current zoom) in the viewer: the current one, or all of them. Across,
        and down if it is one page, what fits in the screen is a point narrower than it: Flutter's viewer then does not move
        it at all in that direction. Sideways one drags only a sheet wider than the screen."""
        w, h = self.viewport()
        w, h = w - 1, h - 1
        self.full_gap = gap
        pw, ph = self.page_views[0].width, self.page_views[0].height
        if self.single_mode():
            self.current_page = max(0, min(len(self.page_views) - 1, self.current_page))
            self.full_size = max(w, pw), max(h, ph)
            content, align = self.page_views[self.current_page], ft.Alignment.CENTER
        else:
            n = len(self.page_views)
            self.full_edge = max(EDGE, (h + 1 - ph) / 2) if ph > h else (h + 1 - ph) / 2       # the first page begins centred
            self.full_size = max(w, pw), max(h, n * ph + (n - 1) * gap + 2 * self.full_edge)
            content = ft.Column(self.page_views, spacing=gap, tight=True)
            align = ft.Alignment.TOP_CENTER
        self.show_turns(update=False)                # sent with the pages
        self.viewer.pan_enabled = not self.page_mode()          # by page it never scrolls: keys, pedal and taps turn it
        self.viewer.content = ft.Container(content, width=self.full_size[0], height=self.full_size[1], alignment=align,
                                           padding=None if self.single_mode() else ft.Padding.only(top=self.full_edge))

    async def full_position(self) -> tuple[float, float]:
        """The point of the sheet at the top left of the screen. An older Flet client (the preview app of a tablet) cannot
        say it: then it is where the app moved it, and the fingers after that."""
        if self.full_tells:
            try:
                t = await self.viewer.get_transform()
                self.full_x, self.full_y = -t.translation_x, -t.translation_y
            except Exception as err:                 # noqa: BLE001 — or the viewer is not on the screen yet, or no longer
                if "unknown" in str(err).lower():
                    self.full_tells = False
                    self.viewer.on_interaction_update, self.viewer.interaction_update_interval = self.on_full_dragged, 40
                    self.viewer.update()
        return self.full_x, self.full_y

    async def full_move(self, x: float, y: float, at_x: float, at_y: float):
        """Take the sheet from a position to another."""
        with contextlib.suppress(Exception):
            if not self.full_tells:
                await self.viewer.reset()            # from a place that is known for sure
                at_x = at_y = 0.0
            await self.viewer.pan(at_x - x, at_y - y)
        if not self.full_tells:
            self.full_x, self.full_y = x, y

    async def full_go(self, x: float | None, y: float | None):
        """Move the sheet there (None: as it is), as far as its edges allow. Just after a drawing the viewer still has the
        size of before, and stops at its edges: then it is asked again, until the new one is in place."""
        w, h = self.viewport()
        for _ in range(8):
            at_x, at_y = await self.full_position()
            x = at_x if x is None else x
            y = at_y if y is None else y
            x, y = max(0.0, min(x, self.full_size[0] - w)), max(0.0, min(y, self.full_size[1] - h))
            if self.full_tells and abs(x - at_x) <= 1 and abs(y - at_y) <= 1:
                break
            await self.full_move(x, y, at_x, at_y)
            if not self.full_tells:                  # it cannot be checked: once more when the new size is surely there
                await asyncio.sleep(0.15)
                await self.full_move(x, y, at_x, at_y)
                break
            now_x, now_y = await self.full_position()
            if abs(x - now_x) <= 1 and abs(y - now_y) <= 1:
                break
            await asyncio.sleep(0.04)
        self.show_turns()

    async def continuous_step(self, d: int) -> bool:
        """Continuous: keys, pedal and ‹ › go to the next page with the whole page on the screen, else almost a screen
        on, so that no line is skipped. False at the end already (live: then the next song)."""
        if self.zoom != 1:
            return await self.full_scroll(d)
        page = (await self.middle())[0]                # the page really in view, however one got there
        at = page + d
        if not 0 <= at < len(self.page_views):
            return False
        self.current_page = at
        await self.scroll_to_page(at, 250)
        return True

    async def full_scroll(self, d: int) -> bool:
        """Enlarged: a key or the pedal scrolls almost a screen, so that no line is skipped. False at the end already."""
        h = self.viewport()[1]
        y, last = (await self.full_position())[1], self.full_size[1] - h
        if (d > 0 and y >= last - 2) or (d < 0 and y <= 2):
            return False
        await self.full_go(None, y + d * h * SCREENFUL)
        return True

    # ---- by page, as wide as the screen: portions of the pages, cut between rows of bars
    def full_portions(self) -> list[float]:
        """Where each portion begins in the viewer (from the top of the sheet), page after page: a portion is a screen
        high and ends after the last row of bars that fits in it whole (a row: the bars and what is drawn with them,
        DisplayList.hits); a row taller than the screen, or a page without rows (lyrics view), is cut where it must."""
        h = self.viewport()[1]
        ph, k = self.dl.page_size[1], self.scale
        view_h = self.page_views[0].height
        ends: dict[int, list[float]] = {}            # page → where its rows end, from the top of the page (screen units)
        rows: dict[tuple[int, int], list[float]] = {}
        for page, kind, bar, _stem, _x0, y0, _x1, y1 in self.dl.hits:
            r = rows.setdefault((page, bar), [1e9, -1e9])
            r[0], r[1] = min(r[0], (ph - max(y0, y1)) * k), max(r[1], (ph - min(y0, y1)) * k)
        spans = sorted((p, top, bottom) for (p, _), (top, bottom) in rows.items())
        for p, top, bottom in spans:                  # bars of one row overlap: a row ends where the next one begins
            e = ends.setdefault(p, [])
            if e and top < e[-1]:
                e[-1] = max(e[-1], bottom)
            else:
                e.append(bottom)
        out: list[float] = []
        for p in range(len(self.page_views)):
            top = self.page_corner(p)[1]
            start = 0.0
            out.append(top)
            cuts = [c + 9 * k for c in ends.get(p, [])]          # just after a row: its clef tail, lyrics and marks with it
            while start + h < view_h - 1:
                fit = [c for c in cuts if start + 0.25 * h < c <= start + h]
                start = max(fit) if fit else start + (h if cuts else h - 40)
                out.append(top + start)
        return out

    async def full_portion(self, d: int) -> bool:
        """By page, as wide as the screen: the next (d 1) or previous (-1) portion, or this one again (0). False if
        there is none: the end of the song (live: then the next song)."""
        starts = self.full_portions()
        y = (await self.full_position())[1]
        last = self.full_size[1] - self.viewport()[1]
        cur = max((i for i, s in enumerate(starts) if s <= y + 2), default=0)
        if y >= last - 2 and d > 0 and cur < len(starts) - 1 and starts[cur + 1] > last:
            return False                              # the sheet is at its end: nothing further to show
        at = cur + d
        if not 0 <= at < len(starts):
            return False
        await self.full_go(None, starts[at])
        return True

    # ---- the mode and the fit, chosen on the full screen
    def show_full_bar(self):
        self.mode_seg.selected = ["single" if self.settings.page_turn == "single" else "scroll"]
        self.fit_seg.selected = [self.full_fit]
        self.zoom_bar.visible = not self.page_mode()   # by page there is no zoom
        self.show_zoom()

    async def set_full_mode(self, mode: str):
        """By page or continuous, from the point in the middle of the screen (kept in the Settings)."""
        if mode == self.settings.page_turn:
            return
        whole = self.single_mode()                     # from a whole page: its top, not its middle
        point = await self.middle()
        self.settings.page_turn = mode
        self.run(self.save_settings())
        self.zoom_custom = False
        self.follow_fit()
        self.show_full_bar()
        await self.redraw_around(*point)
        if self.page_mode() and self.full_fit == "width":
            await self.to_portion(point[0], whole)

    async def choose_fit(self, fit: str):
        """The whole page or the screen's width (kept in the Settings); continuous: the zoom starts again from it."""
        if fit == self.full_fit:
            return
        whole = self.single_mode()                     # from a whole page: its top, not its middle
        point = await self.middle()
        self.full_fit = self.settings.full_fit = fit
        self.run(self.save_settings())
        self.zoom_custom = False
        self.follow_fit()
        self.show_full_bar()
        await self.redraw_around(*point)
        if self.page_mode() and fit == "width":
            await self.to_portion(point[0], whole)

    async def to_portion(self, page: int, top: bool):
        """By page, as wide as the screen: the first portion of `page` (top), or the one the screen is in."""
        if top:
            await self.full_go(None, self.page_corner(page)[1])
        await self.full_portion(0)

    def page_corner(self, page: int) -> tuple[float, float]:
        """Where a page begins in the viewer."""
        pw, ph = self.page_views[0].width, self.page_views[0].height
        x = (self.full_size[0] - pw) / 2
        return (x, (self.full_size[1] - ph) / 2) if self.single_mode() else (x, self.full_edge + page * (ph + self.full_gap))

    def page_at(self, y: float) -> int:
        """The page in the middle of the screen when the sheet is moved down by y."""
        step = self.page_views[0].height + self.full_gap
        return max(0, min(len(self.page_views) - 1, int((y + self.viewport()[1] / 2 - self.full_edge) / step)))

    async def middle(self) -> tuple[int, float, float]:
        """What is in the middle of the screen: page, and where on it (0…1 across and down)."""
        if self.full_start is not None:              # just entered: the page's middle, or its top if it is taller
            ph = self.page_views[0].height if self.page_views else 0
            h = self.viewport()[1]
            return self.full_start, 0.5, 0.5 if ph <= h else h / 2 / ph
        (w, h), (x, y) = self.viewport(), await self.full_position()
        pw, ph = self.page_views[0].width, self.page_views[0].height
        page = self.current_page if self.single_mode() else self.page_at(y)
        left, top = self.page_corner(page)
        return page, (x + w / 2 - left) / pw, (y + h / 2 - top) / ph

    async def on_full_wheel(self, e: ft.ScrollEvent):
        """The mouse wheel, which the viewer ignores when it does not zoom."""
        if e.scroll_delta:
            self.full_start = None
            x, y = await self.full_position()
            await self.full_go(x + e.scroll_delta.x, y + e.scroll_delta.y)

    def on_full_moved(self, e):
        self.full_x, self.full_y = -e.translation_x, -e.translation_y
        self.show_turns()

    def on_full_touched(self, e):
        self.full_start = None                       # from now on the sheet is where the reader puts it
        self._drag = e and (e.local_focal_point, self.full_x, self.full_y)

    def on_full_dragged(self, e):
        """Only for a client that does not tell the position: from where the finger started."""
        if self.full_tells or not self._drag:
            return
        (start, x, y), (w, h) = self._drag, self.viewport()
        self.full_x = max(0.0, min(x + start.x - e.local_focal_point.x, self.full_size[0] - w))
        self.full_y = max(0.0, min(y + start.y - e.local_focal_point.y, self.full_size[1] - h))
        self.show_turns()

    # ---- back and on, only where there is somewhere to go
    def turns(self) -> tuple[bool, bool]:
        """Whether one can go back and on from here."""
        if self.single_mode():
            back, on = self.current_page > 0, self.current_page < len(self.page_views) - 1
        else:
            back, on = self.full_y > 2, self.full_y < self.full_size[1] - self.viewport()[1] - 2
        if self.live:                                # past the song, the one before or after
            back, on = back or self.live.at > 0, on or self.live.at < len(self.live.places) - 1
        return back, on

    def show_turns(self, update: bool = True):
        back, on = self.turns()
        if (self.back_btn.disabled, self.on_btn.disabled) == (not back, not on):
            return
        ic.set_enabled(self.back_btn, back)
        ic.set_enabled(self.on_btn, on)
        if update:
            with contextlib.suppress(RuntimeError):  # not on the screen
                self.turn_bar.update()

    async def on_full_size(self, e):
        """The room is not as it was thought, or changed (the window going full screen, a tablet turned): again, around the
        same point."""
        new = (e.width, e.height)
        if not self.fullscreen or not self.dl or min(new) < 50 or (
                self.full_room and max(abs(a - b) for a, b in zip(new, self.full_room)) < 0.5):
            return
        point = await self.middle()
        self.full_room = new
        await self.redraw_around(*point)

    async def redraw_around(self, page: int, across: float, down: float):
        """Draw again with that point of the sheet in the middle of the screen."""
        self.current_page = page
        self.draw()
        (w, h), (left, top) = self.viewport(), self.page_corner(page)
        await self.full_go(left + across * self.page_views[0].width - w / 2, top + down * self.page_views[0].height - h / 2)

    # ---- zoom
    async def step_zoom(self, d: int):
        """Continuous only: the next size up or down (from the whole page, 100%, to 300%), from the one shown."""
        if self.page_mode():
            return
        near = min(range(len(ZOOMS)), key=lambda i: abs(ZOOMS[i] - self.zoom))
        if (ZOOMS[near] - self.zoom) * d > 0:          # the fit was between two steps: the nearest one that way
            target = ZOOMS[near]
        else:
            target = ZOOMS[max(0, min(len(ZOOMS) - 1, near + d))]
        self.zoom_custom = True
        await self.set_zoom(target)

    def follow_fit(self):
        """Continuous, until − or + is pressed: the zoom that gives the fit chosen (the window's size may change)."""
        if not self.zoom_custom:
            self.zoom = 1.0 if self.full_fit == "page" else max(1.0, self.fit_scale("width") / self.fit_scale("page"))

    def show_zoom(self):
        self.zoom_text.content.value = f"{round(self.zoom * 100)}%"

    async def set_zoom(self, zoom: float):
        """The pages again at another size, around what is in the middle of the screen."""
        if zoom == self.zoom or not self.fullscreen or not self.dl:
            return
        point = await self.middle()
        self.zoom = zoom
        self.show_zoom()
        await self.redraw_around(*point)             # with one page at a time, all of them now if enlarged
