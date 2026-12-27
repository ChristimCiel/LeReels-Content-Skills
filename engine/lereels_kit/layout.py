# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Place captions and overlay groups in the shared vertical canvas, in design pixels."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import skia

from .paint import HEIGHT, WIDTH, Sheet, clamp, ease

# Edges from skills/effects/references/layers.md. The underlying footage stays full bleed.
LEFT, TOP, RIGHT, BOTTOM = 60, 150, WIDTH - 60, HEIGHT - 380
RAIL, PAD, HALF = 26, 12, 112
STEP = 8  # Sample the same design resolution in previews and exports.


@dataclass(frozen=True)
class Box:
    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self):
        return self.right - self.left

    @property
    def height(self):
        return self.bottom - self.top

    def clip(self, canvas):
        canvas.clipRect(skia.Rect.MakeLTRB(self.left, self.top, self.right, self.bottom))

    def inset(self, margin):
        return Box(self.left + margin, self.top + margin, self.right - margin, self.bottom - margin)

    def cut(self, zone):
        x, y, w, h = zone
        a, b = max(self.left, x), max(self.top, y)
        return a, b, min(self.right, x + w) - a, min(self.bottom, y + h) - b


def viewport(meter):
    return Box(LEFT, TOP + (RAIL if meter not in ("bottom", "none") else 0),
               RIGHT, BOTTOM - (RAIL if meter == "bottom" else 0))


def caption_y(room, y):
    return clamp(y, room.top + HALF, room.bottom - HALF)


def caption(canvas, room, item, t, y, over, split):
    """Reserve room for the plate, outlines, tilt and animated emphasis."""
    size = item.size
    wide = item.words.wide
    width = max(wide + size * 1.15 + 44, wide * 1.08 + size * 0.6)
    if item.mode == "scale":
        width = max(width, wide * 1.35 + size * 0.4)
    height = size * 1.72 + wide * abs(item.turn) / 55
    if item.mode == "outline":
        height += 100  # 40px entrance offset plus the outline and its shadow
    if item.mode == "comic":
        # Account for the opening punch without reducing the settled type.
        punch = 1 + 0.5 * (1 - ease("snap", (t - item.cue.t0) / 0.16))
        width, height = width * punch, height * punch
    factor = min(1.0, (room.width - 8) / width, (2 * HALF - 8) / height)
    canvas.save()
    room.clip(canvas)
    canvas.translate(WIDTH / 2, caption_y(room, y))
    canvas.scale(factor, factor)
    item.draw(canvas, t, 0, over, x=0, split=split)
    canvas.restore()


def protected(layer):
    # A full-width wash, subject cutout or underlying video needs the original camera coordinates.
    if layer.kind in ("person", "shader", "footage"):
        return False
    return not (layer.kind == "rect" and float(layer.spec["rect"][0]) >= WIDTH)


@dataclass(frozen=True)
class Placement:
    scale: float
    dx: float
    dy: float

    def apply(self, canvas):
        canvas.translate(self.dx, self.dy)
        canvas.scale(self.scale, self.scale)


def place(box, room):
    """Fit the entire effect as a unit. Keep its original centre if it already fits."""
    scale = min(1.0, room.width / box.width, room.height / box.height)
    x = clamp((1 - scale) * (box.left + box.right) / 2, room.left - box.left * scale, room.right - box.right * scale)
    y = clamp((1 - scale) * (box.top + box.bottom) / 2, room.top - box.top * scale, room.bottom - box.bottom * scale)
    return Placement(scale, x, y)


def _bounds(layers, scene, env_at):
    """Measure actual ink, including nested groups, plates, rotation, stroke and animated counts."""
    width, height = WIDTH * 3 // STEP, HEIGHT * 3 // STEP
    sheet = Sheet(width, height, 1 / STEP)
    sheet.canvas.translate(WIDTH, HEIGHT)
    end = scene.t1 - scene.t0
    times = {end * f for f in (0, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99)}
    for layer in layers:
        a = max(0, layer.start)
        b = min(end, layer.end + (layer.count - 1) * layer.stagger)
        if b > a:
            times.update((a, (a + b) / 2, b - 0.001))
    for t in sorted(times):
        env = env_at(scene, t)
        for layer in layers:
            if layer.alive(t):
                sheet.canvas.save()
                layer.draw(sheet.canvas, t, env)
                sheet.canvas.restore()
    a = cv2.extractChannel(sheet.pixels, 3)
    x, y, w, h = cv2.boundingRect(cv2.compare(a, 15, cv2.CMP_GT))
    if not w or not h:
        return None
    return Box(x * STEP - WIDTH, y * STEP - HEIGHT, (x + w) * STEP - WIDTH, (y + h) * STEP - HEIGHT)


def _has_caption(scene, layers):
    if not scene.captions:
        return False
    for cue in scene.cues:
        for layer in layers:
            start = max(cue.t0 - scene.t0, layer.start)
            end = min(cue.t1 - scene.t0, layer.end + (layer.count - 1) * layer.stagger)
            if end > start and not any(a <= start and end <= b for a, b in scene.hush):
                return True
    return False


def compose(scene, room, env_at):
    """One stable transform per effect. Its labels and artwork must move together."""
    groups = {}
    for layer in scene.layers:
        if protected(layer):
            groups.setdefault(layer.owner, []).append(layer)
    placed = {}
    for owner, layers in groups.items():
        box = _bounds(layers, scene, env_at)
        if not box:
            continue
        target = room.inset(PAD)
        if _has_caption(scene, layers):
            y = scene.caption_y
            above = Box(target.left, target.top, target.right, y - HALF - PAD)
            below = Box(target.left, y + HALF + PAD, target.right, target.bottom)
            # Side-by-side layouts may have room below the text instead of above it.
            low = box.top + box.bottom > 2 * y
            # Keep titles below a top shot. Switching sides for a few pixels of
            # animation overshoot would move the entire group onto the speaker.
            target = below if low else above
            if target.height < min(160, box.height):
                target = max((above, below), key=lambda r: r.height)
        placed[owner] = place(box, target)
    return placed


def draw(canvas, scene, layer, t, env):
    """Apply identical geometry to the renderer and the overlap inspector."""
    if scene.board.safe_area and protected(layer):
        viewport(scene.board.meter).clip(canvas)
        transform = scene.placements.get(layer.owner)
        if transform:
            transform.apply(canvas)
    layer.draw(canvas, t, env)
