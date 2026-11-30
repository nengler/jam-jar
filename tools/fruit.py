"""
The fruit, drawn by code: one function a fruit, each painting its picture at the fruit's art size in the screen's colours.
tools/make-assets.py calls `draw(kind, size)` for every fruit that has no file of its own in art/fruit/, so a hand-drawn fruit
still wins: save `art/fruit/<kind>.aseprite` and that is what the game shows.

    python3 tools/fruit.py            every fruit on one sheet, tools/shots/fruit.png, four times its size on the screen
    python3 tools/fruit.py lemon      the same sheet with only that fruit

How a picture is made. A fruit is a few parts (a body, a stem, a leaf, a cut face) laid one over another. A part is a shape, said
as a test of whether a point is inside it, and a tone at each point from 0 (in shadow) to 1 (in the light); the tone picks a
colour from the part's ramp, in hard steps, so the shading is flat bands as drawn pixel art has. A round part gets its tone as a
ball would: the light is up and to the left, as it is on every picture in the game. When the parts are down, the picture's edge is
drawn over in each part's darkest colour, lighter on the side the light is. Nothing is random: what looks it (pores, speckles,
fibres) comes from a hash of the pixel, so a fruit is the same picture every time.

Only the 29 colours of the screen's palette are used (tools/palette/screen.hex), so the whole screen's shader leaves a fruit as
it is drawn here.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

Colour = str
Inside = Callable[[float, float], bool]
Tone = Callable[[float, float], float]

# Ramps, darkest first: the edge's colour, then shadow to light.
RED = ["341c27", "a53030", "cf573c", "da863e"]
CRIMSON = ["341c27", "a53030", "a53030", "cf573c"]
ORANGE = ["a53030", "cf573c", "da863e", "de9e41", "e8c170"]
AMBER = ["7a4841", "be772b", "da863e", "de9e41", "e8c170"]
YELLOW = ["be772b", "de9e41", "e8c170", "e7d5b3"]
GOLD = ["7a4841", "be772b", "de9e41", "e8c170", "ebede9"]
GREEN = ["202e37", "468232", "75a743", "a8ca58"]
LEAF = ["202e37", "468232", "75a743"]
LIME = ["468232", "75a743", "a8ca58", "d0da91"]
PALE_GREEN = ["468232", "a8ca58", "d0da91", "ebede9"]
PURPLE = ["402751", "7a367b", "a23e8c", "c65197"]
DUSK = ["090a14", "402751", "7a367b", "a23e8c"]
PINK = ["402751", "7a367b", "a23e8c", "c65197"]
BLUE = ["172038", "253a5e", "3c5e8b", "73bed3"]
BROWN = ["341c27", "7a4841", "ad7757", "c09473"]
TAN = ["7a4841", "ad7757", "c09473", "d7b594"]
CREAM = ["ad7757", "d7b594", "e7d5b3", "ebede9"]
SLATE = ["090a14", "202e37", "394a50", "577277"]
INK = "090a14"
WHITE = "ebede9"
PITH = "e7d5b3"

# The light: from the top left, and a little towards the eye.
LIGHT = (-0.52, -0.62, 0.59)


def hash01(x: int, y: int, salt: int = 0) -> float:
    """A number from 0 to 1 for a pixel, the same every time."""
    h = (x * 374761393 + y * 668265263 + salt * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFFFF) / 4294967296


def ellipse(cx: float, cy: float, rx: float, ry: float, turn: float = 0.0) -> Inside:
    """Inside an ellipse, turned by `turn` radians."""
    c, s = math.cos(turn), math.sin(turn)

    def inside(x: float, y: float) -> bool:
        dx, dy = x - cx, y - cy
        u, v = dx * c + dy * s, -dx * s + dy * c
        return (u / rx) ** 2 + (v / ry) ** 2 <= 1.0

    return inside


def union(*shapes: Inside) -> Inside:
    return lambda x, y: any(s(x, y) for s in shapes)


def minus(a: Inside, b: Inside) -> Inside:
    return lambda x, y: a(x, y) and not b(x, y)


def both(a: Inside, b: Inside) -> Inside:
    return lambda x, y: a(x, y) and b(x, y)


def ball(cx: float, cy: float, rx: float, ry: float, flat: float = 0.0) -> Tone:
    """The tone of a ball lit from the top left: 1 facing the light, 0 turned away. `flat` (0 to 1) evens it out."""

    def tone(x: float, y: float) -> float:
        nx, ny = (x - cx) / rx, (y - cy) / ry
        nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
        lit = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
        return max(0.0, min(1.0, 0.5 + 0.62 * lit)) * (1 - flat) + 0.6 * flat

    return tone


class Picture:
    """A square of pixels, each a colour or clear, with the ramp each was painted from kept beside it for the edge."""

    def __init__(self, size: int):
        self.size = size
        self.colour: list[list[Colour | None]] = [[None] * size for _ in range(size)]
        self.edge: list[list[tuple[Colour, Colour] | None]] = [[None] * size for _ in range(size)]

    def has(self, x: int, y: int) -> bool:
        return 0 <= x < self.size and 0 <= y < self.size and self.colour[y][x] is not None

    def put(self, x: float, y: float, colour: Colour, edge: tuple[Colour, Colour] | None = None) -> None:
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.size and 0 <= y < self.size:
            self.colour[y][x] = colour
            self.edge[y][x] = edge if edge is not None else (colour, colour)

    def part(self, inside: Inside, tone: Tone, ramp: list[Colour], cuts: tuple[float, ...] = (0.54, 0.88), rim: bool | str = False) -> None:
        """
        Paint a shape: `ramp[0]` is its edge, and the tone picks from the rest, a step at each of `cuts`. With `rim`, the shape's own
        edge is drawn at once, on its far side (or its `"left"`), so it shows where a later part lies against it (one grape
        against the next).
        """
        mine: list[tuple[int, int]] = []
        shades = ramp[1:]
        for y in range(self.size):
            for x in range(self.size):
                # A pixel is in the shape when most of it is: its middle and its four quarters are asked.
                hits = sum(inside(x + dx, y + dy) for dx, dy in ((0, 0), (-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3)))
                if hits < 3:
                    continue
                t = tone(float(x), float(y))
                step = sum(t > c for c in cuts)
                self.put(x, y, shades[min(step, len(shades) - 1)], (ramp[0], shades[0]))
                mine.append((x, y))
        if rim:
            held = set(mine)
            for x, y in mine:
                if ((x - 1, y) not in held) if rim == "left" else ((x + 1, y) not in held or (x, y + 1) not in held):
                    self.colour[y][x] = ramp[0]

    def line(self, x0: float, y0: float, x1: float, y1: float, colour: Colour, edge: Colour | None = None) -> None:
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(steps + 1):
            self.put(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps, colour, (edge or colour, edge or colour))

    def curve(self, points: list[tuple[float, float]], colour: Colour, edge: Colour | None = None) -> None:
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            self.line(x0, y0, x1, y1, colour, edge)

    def outline(self) -> None:
        """
        Draw the picture's edge: a pixel with nothing beside it takes its part's darkest colour, or the part's shadow colour
        where it faces the light, so the lit side's edge is soft and the far side's is firm.
        """
        mark: list[tuple[int, int, Colour]] = []
        for y in range(self.size):
            for x in range(self.size):
                if not self.has(x, y):
                    continue
                dark, soft = self.edge[y][x]  # type: ignore[misc]
                open_lit = not self.has(x - 1, y) or not self.has(x, y - 1)
                open_far = not self.has(x + 1, y) or not self.has(x, y + 1)
                if open_far:
                    mark.append((x, y, dark))
                elif open_lit:
                    mark.append((x, y, soft))
        for x, y, colour in mark:
            self.colour[y][x] = colour

    def image(self) -> Image.Image:
        out = Image.new("RGBA", (self.size, self.size), (0, 0, 0, 0))
        for y in range(self.size):
            for x in range(self.size):
                c = self.colour[y][x]
                if c is not None:
                    out.putpixel((x, y), (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), 255))
        return out


# -- parts many fruit share -------------------------------------------------------------------------------------------------------


def leaf(p: Picture, x: float, y: float, length: float, turn: float, ramp: list[Colour] = LEAF) -> None:
    """A leaf from its stalk end at (x, y), `length` long, pointing along `turn` radians; lighter along its upper half."""
    cx, cy = x + math.cos(turn) * length / 2, y + math.sin(turn) * length / 2
    c, s = math.cos(turn), math.sin(turn)
    shape = ellipse(cx, cy, length / 2, max(1.0, length / 4.2), turn)
    p.part(shape, lambda px, py: 0.9 if (-(px - cx) * s + (py - cy) * c) < 0 else 0.4, ramp, (0.6,))


def stem(p: Picture, points: list[tuple[float, float]], colour: Colour = "7a4841", edge: Colour = "341c27") -> None:
    p.curve(points, colour, edge)


def shine(p: Picture, x: float, y: float, colour: Colour = WHITE, long: bool = False) -> None:
    """The glint where the light is: a pixel, or two on a larger fruit."""
    p.put(x, y, colour)
    if long:
        p.put(x + 1, y - 1, colour)


def round_fruit(p: Picture, cx: float, cy: float, rx: float, ry: float, ramp: list[Colour], cuts: tuple[float, ...] = (0.54, 0.88), texture: Callable[[float, float, float], float] | None = None, rim: bool | str = False) -> None:
    """A ball of a fruit, with an optional texture: a function that moves the tone at a pixel."""
    tone = ball(cx, cy, rx, ry)
    p.part(ellipse(cx, cy, rx, ry), (lambda x, y: texture(x, y, tone(x, y))) if texture else tone, ramp, cuts, rim)


def pores(amount: float, depth: float = 0.3, salt: int = 0) -> Callable[[float, float, float], float]:
    """Peel: a pixel here and there a step darker."""
    return lambda x, y, t: t - depth if hash01(int(x), int(y), salt) < amount else t


def cut_face(p: Picture, c: float, r: float, rind: list[Colour], pith: Colour, flesh: list[Colour], spokes: int, twist: float = 0.3) -> None:
    """A citrus cut across: rind, a ring of pith, and segments of flesh with pith between them and at the middle."""
    def colour(x: float, y: float) -> float:
        return 0.0

    p.part(ellipse(c, c, r, r), colour, [rind[0], rind[1]], ())
    for y in range(p.size):
        for x in range(p.size):
            d = math.hypot(x - c, y - c)
            if d > r - 1.2:
                continue
            if d > r - 2.2 or d < 1.0:
                p.put(x, y, pith, (rind[0], rind[1]))
                continue
            angle = (math.atan2(y - c, x - c) + twist) % (2 * math.pi)
            within = (angle / (2 * math.pi) * spokes) % 1.0
            # The pith between two segments is a pixel wide whatever the distance from the middle.
            if min(within, 1 - within) * (2 * math.pi / spokes) * d < 0.55:
                p.put(x, y, pith, (rind[0], rind[1]))
            else:
                # Each segment is lighter towards the light and has a glint or two of juice.
                lit = (x - c) * LIGHT[0] + (y - c) * LIGHT[1] > 0
                juicy = hash01(x, y, 3) > 0.86
                p.put(x, y, flesh[2] if juicy else flesh[1] if lit else flesh[0], (rind[0], rind[1]))


# -- the fruit --------------------------------------------------------------------------------------------------------------------


def apple_shape(p: Picture, ramp: list[Colour]) -> None:
    # Two cheeks side by side make the dip at the top and the narrower base.
    shape = union(ellipse(5.6, 8.6, 4.2, 5.4, -0.12), ellipse(9.6, 8.6, 4.2, 5.4, 0.12), ellipse(7.6, 10.2, 4.6, 4.2))
    p.part(shape, ball(7.6, 9.0, 6.4, 6.0), ramp, (0.5, 0.97))
    p.put(7, 5, ramp[1])
    p.put(8, 5, ramp[1])
    stem(p, [(8, 5), (8, 3), (9, 1.6)])
    leaf(p, 9.5, 3.2, 4.2, -0.35)


def apple(p: Picture) -> None:
    apple_shape(p, RED)
    shine(p, 4, 7, PITH, long=True)


def goldenapple(p: Picture) -> None:
    apple_shape(p, GOLD)
    shine(p, 4, 7, WHITE, long=True)
    # It glitters: a spark off its shoulder.
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0), (0, 0)):
        p.put(12 + dx, 6 + dy, WHITE if (dx, dy) == (0, 0) else "e8c170")


def cherry(p: Picture) -> None:
    stem(p, [(4.5, 8), (5.5, 5), (8.5, 2)], "75a743", "468232")
    stem(p, [(11, 8.5), (10.5, 5), (8.5, 2)], "75a743", "468232")
    leaf(p, 8.5, 2.2, 5.0, 0.25)
    round_fruit(p, 4.2, 11.0, 3.8, 3.8, RED, (0.5, 0.97), rim=True)
    round_fruit(p, 11.4, 11.4, 3.8, 3.8, RED, (0.5, 0.97), rim=True)
    shine(p, 3, 9, PITH)
    shine(p, 10, 10, PITH)


def blueberry(p: Picture) -> None:
    for cx, cy in ((4.6, 5.2), (10.8, 6.0), (7.4, 11.0)):
        round_fruit(p, cx, cy, 4.0, 4.0, BLUE, (0.6, 1.01), rim=True)
        # The crown where the flower was: a dark star with a pale point beside it.
        p.put(cx, cy - 1, BLUE[0])
        p.put(cx + 1, cy - 1, BLUE[0])
        p.put(cx - 2, cy - 2, BLUE[3])


def chili(p: Picture) -> None:
    # A horn: thick at the stalk, bending down to a point.
    def spine(t: float) -> tuple[float, float]:
        return 3.4 + 9.2 * t, 4.6 + 8.6 * t**1.7

    def inside(x: float, y: float) -> bool:
        return any(math.hypot(x - spine(i / 40)[0], y - spine(i / 40)[1]) <= 3.1 * (1 - i / 40) ** 0.6 + 0.4 for i in range(41))

    p.part(inside, lambda x, y: 0.8 if y - (4.6 + 8.6 * max(0.0, (x - 3.4) / 9.2) ** 1.7) < -0.4 else 0.25, RED, (0.5,))
    stem(p, [(3.6, 3.6), (2.6, 2.2), (3.4, 1.0)], "468232", "202e37")
    p.put(4, 3, "75a743")
    p.put(5, 3, "468232")
    shine(p, 5, 5, PITH)


def lemon(p: Picture) -> None:
    turn = -0.38
    c, s = math.cos(turn), math.sin(turn)
    body = ellipse(7.6, 8.0, 6.0, 4.5, turn)
    # A nipple at each end.
    tips = union(ellipse(7.6 + c * 6.4, 8.0 + s * 6.4, 1.5, 1.3, turn), ellipse(7.6 - c * 6.4, 8.0 - s * 6.4, 1.3, 1.2, turn))
    p.part(union(body, tips), pores_tone(ball(7.6, 8.0, 6.6, 5.2), 0.08, 0.2), YELLOW, (0.5, 0.9))
    shine(p, 5, 6, WHITE, long=True)


def pores_tone(tone: Tone, amount: float, depth: float = 0.3, salt: int = 0) -> Tone:
    return lambda x, y: tone(x, y) - (depth if hash01(int(x), int(y), salt) < amount else 0.0)


def prune(p: Picture) -> None:
    tone = ball(7.6, 8.2, 5.4, 6.2)

    def wrinkled(x: float, y: float) -> float:
        # Folds that run down it, bending round its sides.
        fold = math.sin((x - 7.6) * 2.1 + math.sin(y * 0.9) * 1.3)
        return tone(x, y) - (0.34 if fold > 0.55 else 0.0)

    p.part(ellipse(7.6, 8.2, 5.2, 6.1, 0.1), wrinkled, DUSK, (0.3, 0.66))
    stem(p, [(8, 2.2), (9, 0.8)])


def seed(p: Picture) -> None:
    # A pip: round below, drawn to a point above, a pale line down its lit side.
    def inside(x: float, y: float) -> bool:
        dy = y - 9.0
        half = 3.8 * (1 - max(0.0, -dy / 6.4) ** 1.8) if dy < 0 else 3.8 * math.sqrt(max(0.0, 1 - (dy / 4.4) ** 2))
        return -6.4 <= dy <= 4.4 and abs(x - 7.6) <= half

    p.part(inside, ball(7.6, 8.4, 4.4, 6.6), BROWN)
    p.put(6, 7, "c09473")
    p.put(6, 8, "c09473")
    p.put(6, 9, "c09473")


def pumpkinseed(p: Picture) -> None:
    turn = 0.5
    c, s = math.cos(turn), math.sin(turn)

    def inside(x: float, y: float) -> bool:
        dx, dy = x - 7.6, y - 8.0
        u, v = dx * c + dy * s, -dx * s + dy * c
        half = 3.4 * (1 - max(0.0, -v / 6.0) ** 2.0) if v < 0 else 3.4 * math.sqrt(max(0.0, 1 - (v / 4.6) ** 2))
        return -6.0 <= v <= 4.6 and abs(u) <= half

    p.part(inside, ball(7.6, 8.0, 5.0, 6.4), CREAM, (0.3, 0.7))
    # The rim a seed has, a pixel in from its edge on the far side.
    p.put(10, 10, "d7b594")
    p.put(9, 11, "d7b594")


def gourd(p: Picture) -> None:
    shape = union(ellipse(7.6, 10.4, 5.0, 4.8), ellipse(7.6, 5.6, 3.0, 3.4))
    tone = ball(7.6, 8.6, 5.6, 7.4)
    p.part(shape, lambda x, y: tone(x, y) + (0.16 if int(x) % 3 == 1 else 0.0), LIME)
    stem(p, [(7.6, 2.6), (8.4, 1.0)], "468232", "202e37")
    shine(p, 5, 9, WHITE)


def fruitfly(p: Picture) -> None:
    # Wings first, out to each side; then the body over them.
    p.part(ellipse(4.6, 7.2, 3.6, 2.2, 0.5), lambda x, y: 0.9 if y < 7.4 else 0.3, ["577277", "73bed3", WHITE], (0.5,))
    p.part(ellipse(11.0, 7.2, 3.6, 2.2, -0.5), lambda x, y: 0.9 if y < 7.4 else 0.3, ["577277", "73bed3", WHITE], (0.5,))
    p.part(ellipse(7.8, 10.2, 2.6, 3.2), ball(7.8, 10.2, 2.8, 3.4), SLATE)
    p.part(ellipse(7.8, 6.6, 2.2, 1.8), ball(7.8, 6.6, 2.4, 2.0), SLATE)
    p.put(6, 6, "a53030")
    p.put(9, 6, "a53030")
    p.put(6, 7, "cf573c")
    p.put(9, 7, "cf573c")


def raspberry(p: Picture) -> None:
    # A cone of beads: each bead lit on its own, the whole lit as one.
    def inside(x: float, y: float) -> bool:
        dy = y - 4.4
        return 0 <= dy <= 10.4 and abs(x - 7.6) <= 5.4 * math.sqrt(max(0.0, 1 - ((dy - 4.2) / 6.4) ** 2)) * (1.0 if dy < 4.2 else 1 - 0.25 * ((dy - 4.2) / 6.2))

    whole = ball(7.6, 8.6, 5.6, 6.4)

    def beads(x: float, y: float) -> float:
        row = int(y // 3)
        bx = (x + (1.5 if row % 2 else 0.0)) % 3
        by = y % 3
        return whole(x, y) + (0.22 if (bx < 1 and by < 1) else -0.2 if (bx >= 2 or by >= 2) else 0.0)

    p.part(inside, beads, ["341c27", "a53030", "cf573c", "c65197"], (0.5, 0.92))
    leaf(p, 7.6, 3.6, 4.0, math.pi * 0.92)
    leaf(p, 7.6, 3.6, 4.0, math.pi * 0.08)
    stem(p, [(7.6, 3.4), (7.6, 1.6)], "468232", "202e37")


def olive(p: Picture) -> None:
    round_fruit(p, 7.6, 8.2, 4.6, 5.8, GREEN)
    # Stuffed: the pimento shows at its end.
    p.put(8, 3, "a53030")
    p.put(9, 3, "a53030")
    p.put(8, 4, "cf573c")
    p.put(9, 4, "a53030")
    shine(p, 5, 6, "d0da91")
    p.put(5, 7, "d0da91")


def kumquat(p: Picture) -> None:
    round_fruit(p, 7.6, 8.8, 4.4, 5.4, AMBER, (0.3, 0.55, 0.8), pores(0.08))
    p.put(8, 3, "468232")
    leaf(p, 8.2, 3.2, 4.0, -0.5)
    shine(p, 6, 6, PITH)


def sprig(p: Picture) -> None:
    stem(p, [(3, 13), (7, 8), (12, 3)])
    stem(p, [(7, 8), (11, 9.5)])
    leaf(p, 5, 10.6, 5.0, math.pi * 1.05)
    leaf(p, 9.4, 5.4, 4.6, math.pi * 1.2)
    leaf(p, 12, 3, 3.6, -0.2)
    round_fruit(p, 11.4, 11.2, 2.4, 2.4, RED)
    round_fruit(p, 7.6, 12.6, 2.2, 2.2, RED)
    shine(p, 11, 10, PITH)


def cranberry(p: Picture) -> None:
    round_fruit(p, 7.6, 8.2, 5.0, 5.0, ["341c27", "341c27", "a53030", "cf573c"], (0.46, 0.94))
    p.put(8, 5, "341c27")
    shine(p, 5, 6, PITH)


def grape(p: Picture) -> None:
    stem(p, [(10, 4.4), (10, 1.4), (12.4, 0.8)])
    leaf(p, 10, 2.4, 5.4, math.pi * 0.95)
    # A bunch: rows of grapes, fewer in each, the lower ones drawn first so the upper ones lie over them.
    rows = [(16.0, [9.6]), (12.0, [7.0, 12.2]), (7.6, [4.6, 9.6, 14.6])]
    for cy, xs in rows:
        for cx in xs:
            round_fruit(p, cx, cy, 3.4, 3.4, PURPLE, (0.5, 0.96), rim=True)
            p.put(cx - 1, cy - 1, "c65197")


def banana(p: Picture) -> None:
    # A crescent: what lies between two circles, cut off at each end.
    def inside(x: float, y: float) -> bool:
        d = math.hypot(x - 11.6, y - 2.0)
        angle = math.atan2(y - 2.0, x - 11.6)
        if not 0.5 < angle < 2.75:
            return False
        along = (angle - 0.5) / 2.25
        thick = 3.2 * math.sin(along * math.pi) ** 0.4
        return abs(d - 10.6) <= thick

    def tone(x: float, y: float) -> float:
        d = math.hypot(x - 11.6, y - 2.0)
        return 0.95 if d < 9.4 else 0.7 if d < 12.0 else 0.2

    p.part(inside, tone, YELLOW, (0.34, 0.7))
    # The stalk and the tip are brown.
    for x, y in ((1, 5), (2, 6), (2, 5)):
        p.put(x, y, "7a4841", ("341c27", "341c27"))
    p.put(19, 8, "7a4841", ("341c27", "341c27"))
    p.put(19, 7, "7a4841", ("341c27", "341c27"))


def fig(p: Picture) -> None:
    # A drop: a ball with a neck drawn up out of it.
    def inside(x: float, y: float) -> bool:
        dy = y - 12.2
        if dy >= 0:
            return (x - 9.6) ** 2 / 6.4**2 + dy**2 / 5.4**2 <= 1
        return dy >= -9.6 and abs(x - 9.6) <= 6.4 * (1 - (-dy / 9.6) ** 1.5) + 0.8

    tone = ball(9.6, 11.0, 6.8, 8.6)
    p.part(inside, lambda x, y: tone(x, y) + (0.2 if int(x + (y - 12) * (x - 9.6) * 0.03) % 4 == 1 else 0.0), ["090a14", "402751", "7a367b", "a23e8c"], (0.52, 0.9))
    stem(p, [(9.6, 2.6), (9.6, 0.8)], "468232", "202e37")
    p.put(9, 3, "75a743")
    p.put(10, 3, "468232")
    shine(p, 6, 10, "c65197")


def kiwi(p: Picture) -> None:
    c, r = 9.6, 8.4
    p.part(ellipse(c, c, r, r), lambda x, y: 0.0, ["341c27", "7a4841"], ())
    for y in range(20):
        for x in range(20):
            d = math.hypot(x - c, y - c)
            if d > r - 1.3:
                continue
            angle = math.atan2(y - c, x - c)
            if d < 2.3:
                p.put(x, y, PITH if d > 1.2 else WHITE, ("341c27", "7a4841"))
            elif 2.8 < d < 4.9 and int((angle + math.pi) / (2 * math.pi) * 14 + 0.5) % 2 == 0:
                p.put(x, y, INK, ("341c27", "7a4841"))
            else:
                # The flesh runs out from the core in rays, lighter and darker.
                ray = int((angle + math.pi) / (2 * math.pi) * 28) % 2
                p.put(x, y, "a8ca58" if ray == 0 and d < r - 2.4 else "75a743", ("341c27", "7a4841"))


def lime(p: Picture) -> None:
    cut_face(p, 9.6, 8.6, ["202e37", "468232"], "d0da91", ["75a743", "a8ca58", "d0da91"], 8)


def grapefruit(p: Picture) -> None:
    cut_face(p, 11.6, 10.6, ["be772b", "e8c170"], PITH, ["a53030", "cf573c", "da863e"], 10, 0.15)


def peach(p: Picture) -> None:
    tone = ball(9.6, 10.6, 7.6, 7.2)
    # Yellow where the light is and red in the blush, low and to the right.
    p.part(ellipse(9.6, 10.6, 7.4, 7.0), lambda x, y: tone(x, y) - (0.1 if x + y > 22 else 0.0), ["a53030", "cf573c", "da863e", "de9e41", "e8c170"], (0.28, 0.5, 0.74))
    # The cleft: a line down from the stalk, curving.
    for i in range(9):
        p.put(10.2 + math.sin(i * 0.36) * 1.6, 4.4 + i, "cf573c")
    stem(p, [(9.6, 4.0), (9.6, 2.4)])
    leaf(p, 10.0, 3.4, 5.6, -0.3)
    shine(p, 6, 8, PITH, long=True)


def pitaya(p: Picture) -> None:
    # A dragon fruit cut along its length: white flesh full of seeds inside a pink rind.
    rind = ellipse(9.6, 10.4, 7.2, 8.4)
    p.part(rind, lambda x, y: 0.5, ["7a367b", "c65197"], ())
    for y in range(20):
        for x in range(20):
            if ellipse(9.6, 10.4, 5.6, 6.8)(x, y):
                p.put(x, y, INK if hash01(x, y, 9) < 0.2 else PITH if (x + y) % 5 == 0 else WHITE, ("7a367b", "c65197"))
    # The scales at its crown.
    leaf(p, 7.6, 3.6, 4.4, math.pi * 1.25, ["202e37", "75a743", "a8ca58"])
    leaf(p, 11.6, 3.6, 4.4, -math.pi * 0.25, ["202e37", "75a743", "a8ca58"])


def pomegranate(p: Picture) -> None:
    # The crown: three points on top.
    for x in range(7, 13):
        for y in range(2, 6):
            if not (y == 2 and x in (8, 10, 11)):
                p.put(x, y, "a23e8c" if x < 10 else "7a367b", ("402751", "7a367b"))
    round_fruit(p, 9.6, 11.6, 7.4, 6.8, PINK, (0.5, 0.9))
    shine(p, 6, 8, WHITE, long=True)


def slice_(p: Picture) -> None:
    # A wedge of watermelon, point up: red flesh, a line of white, the green rind along its curved foot.
    def inside(x: float, y: float) -> bool:
        dy = y - 2.6
        return 0 <= dy and math.hypot(x - 9.6, dy) <= 14.6 and abs(x - 9.6) <= dy * 0.72 + 0.6

    def paint(x: float, y: float) -> float:
        return 0.0

    p.part(inside, paint, ["a53030", "cf573c"], ())
    for y in range(20):
        for x in range(20):
            if not p.has(x, y):
                continue
            d = math.hypot(x - 9.6, y - 2.6)
            edge = ("202e37", "468232") if d > 12.0 else ("a53030", "cf573c")
            if d > 13.3:
                p.put(x, y, "468232", edge)
            elif d > 12.2:
                p.put(x, y, "a8ca58", edge)
            elif d > 11.2:
                p.put(x, y, PITH, edge)
            elif x < 9.6 - (y - 2.6) * 0.3:
                p.put(x, y, "da863e" if (x + y) % 2 == 0 and y < 9 else "cf573c", edge)
    for x, y in ((9, 6), (7, 9), (11, 9), (9, 11), (6, 12), (12, 12)):
        p.put(x, y, INK)


def pear_shape(cx: float, belly_y: float, belly: float, neck_y: float, neck: float) -> Inside:
    """A pear: a belly, a narrower head, and the waist between them."""

    def inside(x: float, y: float) -> bool:
        if (x - cx) ** 2 + (y - belly_y) ** 2 <= belly**2 or (x - cx) ** 2 + (y - neck_y) ** 2 <= neck**2:
            return True
        if neck_y <= y <= belly_y:
            along = (y - neck_y) / (belly_y - neck_y)
            return abs(x - cx) <= neck + (belly - neck) * along**1.6 - 0.2
        return False

    return inside


def snowpear(p: Picture) -> None:
    p.part(pear_shape(9.6, 12.6, 6.2, 6.4, 3.4), pores_tone(ball(9.6, 10.6, 6.8, 9.4), 0.07, 0.25), CREAM, (0.3, 0.64))
    stem(p, [(9.6, 3.4), (10.4, 1.0)])
    leaf(p, 10.4, 2.4, 5.0, 0.2)
    shine(p, 6, 10, WHITE, long=True)


def quince(p: Picture) -> None:
    # Lumpier than a pear and wider at the shoulder, a dark eye at its foot.
    shape = union(pear_shape(9.6, 12.2, 6.6, 6.8, 4.6), ellipse(6.6, 9.4, 3.2, 3.6), ellipse(12.8, 9.8, 3.0, 3.4))
    p.part(shape, pores_tone(ball(9.6, 10.6, 7.4, 8.8), 0.12, 0.22, 5), ["7a4841", "be772b", "de9e41", "e8c170"], (0.3, 0.62))
    stem(p, [(9.6, 3.0), (9.0, 1.2)])
    leaf(p, 9.4, 2.6, 4.6, math.pi * 1.1)
    p.put(10, 18, "341c27")
    shine(p, 6, 8, PITH, long=True)


def medlar(p: Picture) -> None:
    round_fruit(p, 9.6, 10.8, 7.0, 6.8, BROWN, (0.34, 0.66), pores(0.1, 0.3, 2))
    # The open end: a dark hollow with the points of what was the flower round it.
    p.part(ellipse(9.6, 6.0, 3.2, 1.6), lambda x, y: 0.0, ["341c27", "341c27"], ())
    for x in (6, 8, 11, 13):
        p.put(x, 4, "7a4841", ("341c27", "341c27"))
    shine(p, 5, 9, "d7b594")


def plum(p: Picture) -> None:
    tone = ball(9.6, 10.8, 7.0, 7.4)
    # The bloom on a plum's skin: a cool patch where the light is.
    p.part(ellipse(9.6, 10.8, 6.8, 7.2), tone, ["090a14", "402751", "7a367b", "3c5e8b"], (0.5, 0.98))
    for i in range(8):
        p.put(10.6 + math.sin(i * 0.4) * 1.2, 4.6 + i, "402751")
    stem(p, [(9.6, 3.8), (10.6, 1.6)])
    leaf(p, 10.4, 2.8, 4.6, -0.2)
    shine(p, 6, 8, "73bed3")


def persimmon(p: Picture) -> None:
    round_fruit(p, 9.6, 11.4, 8.2, 6.6, ORANGE, (0.26, 0.5, 0.76))
    # The calyx: four leaves lying flat on its top.
    for a in (math.pi * 1.02, -0.06, math.pi * 1.3, -0.9):
        leaf(p, 9.6, 5.6, 5.4, a)
    p.put(9, 5, "7a4841")
    p.put(10, 5, "7a4841")
    shine(p, 5, 10, PITH, long=True)


def orange(p: Picture) -> None:
    round_fruit(p, 11.6, 11.8, 10.0, 10.0, AMBER, (0.28, 0.52, 0.8), pores(0.07, 0.3, 1))
    # Where the stalk was.
    p.put(12, 3, "468232")
    p.put(13, 3, "202e37")
    p.put(12, 4, "be772b")
    shine(p, 7, 7, PITH, long=True)
    p.put(6, 9, PITH)


def coconut(p: Picture) -> None:
    tone = ball(11.6, 12.0, 10.0, 10.0)

    def husk(x: float, y: float) -> float:
        # Fibres: short strokes that run round it, each a step darker or lighter.
        along = math.atan2(y - 12.0, x - 11.6) * 5 + math.hypot(x - 11.6, y - 12.0) * 0.9
        return tone(x, y) + (0.24 if math.sin(along + hash01(int(x) // 2, int(y) // 2) * 4) > 0.5 else -0.1)

    p.part(ellipse(11.6, 12.0, 9.8, 9.8), husk, BROWN, (0.36, 0.7))
    # The three eyes.
    for x, y in ((8, 7), (12, 6), (10, 10)):
        p.put(x, y, "341c27")
        p.put(x + 1, y, "341c27")
        p.put(x, y + 1, "341c27")
        p.put(x + 1, y + 1, "7a4841")


def dragonfruit(p: Picture) -> None:
    round_fruit(p, 11.6, 12.6, 8.2, 9.4, PINK, (0.3, 0.62))
    # Scales: flaps with green tips, standing off it in rows.
    for i, (x, y, a) in enumerate(((5.0, 9.0, 3.9), (18.2, 9.0, -0.75), (4.4, 15.0, 3.5), (18.8, 15.0, -0.35), (9.0, 4.8, 4.2), (14.2, 4.8, -1.05), (11.6, 3.6, -1.57))):
        leaf(p, x, y, 5.2, a, ["202e37", "75a743", "a8ca58"])
    for x, y in ((8, 10), (14, 9), (10, 15), (15, 15), (12, 19), (7, 16)):
        p.put(x, y, "a8ca58")
        p.put(x, y + 1, "75a743")
        p.put(x - 1, y + 1, "7a367b")
        p.put(x + 1, y + 1, "7a367b")
    shine(p, 8, 8, WHITE)


def durian(p: Picture) -> None:
    tone = ball(11.6, 13.0, 9.6, 9.4)

    def spiked_edge(x: float, y: float) -> bool:
        d = math.hypot((x - 11.6) / 9.4, (y - 13.0) / 9.2)
        angle = math.atan2(y - 13.0, x - 11.6)
        # The outline is teeth: the radius rises and falls round it.
        return d <= 0.9 + 0.12 * abs(math.sin(angle * 8))

    def thorns(x: float, y: float) -> float:
        # Each thorn is a little pyramid, lit on its upper left and dark on its lower right.
        cell_x, cell_y = int(x + (2 if int(y) // 4 % 2 else 0)) % 4, int(y) % 4
        return tone(x, y) + (0.3 if (cell_x, cell_y) in ((1, 1), (1, 0), (0, 1)) else -0.28 if cell_x == 3 or cell_y == 3 else 0.0)

    p.part(spiked_edge, thorns, ["202e37", "468232", "75a743", "a8ca58", "d0da91"], (0.3, 0.56, 0.86))
    stem(p, [(11.6, 4.2), (11.6, 2.0)], "7a4841", "341c27")
    p.put(12, 2, "ad7757")
    p.put(13, 3, "7a4841")


def honeydew(p: Picture) -> None:
    tone = ball(11.6, 12.0, 10.2, 10.0)
    # Smooth and pale, with the faint ribs a honeydew has running from end to end.
    def ribbed(x: float, y: float) -> float:
        nx = (x - 11.6) / 10.2
        ny = (y - 12.0) / 10.0
        lon = math.asin(max(-1.0, min(1.0, nx / math.sqrt(max(0.05, 1 - ny * ny)))))
        return tone(x, y) - (0.14 if abs(math.sin(lon * 4.5)) < 0.16 else 0.0)

    p.part(ellipse(11.6, 12.0, 10.0, 9.8), ribbed, ["468232", "75a743", "a8ca58", "d0da91", "ebede9"], (0.3, 0.56, 0.99))
    p.put(12, 2, "7a4841")
    p.put(11, 2, "ad7757")
    shine(p, 7, 7, WHITE, long=True)


def melon(p: Picture) -> None:
    tone = ball(13.6, 14.0, 12.2, 12.0)

    def netted(x: float, y: float) -> float:
        # A cantaloupe's net: two sets of lines crossing, bent as they go round it.
        nx, ny = (x - 13.6) / 12.2, (y - 14.0) / 12.0
        bulge = 1 + 0.5 * (nx * nx + ny * ny)
        a = (x + y * 0.6) * bulge
        b = (x - y * 0.8) * bulge
        net = (int(a) % 5 == 0) or (int(b) % 6 == 0)
        return tone(x, y) * 0.62 + (0.4 if net else 0.12)

    p.part(ellipse(13.6, 14.0, 12.0, 11.8), netted, ["202e37", "468232", "75a743", "a8ca58", "d0da91"], (0.4, 0.62, 0.84))
    p.put(14, 2, "7a4841")
    p.put(13, 2, "7a4841")
    p.put(14, 3, "ad7757")


def watermelon(p: Picture) -> None:
    tone = ball(15.6, 16.0, 14.2, 13.6)

    def striped(x: float, y: float) -> float:
        nx, ny = (x - 15.6) / 14.2, (y - 16.0) / 13.6
        lon = math.asin(max(-1.0, min(1.0, nx / math.sqrt(max(0.05, 1 - ny * ny)))))
        # Dark stripes from end to end, their edges ragged.
        wobble = math.sin(y * 0.9 + int(lon * 4) * 2.0) * 0.18 + (hash01(int(x), int(y), 4) - 0.5) * 0.3
        dark = math.sin(lon * 6.2 + wobble) > 0.25
        return tone(x, y) * 0.5 + (0.0 if dark else 0.5)

    p.part(ellipse(15.6, 16.0, 14.0, 13.4), striped, ["202e37", "468232", "468232", "75a743", "a8ca58"], (0.3, 0.52, 0.86))
    p.put(16, 2, "7a4841")
    p.put(15, 2, "ad7757")
    shine(p, 9, 8, "d0da91", long=True)
    p.put(8, 10, "d0da91")


def pumpkin_shape(p: Picture, size: int, ribs: int) -> None:
    c = (size - 1) / 2 + 0.1
    rx, ry = size * 0.46, size * 0.38
    cy = c + size * 0.06
    # Ribs: ellipses side by side, the middle one first and the outer ones over it, each lit as a ball of its own.
    order = sorted(range(ribs), key=lambda i: abs(i - (ribs - 1) / 2))
    for i in order:
        off = (i - (ribs - 1) / 2) / ((ribs - 1) / 2)
        rib_x = c + off * rx * 0.78
        rib_rx = rx * (0.36 if ribs > 5 else 0.44) * (1 - 0.16 * abs(off))
        rib_ry = ry * (1 - 0.12 * off * off)
        whole = ball(c, cy, rx, ry)
        own = ball(rib_x, cy, rib_rx, rib_ry)
        # Each outer rib's inner edge is drawn, so the crease between two shows.
        p.part(ellipse(rib_x, cy, rib_rx, rib_ry), lambda x, y, whole=whole, own=own: whole(x, y) * 0.65 + own(x, y) * 0.35, ORANGE, (0.42, 0.7, 0.93), rim=False if off == 0 else True if off < 0 else "left")
    # The stalk: thick, ridged, leaning.
    top = cy - ry
    width = max(2, size // 9)
    for i in range(int(size * 0.14) + 1):
        for w in range(width):
            p.put(c - width / 2 + w + i * 0.35, top - i + 1, "75a743" if w == 0 else "468232", ("202e37", "468232"))
    p.put(c - 3, top + 2, "468232", ("202e37", "468232"))
    p.put(c + 3, top + 2, "468232", ("202e37", "468232"))
    shine(p, c - rx * 0.5, cy - ry * 0.45, PITH, long=True)
    p.put(c - rx * 0.5 - 1, cy - ry * 0.45 + 2, PITH)


def pumpkin(p: Picture) -> None:
    pumpkin_shape(p, 36, 5)


def giantpumpkin(p: Picture) -> None:
    pumpkin_shape(p, 48, 7)


FRUIT: dict[str, Callable[[Picture], None]] = {
    "cherry": cherry,
    "apple": apple,
    "blueberry": blueberry,
    "chili": chili,
    "lemon": lemon,
    "prune": prune,
    "seed": seed,
    "gourd": gourd,
    "fruitfly": fruitfly,
    "pumpkinseed": pumpkinseed,
    "goldenapple": goldenapple,
    "raspberry": raspberry,
    "olive": olive,
    "kumquat": kumquat,
    "sprig": sprig,
    "cranberry": cranberry,
    "grape": grape,
    "banana": banana,
    "fig": fig,
    "kiwi": kiwi,
    "lime": lime,
    "peach": peach,
    "pitaya": pitaya,
    "pomegranate": pomegranate,
    "slice": slice_,
    "snowpear": snowpear,
    "quince": quince,
    "medlar": medlar,
    "plum": plum,
    "persimmon": persimmon,
    "orange": orange,
    "coconut": coconut,
    "dragonfruit": dragonfruit,
    "durian": durian,
    "honeydew": honeydew,
    "grapefruit": grapefruit,
    "melon": melon,
    "watermelon": watermelon,
    "pumpkin": pumpkin,
    "giantpumpkin": giantpumpkin,
}


def draw(kind: str, size: int) -> Image.Image:
    """The picture of a fruit, `size` pixels square: every pixel solid or clear, in the screen's colours."""
    picture = Picture(size)
    FRUIT[kind](picture)
    picture.outline()
    return picture.image()


def sheet(kinds: list[str], sizes: dict[str, int], scale: int = 8) -> Image.Image:
    """Every fruit on one picture, largest last, on the dark of the game's wall."""
    cell = 52
    across = 10
    rows = (len(kinds) + across - 1) // across
    out = Image.new("RGBA", (across * cell * scale, rows * cell * scale), (0x17, 0x20, 0x38, 255))
    for i, kind in enumerate(kinds):
        picture = draw(kind, sizes[kind])
        big = picture.resize((picture.width * scale, picture.height * scale), Image.NEAREST)
        out.paste(big, ((i % across) * cell * scale + (cell * scale - big.width) // 2, (i // across) * cell * scale + (cell * scale - big.height) // 2), big)
    return out


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from importlib import import_module

    sizes = import_module("make-assets").FRUIT_SIZES
    wanted = [k for k in sys.argv[1:] if k in FRUIT] or sorted(FRUIT, key=lambda k: (sizes[k], k))
    target = ROOT / "tools" / "shots" / "fruit.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    sheet(wanted, sizes).save(target)
    print(f"wrote {target.relative_to(ROOT)}: {len(wanted)} fruit")
