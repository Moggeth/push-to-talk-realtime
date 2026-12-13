"""One-shot visual reveal. Never writes to an editor or the clipboard."""

from __future__ import annotations

import math
import time
from dataclasses import asdict, dataclass
from itertools import groupby

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from rewrite_replacement import canonical


def inserted_lines(backend, target, text):
    """Only accept a collapsed caret immediately following the exact insertion."""
    current, identity, _, caret = backend._focused()
    if current is None or asdict(current) != target or caret.CompareEndpoints(0, caret, 1):
        return []
    expected = canonical(text)
    if not expected.strip() or len(expected) > 4096:
        return []
    span = caret.Clone()
    span.MoveEndpointByUnit(0, 0, -len(expected))
    if canonical(span.GetText(8192)) != expected:
        return []
    coords = span.GetBoundingRectangles()
    if not coords or len(coords) % 4 or len(coords) > 64:
        return []
    bounds = backend.automation.GetFocusedElement().CurrentBoundingRectangle
    lines = []
    for i in range(0, len(coords), 4):
        x, y, w, h = coords[i : i + 4]
        if not 1 <= w <= 2400 or not 6 <= h <= 128:
            return []
        rect = (round(x), round(y), round(x + w), round(y + h))
        if (
            rect[0] < bounds.left - 1
            or rect[1] < bounds.top - 1
            or rect[2] > bounds.right + 1
            or rect[3] > bounds.bottom + 1
        ):
            return []
        lines.append(rect)
    again, ident, _, selection = backend._focused()
    if (
        again != current
        or ident != identity
        or caret.CompareEndpoints(0, selection, 0)
        or selection.CompareEndpoints(0, selection, 1)
    ):
        return []
    return lines


@dataclass
class Line:
    x: int
    y: int
    background: tuple
    ink: Image.Image
    runs: list


def analyze(image, x, y):
    """Separate glyphs on flat editor backgrounds. Discard source pixels immediately."""
    colors = image.getcolors(8192)
    if not colors:
        raise ValueError("nonuniform")
    count, bg = max(colors)
    if count < image.width * image.height * 0.38:
        raise ValueError("nonuniform")
    channels = ImageChops.difference(image, Image.new("RGB", image.size, bg)).split()
    ink = ImageChops.lighter(ImageChops.lighter(*channels[:2]), channels[2])
    columns = ink.point(lambda v: 255 if v > 34 else 0).getprojection()[0]
    runs = []
    for on, group in groupby(range(len(columns)), key=columns.__getitem__):
        if on:
            group = list(group)
            # Touching letters can share ink columns at small font sizes.
            start, end = group[0], group[-1] + 1
            pieces = max(1, round((end - start) / (image.height * 0.52)))
            for j in range(pieces):
                runs.append(
                    (
                        start + round((end - start) * j / pieces),
                        start + round((end - start) * (j + 1) / pieces),
                    )
                )
    halo = ink.filter(ImageFilter.GaussianBlur(1.4))
    return Line(x, y, bg, ImageChops.add(ink, halo), runs)


class Reveal:
    def __init__(self, size, lines):
        self.size = size
        self.lines = lines
        self.count = sum(len(line.runs) for line in lines)
        if not self.count:
            raise ValueError("no_ink")
        self.step = min(0.034, 0.79 / self.count)
        self.duration = self.count * self.step + 0.19

    def frame(self, elapsed):
        image = Image.new("RGBA", self.size)
        n = 0
        for line in self.lines:
            x, y = line.x, line.y
            h = line.ink.height
            draw = ImageDraw.Draw(image)
            tint = (255, 207, 105) if sum(line.background) < 420 else (161, 69, 187)
            previous = 0
            for index, (left, right) in enumerate(line.runs):
                age = elapsed - n * self.step
                n += 1
                if age >= 0.19:
                    previous = right
                    continue
                if age <= 0:
                    draw.rectangle(
                        (x + previous, y, x + line.ink.width - 1, y + h - 1),
                        fill=(*line.background, 255),
                    )
                    n += len(line.runs) - index - 1
                    break
                previous = right
                p = age / 0.19
                strength = math.sin(math.pi * p) ** 2
                tile = Image.new(
                    "RGBA",
                    (right - left, h),
                    (*line.background, round(255 * max(0, 1 - p * 3) ** 2)),
                )
                mask = line.ink.crop((left, 0, right, h))
                tile.paste(
                    (*tint, 255), (0, 0, right - left, h), mask.point(lambda v, s=strength: v * s)
                )
                image.alpha_composite(tile, (x + left, y))
                if n == 1:
                    cx = x + (left + right) // 2
                    cy = y + h // 2
                    r = round(h * (0.75 - 0.62 * p))
                    draw.arc(
                        (cx - r, cy - r, cx + r, cy + r),
                        -90 + 270 * p,
                        110 + 270 * p,
                        fill=(*tint, round(210 * (1 - p))),
                        width=max(1, h // 12),
                    )
                if n % 3 == 1:
                    cx = x + (left + right) // 2
                    cy = y + round(h * (0.42 - 0.55 * p))
                    r = max(1, round(h * 0.16 * strength))
                    draw.polygon(
                        [
                            (cx, cy - r),
                            (cx + 1, cy - 1),
                            (cx + r, cy),
                            (cx + 1, cy + 1),
                            (cx, cy + r),
                            (cx - 1, cy + 1),
                            (cx - r, cy),
                            (cx - 1, cy - 1),
                        ],
                        fill=(*tint, round(255 * strength)),
                    )
        return image


def play(rects, foreground, stop, deadline, notify):
    """Run on a short-lived Windows thread, independent of Tk and UI Automation."""
    from magic_surface import Surface, last_input, still_focused

    try:
        stamp = last_input()
        if not still_focused(foreground) or stop.is_set() or time.monotonic() > deadline:
            notify("magic_skipped")
            return
        x = min(r[0] for r in rects) - 8
        y = min(r[1] for r in rects) - 12
        size = (max(r[2] for r in rects) - x + 8, max(r[3] for r in rects) - y + 8)
        if size[0] > 2500 or size[1] > 850 or math.prod(size) > 1100000:
            raise ValueError("oversized")
        with Surface(x, y, size) as surface:
            lines = [analyze(surface.read(rect), rect[0] - x, rect[1] - y) for rect in rects]
            reveal = Reveal(size, lines)
            start = time.monotonic()
            if start > deadline:
                raise ValueError("expired")
            shown = False
            while not stop.is_set():
                elapsed = time.monotonic() - start
                if (
                    elapsed >= reveal.duration
                    or not still_focused(foreground)
                    or last_input() != stamp
                ):
                    break
                frame = reveal.frame(elapsed)
                if stop.is_set() or not still_focused(foreground) or last_input() != stamp:
                    break
                surface.show(frame)
                if not shown:
                    shown = True
                    notify("magic_shown")
                stop.wait(max(0.001, 1 / 120 - (time.monotonic() - start - elapsed)))
    except Exception:
        notify("magic_skipped")
