"""Builds a New York apartment on the seventh floor: walls, doors, windows, the city outside and most of the furniture.

Run with the bpy package: python tools/art/make_house.py
Coordinates are Unity's: x right, y up, z forward, in metres. Furniture fronts face -z unless noted.
Collision boxes are written next to the models, in Assets/Scruffed/Data, so that the art and the physics cannot drift apart.

    z  3.5 +---------------------------------------------+
           |  living room            |  open kitchen     |
      -3.5 +----------   ------------------   -----------+
           |  hall                                       |
      -5.1 +-----------+-----------+----------+----------+
           |  bedroom  |  cat room |  study   | bathroom |
      -9.4 +-----------+-----------+----------+----------+
         x -6.5      -2.5         1.2        4.4        6.5
"""
import math
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector, noise

from make_models import OUT, TILE, Model, curve, leaf, rnd, rot, vessel

DATA = OUT.parent / "Data"
TILE.update({"Linen": 0.2, "Duvet": 0.24, "Sisal": 0.12, "Rope": 0.05, "Towel": 0.12, "BathTile": 1.2, "BathFloor": 1.6, "PlayMat": 0.5,
             "ArmchairFabric": 0.2, "FeltPink": 0.1, "FeltTeal": 0.1, "FeltYellow": 0.1, "Wicker": 0.1, "Brick": 0.9, "HexFloor": 0.75, "FacadeRed": 9, "FacadeTan": 9, "FacadeGlass": 9, "Leather": 0.7, "Plaid": 0.6, "WallBath": 1.6, "WallCat": 1.6, "WallBed": 1.6, "WallStudy": 1.6})
solids, walls = [], []


class Piece(Model):
    """A model that also knows its collision boxes."""

    def solid(self, center, size):
        solids.append((self.name, center, size))

    def block(self, center, size, mat, bevel=0.004, segments=2, grain=0):
        """A visible box that is also solid."""
        self.box(center, size, mat, bevel, segments, grain)
        self.solid(center, size)

    def legs(self, xs, zs, height, mat, r=(0.012, 0.019), splay=1.06):
        for x in xs:
            for z in zs:
                self.tube([(x * splay, 0, z * splay), (x, height, z)], list(r), mat, 16)


# ---------- The building ----------

HEIGHT = 3.0
# axis the wall runs along, its fixed coordinate, start, end, thickness, openings as (from, to, bottom, top, kind)
PLAN = [
    ("x", 3.6, -6.7, 6.7, .2, [(-5.4, -3.6, .8, 2.6, "loft"), (-1.65, .15, .8, 2.6, "loft")]),
    ("x", -9.5, -6.7, 6.7, .2, [(-5.3, -3.5, .9, 2.4, "sash"), (-1.4, .2, .8, 2.4, "sash"), (2.0, 3.6, .95, 2.4, "sash")]),
    ("z", -6.6, -9.4, 3.5, .2, []),
    ("z", 6.6, -9.4, 3.5, .2, [(-7.9, -7.1, 1.5, 2.3, "sash"), (-1.6, 1.4, .5, 2.65, "loft")]),
    ("x", -3.56, -6.5, 6.5, .12, [(-1.7, 1.7, 0, 2.4, "arch"), (3.9, 5.1, 0, 2.4, "arch")]),
    ("x", -5.06, -6.5, 6.5, .12, [(-3.75, -2.85, 0, 2.08, "door"), (-.1, .8, 0, 2.08, "door"), (3.2, 4.1, 0, 2.08, "door"), (4.75, 5.6, 0, 2.08, "door")]),
    ("z", -2.54, -9.4, -5.12, .12, [(-8.6, -8.14, 0, .48, "flap")]),
    ("z", 1.18, -9.4, -5.12, .12, [(-7.32, -6.86, 0, .48, "flap")]),
    ("z", 4.4, -9.4, -5.12, .12, [(-6.72, -6.26, 0, .48, "flap")]),
]
# Wall finishes: x range, z range, material, which walls ("x", "z" or both), from, to
LIVING, HALL, BATH = ((-6.5, 6.5), (-3.5, 3.5)), ((-6.5, 6.5), (-5.0, -3.62)), ((4.46, 6.5), (-9.4, -5.12))
FINISHES = [
    (*LIVING, "Brick", "z", 0, HEIGHT),
    (*HALL, "WhitePaint", "xz", 0, .95),
    ((-6.5, -2.6), (-9.4, -5.12), "WallBed", "xz", 0, HEIGHT),
    ((-2.48, 1.12), (-9.4, -5.12), "WallCat", "xz", 0, HEIGHT),
    ((1.24, 4.34), (-9.4, -5.12), "WallStudy", "xz", 0, HEIGHT),
    (*BATH, "Tiles", "xz", 0, 1.3),
    (*BATH, "WallBath", "xz", 1.3, HEIGHT),
]


def house():
    m, panes = Piece("House"), Piece("WindowPanes")
    m.box((0, -.05, .0), (13.2, .1, 7.12), "FloorOak", 0)
    m.box((0, -.05, -4.31), (13.2, .1, 1.5), "FloorOak", 0)
    for (x0, x1), mat in (((-6.5, -2.54), "FloorOak"), ((-2.54, 1.18), "PlayMat"), ((1.18, 4.4), "FloorOak"), ((4.4, 6.5), "HexFloor")):
        m.box(((x0 + x1) / 2, -.05, -7.23), (x1 - x0, .1, 4.34), mat, 0)
    m.box((0, HEIGHT + .05, -2.95), (13.4, .1, 13.1), "Ceiling", 0)

    for axis, at, start, end, thick, holes in PLAN:
        def place(a, b, y0, y1, t=thick, off=0.0, mat="Wall", bevel=0, solid=True, model=m):
            """A box along this wall from a to b."""
            c, s = ((a + b) / 2, (y0 + y1) / 2, at + off), (b - a, y1 - y0, t)
            if axis == "z":
                c, s = (at + off, c[1], c[0]), (s[2], s[1], s[0])
            if model:
                model.box(c, s, mat, bevel, grain=0 if axis == "x" else 2)
            if solid:
                walls.append((c, s))

        cuts = sorted(holes)
        spans, x = [], start
        for a, b, y0, y1, kind in cuts:
            spans.append((x, a, 0, HEIGHT))
            if y0 > 0:
                spans.append((a, b, 0, y0))
            spans.append((a, b, y1, HEIGHT))
            x = b
        spans.append((x, end, 0, HEIGHT))
        for s in spans:
            place(*s)

        for (rx, rz, mat, axes, low, high) in FINISHES:
            along, across = (rx, rz) if axis == "x" else (rz, rx)
            for side, face in ((1, across[0]), (-1, across[1])):
                if axis not in axes or abs(face - (at + side * thick / 2)) > .02:
                    continue
                for a, b, y0, y1 in spans:
                    a, b, y0, y1 = max(a, along[0]), min(b, along[1]), max(y0, low), min(y1, high)
                    if b - a < .01 or y1 - y0 < .01:
                        continue
                    place(a, b, y0, y1, .008, side * (thick / 2 + .004), mat, solid=False)
                    if mat == "Tiles":
                        place(a, b, y1, y1 + .02, .022, side * (thick / 2 + .011), "BlackPlastic", .004, False)
                    if (rx, rz) != HALL or y1 < .9:
                        continue
                    # Panelled wainscoting with a chair rail
                    place(a, b, .95, .985, .035, side * (thick / 2 + .017), "WhitePaint", .006, False)
                    if b - a < .3:
                        continue
                    n = max(1, round((b - a) / .72))
                    w = (b - a) / n
                    for i in range(n):
                        l, r = a + w * i + .07, a + w * (i + 1) - .07
                        for q in ((l, r, .26, .285), (l, r, .84, .865), (l, l + .025, .285, .84), (r - .025, r, .285, .84)):
                            place(*q, .016, side * (thick / 2 + .014), "WhitePaint", .005, False)

        # Tall American baseboards on both faces, skipping doorways
        for side in (1, -1):
            if (at, side) in ((3.6, 1), (-9.5, -1), (-6.6, -1), (6.6, 1)):
                continue
            for a, b, y0, y1 in spans:
                if y0 == 0:
                    a, b = max(a, -6.5 if axis == "x" else -9.4), min(b, 6.5 if axis == "x" else 3.5)
                    place(a, b, 0, .14, .018, side * (thick / 2 + .013), "WhitePaint", .003, False)
                    place(a, b, .14, .165, .012, side * (thick / 2 + .010), "WhitePaint", .005, False)

        for a, b, y0, y1, kind in cuts:
            mid, w, h = (a + b) / 2, b - a, y1 - y0
            if kind in ("arch", "door", "flap"):
                trim = .1 if kind != "flap" else .035
                mat = "WhitePaint" if kind != "flap" else "Oak"
                for x in (a + .008, b - .008):
                    place(x - .008, x + .008, 0, y1, thick + .03, 0, mat, .002, False)
                place(a, b, y1 - .016, y1, thick + .03, 0, mat, .002, False)
                for side in (1, -1):
                    off = side * (thick / 2 + .016)
                    for x in (a - trim / 2, b + trim / 2):
                        place(x - trim / 2, x + trim / 2, 0, y1, .032, off, mat, .005, False)
                    place(a - trim, b + trim, y1, y1 + trim, .032, off, mat, .005, False)
                    if kind != "flap":
                        place(a - trim - .025, b + trim + .025, y1 + trim, y1 + trim + .03, .05, side * (thick / 2 + .025), mat, .006, False)
                continue

            # Windows. "inside" points into the room.
            inside = -1 if at > 0 else 1
            loft = kind == "loft"
            mat = "BlackMetal" if loft else "WhitePaint"
            place(a, b, y0, y1, thick, 0, solid=True, model=None)
            if loft:
                for q in ((a, a + .05, y0, y1), (b - .05, b, y0, y1), (a, b, y0, y0 + .05), (a, b, y1 - .05, y1)):
                    place(*q, .07, 0, mat, .004, False)
                cols, rows = max(2, round(w / .5)), max(2, round(h / .5))
                for i in range(1, cols):
                    x = a + w * i / cols
                    place(x - .011, x + .011, y0 + .05, y1 - .05, .045 if i % 2 else .06, 0, mat, .003, False)
                for j in range(1, rows):
                    y = y0 + h * j / rows
                    place(a + .05, b - .05, y - .011, y + .011, .045, 0, mat, .003, False)
                place(a + .05, b - .05, y0 + .05, y1 - .05, .008, 0, "WindowGlass", 0, False, panes)
            else:
                count = 2 if w > 1.2 else 1
                unit = w / count
                for i in range(count):
                    l, r = a + unit * i, a + unit * (i + 1)
                    for q in ((l, l + .035, y0, y1), (r - .035, r, y0, y1), (l, r, y0, y0 + .03), (l, r, y1 - .035, y1)):
                        place(*q, .13, 0, mat, .004, False)
                    # Double hung: the lower sash slides up in front of the upper one
                    middle = (y0 + y1) / 2
                    for low, high, off in ((y0 + .03, middle + .02, inside * .028), (middle - .02, y1 - .035, inside * -.012)):
                        for q in ((l + .035, l + .08, low, high), (r - .08, r - .035, low, high), (l + .08, r - .08, low, low + .05), (l + .08, r - .08, high - .042, high)):
                            place(*q, .035, off, mat, .004, False)
                        x = (l + r) / 2
                        place(x - .009, x + .009, low + .05, high - .04, .022, off, mat, .003, False)
                        place(l + .08, r - .08, low + .05, high - .042, .005, off, "WindowGlass", 0, False, panes)
                    place((l + r) / 2 - .03, (l + r) / 2 + .03, middle + .018, middle + .034, .03, inside * .035, "Brass", .004, False)
                off = inside * (thick / 2 + .016)
                for x in (a - .05, b + .05):
                    place(x - .05, x + .05, y0, y1, .032, off, "WhitePaint", .005, False)
                place(a - .1, b + .1, y1, y1 + .11, .032, off, "WhitePaint", .005, False)
                place(a - .12, b + .12, y1 + .11, y1 + .14, .05, inside * (thick / 2 + .025), "WhitePaint", .006, False)
                place(a - .08, b + .08, y0 - .12, y0 - .03, .024, inside * (thick / 2 + .012), "WhitePaint", .004, False)
            deep = .2 if axis == "x" or loft else .1
            place(a - .08, b + .08, y0 - .03, y0, deep, inside * (thick / 2 + deep / 2 - .03), "Oak" if loft else "WhitePaint", .008)

    # Two-step crown moulding
    for (x0, x1), (z0, z1) in (LIVING, HALL, ((-6.5, -2.6), (-9.4, -5.12)), ((-2.48, 1.12), (-9.4, -5.12)), ((1.24, 4.34), (-9.4, -5.12)), BATH):
        for drop, out in ((.05, .10), (.11, .05)):
            for z, s in ((z0, 1), (z1, -1)):
                m.box(((x0 + x1) / 2, HEIGHT - drop / 2 - (drop > .06) * .02, z + s * out / 2), (x1 - x0, drop, out), "WhitePaint", .012, 3)
            for x, s in ((x0, 1), (x1, -1)):
                m.box((x + s * out / 2, HEIGHT - drop / 2 - (drop > .06) * .02, (z0 + z1) / 2), (out, drop, z1 - z0), "WhitePaint", .012, 3)

    # Front door: steel, with more locks than strictly needed
    t = rot(y=-90, at=(-6.485, 0, -4.3))
    m.box((0, 1.03, 0), (.94, 2.06, .04), "DoorPaint", .004, matrix=t)
    for y, h in ((.5, .66), (1.45, .92)):
        for x in (-.2, .2):
            for c, s in (((x, y - h / 2, -.022), (.32, .02, .012)), ((x, y + h / 2, -.022), (.32, .02, .012)), ((x - .15, y, -.022), (.02, h, .012)), ((x + .15, y, -.022), (.02, h, .012))):
                m.box(c, s, "DoorPaint", .004, matrix=t)
    for x in (-.535, .535):
        m.box((x, 1.06, -.01), (.13, 2.12, .05), "WhitePaint", .006, matrix=t)
    m.box((0, 2.14, -.01), (1.2, .13, .05), "WhitePaint", .006, matrix=t)
    knob(m, (-.39, .98, -.02), t)
    for y in (1.14, 1.27):
        m.lathe([(0, 0), (.027, 0), (.027, .012), (.02, .018), (0, .018)], "Brass", steps=28, matrix=t @ rot(-90, at=(-.39, y, -.02)))
        m.box((-.39, y, -.045), (.008, .028, .016), "Brass", .002, matrix=t)
    m.lathe([(0, 0), (.012, 0), (.012, .006), (0, .008)], "Brass", steps=20, matrix=t @ rot(-90, at=(0, 1.55, -.02)))
    m.box((-.36, 1.42, -.028), (.12, .025, .012), "Brass", .003, matrix=t)
    chain = [(-.32 - .15 * i / 12, 1.42 - .05 * math.sin(math.pi * i / 12), -.036) for i in range(13)]
    m.tube(chain, .004, "Brass", 6, matrix=t)
    # Intercom, for telling the delivery guy it is open
    m.box((-6.05, 1.42, -4.985), (.13, .22, .025), "WhitePlastic", .006)
    for i in range(6):
        m.box((-6.05, 1.49 - .012 * i, -4.971), (.08, .004, .002), "BlackPlastic", 0)
    for i in range(3):
        m.box((-6.085 + .035 * i, 1.365, -4.969), (.022, .022, .006), ("WhitePlastic", "WhitePlastic", "BookNavy")[i], .003)

    # Subway tile splashback, switches and outlets
    m.box((3.36, 1.18, 3.494), (4.34, .56, .014), "Tiles", .002)
    for c, turn in (((1.7, 1.12, 3.486), 0), ((3.2, 1.12, 3.486), 0), ((5.25, 1.12, 3.486), 0), ((-6.492, .32, 1.6), -90), ((1.95, 1.15, -3.493), 180),
                    ((-2.7, 1.15, -5.125), 0), ((1.0, 1.15, -5.125), 0), ((3.02, 1.15, -5.125), 0), ((5.8, 1.42, -5.125), 0)):
        t = rot(y=turn, at=c)
        m.box((0, 0, 0), (.075, .118, .008), "WhitePlastic", .003, matrix=t)
        if c[1] > 1.13:
            m.box((0, .004, -.009), (.01, .024, .016), "WhitePlastic", .002, matrix=t)
        else:
            for y in (-.027, .027):
                m.box((0, y, -.0045), (.032, .036, .003), "WhitePlastic", .001, matrix=t)
                for x in (-.007, .007):
                    m.box((x, y + .004, -.0062), (.002, .009, .001), "BlackPlastic", 0, matrix=t)
    m.export()
    panes.export()


def knob(m, at, t):
    """A round brass door knob facing -z."""
    m.lathe([(0, 0), (.032, 0), (.032, .005), (.012, .01), (.011, .032), (.024, .04), (.029, .054), (.022, .066), (0, .07)], "Brass", steps=32, matrix=t @ rot(-90, at=at))


def door_leaf():
    """An open six-panel door. The hinge is at the origin and the leaf runs towards -z."""
    m = Piece("DoorLeaf")
    m.block((0, 1.03, -.43), (.04, 2.04, .86), "WhitePaint", .003)
    for s in (-1, 1):
        for z in (-.235, -.625):
            for y, h in ((.42, .5), (1.16, .66), (1.78, .26)):
                m.box((s * .021, y, z), (.008, h, .28), "WhitePaint", .003)
                m.box((s * .026, y, z), (.012, h - .07, .21), "WhitePaint", .006, 3)
        knob(m, (0, 0, 0), rot(y=-90 * s, at=(s * .02, .98, -.79)))
    m.export()


# ---------- The city ----------

STREET = -21.0


def fire_escape():
    """Outside the big living room window. The wall is at x = 6.7."""
    m = Piece("FireEscape")
    x0, x1, z0, z1 = 6.72, 7.8, -2.3, 2.1
    for level in (.12, 3.32, -3.1):
        for x in np.arange(x0 + .03, x1, .075):
            m.box((x, level, (z0 + z1) / 2), (.03, .012, z1 - z0), "RustyBlack", 0)
        for z in (z0, (z0 + z1) / 2, z1):
            m.box(((x0 + x1) / 2, level - .03, z), (x1 - x0, .05, .04), "RustyBlack", 0)
        for h in (.5, .95):
            m.tube([(x0, level + h, z0), (x1, level + h, z0), (x1, level + h, z1), (x0, level + h, z1)], .014, "RustyBlack", 8)
        for z in np.arange(z0, z1 + .01, .22):
            m.tube([(x1, level, z), (x1, level + .95, z)], .008, "RustyBlack", 6)
    for level in (.12, -3.1):
        for x in (7.14, 7.66):
            m.box((0, 0, 0), (.03, .12, 3.98), "RustyBlack", 0, matrix=rot(x=53.4, at=(x, level + 1.6, .25)))
        for i in range(13):
            t = (i + .5) / 13
            m.box((7.4, level + 3.2 * t, 1.44 - 2.38 * t), (.5, .02, .17), "RustyBlack", 0)
    m.export()


def city():
    """Buildings across the street, water towers, a skyline behind them and traffic far below."""
    import random
    r = random.Random(12)
    m = Piece("City")
    m.box((0, STREET - .1, 0), (420, .2, 420), "Asphalt", 0)

    def water_tower(x, y, z):
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.box((x + sx * 1.1, y + 1.6, z + sz * 1.1), (.18, 3.2, .18), "RustyBlack", 0)
        m.box((x, y + 3.2, z), (2.9, .16, 2.9), "RustyBlack", 0)
        m.lathe([(0, 3.3), (1.6, 3.3), (1.55, 6.4), (0, 6.4)], "WaterTower", (x, y, z), 18, uv=(8, 1))
        m.lathe([(1.75, 6.35), (0, 7.7)], "RustyBlack", (x, y, z), 18)

    def building(x0, x1, z0, z1, top, mat):
        m.box(((x0 + x1) / 2, (top + STREET) / 2, (z0 + z1) / 2), (x1 - x0, top - STREET, z1 - z0), mat, 0)
        if mat != "FacadeGlass":
            m.box(((x0 + x1) / 2, top + .1, (z0 + z1) / 2), (x1 - x0 + .7, .7, z1 - z0 + .7), "Cornice", 0)
        m.box(((x0 + x1) / 2, top + .5, (z0 + z1) / 2), (x1 - x0 - 1, .3, z1 - z0 - 1), "Asphalt", 0)
        if r.random() < .65:
            water_tower(r.uniform(x0 + 3, x1 - 3), top + .6, r.uniform(z0 + 3, z1 - 3))
        if r.random() < .6:
            m.box((r.uniform(x0 + 2, x1 - 2), top + 1.6, r.uniform(z0 + 2, z1 - 2)), (3, 2.4, 3), "Cornice", 0)

    kinds = ("FacadeRed", "FacadeTan", "FacadeRed", "FacadeTan", "FacadeGlass")
    # Three sides have windows: north (+z), south (-z) and east (+x)
    for near, far, depth, lo, hi in ((21, 0, 15, -9, 12), (54, 1, 18, 9, 36)):
        for side in ("north", "south", "east"):
            p = -60 - 15 * far
            while p < 60 + 15 * far:
                w = 3 * r.randint(3, 6)
                top = STREET + 3 * r.randint(int((lo - STREET) / 3), int((hi - STREET) / 3))
                mat = r.choice(kinds) if not far else r.choice(("FacadeGlass", "FacadeTan", "FacadeGlass", "FacadeRed"))
                if side == "north":
                    building(p, p + w, near, near + depth, top, mat)
                elif side == "south":
                    building(p, p + w, -9 - near - depth, -9 - near, top, mat)
                elif not (p + w > 18 or p < -30) or far:
                    building(near, near + depth, p, p + w, top, mat)
                p += w + (0 if r.random() < .8 else 3)
    # Hazy towers in the distance
    for i in range(110):
        a = r.uniform(-.62, math.pi + .62)
        d = r.uniform(110, 190)
        x, z, w, top = d * math.sin(a), d * math.cos(a), r.uniform(8, 17), r.uniform(18, 78)
        m.box((x, (top + STREET) / 2, z), (w, top - STREET, w * r.uniform(.7, 1.2)), "SkylineFar" if d > 145 else "SkylineMid", 0)
        if r.random() < .3:
            m.box((x, top + 6, z), (w * .5, 12, w * .5), "SkylineFar" if d > 145 else "SkylineMid", 0)
    for x, z, top in ((-46, 150, 118), (128, 66, 104)):   # stepped towers with a mast
        for k, (w, h) in enumerate(((26, .55), (19, .75), (12, .9), (6, 1.0))):
            m.box((x, (STREET + top * h) / 2, z), (w, top * h - STREET, w), "SkylineMid", 0)
        m.lathe([(0, top), (1.6, top), (.2, top + 26), (0, top + 26)], "SkylineMid", (x, 0, z), 10)
    # Yellow cabs
    for i in range(26):
        lane = r.choice((-1, 1))
        if i % 2:
            c, turn = (r.uniform(-55, 55), STREET, 13 + lane * 2.4), 90
        else:
            c, turn = (13.5 + lane * 2.4, STREET, r.uniform(-50, 40)), 0
        t = rot(y=turn, at=c)
        paint = "TaxiYellow" if r.random() < .6 else r.choice(("BlackPlastic", "WhitePlastic", "BookNavy"))
        m.box((0, .75, 0), (1.85, .7, 4.7), paint, .15, 2, matrix=t)
        m.box((0, 1.35, -.2), (1.6, .6, 2.4), "BlackGlass", .15, 2, matrix=t)
        m.box((0, 1.67, -.2), (1.5, .06, 2.0), paint, .02, 1, matrix=t)
    m.export()


# ---------- Living room and kitchen ----------

def tv_unit():
    m = Piece("TvUnit")
    m.block((0, .3, 0), (1.9, .34, .4), "Walnut", .004)
    for i in range(3):
        m.box((-.62 + .62 * i, .3, -.203), (.6, .31, .014), "Walnut", .004)
        m.box((-.62 + .62 * i, .42, -.212), (.12, .01, .01), "BlackMetal", .002)
    m.legs((-.86, .86), (-.14, .14), .13, "BlackMetal", (.009, .012))
    m.block((0, .98, .08), (1.46, .84, .035), "BlackPlastic", .006)
    m.picture((0, .985, .061), 1.43, .8, "TvScreen")
    m.box((0, .5, .07), (.4, .06, .03), "BlackPlastic", .004)
    m.box((0, .477, .02), (.5, .012, .2), "BlackPlastic", .004)
    m.export()


def armchair():
    """Faces +z, like the sofa."""
    m = Piece("Armchair")
    m.box((0, .2, 0), (.8, .14, .76), "ArmchairFabric", .03, 4)
    m.cushion((0, .345, .04), (.58, .17, .64), "ArmchairFabric", .02, .045)
    m.cushion((0, .66, -.28), (.78, .72, .17), "ArmchairFabric", .03, .07, matrix=rot(x=-6, at=(0, .03, .02)))
    for s in (-1, 1):
        m.cushion((s * .36, .42, .0), (.14, .36, .74), "ArmchairFabric", .008, .05)
    m.legs((-.32, .32), (-.3, .3), .14, "Walnut", (.011, .02))
    m.solid((0, .28, 0), (.8, .3, .76))
    m.solid((0, .7, -.3), (.78, .62, .2))
    for s in (-1, 1):
        m.solid((s * .36, .5, 0), (.14, .2, .74))
    m.export()


def island():
    """Breakfast bar. Cupboards face +z, towards the kitchen; the stools go on the -z side."""
    m = Piece("Island")
    m.block((0, .5, .12), (2.1, .78, .6), "Cabinet", .003)
    m.box((0, .055, .12), (2.02, .11, .52), "BlackPlastic", .002)
    m.block((0, .92, 0), (2.3, .05, .95), "Quartz", .006, 3)
    for i in range(4):
        x = -.787 + .525 * i
        for sx in (-1, 1):
            m.box((x + sx * .23, .5, .427), (.055, .76, .014), "Cabinet", .0025)
        for sy in (-1, 1):
            m.box((x, .5 + sy * .3525, .427), (.405, .055, .014), "Cabinet", .0025)
        m.tube([(x + .2, .66, .434), (x + .2, .66, .46), (x + .2, .79, .46), (x + .2, .79, .434)], .0055, "Brass", 12)
    for i in range(9):
        m.box((-.93 + .2325 * i, .5, -.186), (.215, .76, .014), "Oak", .003, grain=1)
    m.export()


def stool():
    m = Piece("Stool")
    m.lathe([(0, .64), (.17, .64), (.185, .655), (.185, .672), (.17, .684), (0, .678)], "Oak", steps=40, uv=(.6, .5))
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        m.tube([(.2 * math.cos(a), 0, .2 * math.sin(a)), (.12 * math.cos(a), .645, .12 * math.sin(a))], .011, "BlackMetal", 12)
    ring = [(.176 * math.cos(a), .24, .176 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)]
    m.tube(ring, .008, "BlackMetal", 10)
    m.solid((0, .66, 0), (.34, .05, .34))
    m.solid((0, .32, 0), (.2, .62, .2))
    m.export()


def fridge():
    m = Piece("Fridge")
    m.block((0, .96, 0), (.66, 1.9, .64), "Steel", .012, 4)
    m.box((0, .68, -.336), (.65, 1.26, .045), "Steel", .012, 4)
    m.box((0, 1.6, -.336), (.65, .56, .045), "Steel", .012, 4)
    for y0, y1 in ((.85, 1.27), (1.38, 1.62)):
        m.tube([(-.27, y0, -.358), (-.27, y0, -.4), (-.27, y1, -.4), (-.27, y1, -.358)], .009, "BlackMetal", 14)
    m.picture((.06, 1.1, -.3595), .17, .23, "PrintBoss")
    m.box((.06, 1.205, -.361), (.022, .022, .006), "RedPlastic", .002)
    m.box((-.05, 1.62, -.361), (.1, .13, .001), "Paper", 0)
    m.box((-.05, 1.675, -.362), (.018, .018, .006), "BookNavy", .002)
    m.export()


def oven_tower():
    m = Piece("OvenTower")
    m.block((0, 1.07, 0), (.6, 2.14, .6), "Cabinet", .003)
    for y, h in ((.43, .62), (1.88, .48)):
        m.box((0, y, -.307), (.59, h, .016), "Cabinet", .003)
        m.box((0, y, -.317), (.46, h - .13, .004), "Cabinet", .002)
        m.tube([(.24, y - .06, -.316), (.24, y - .06, -.344), (.24, y + .06, -.344), (.24, y + .06, -.316)], .0055, "Brass", 12)
    for y in (1.04, 1.45):
        h = .52 if y < 1.2 else .3
        m.box((0, y, -.307), (.58, h, .02), "BlackGlass", .005)
        m.tube([(-.22, y + h / 2 - .06, -.317), (-.22, y + h / 2 - .06, -.35), (.22, y + h / 2 - .06, -.35), (.22, y + h / 2 - .06, -.317)], .007, "Steel", 14)
        m.box((.2, y + h / 2 - .022, -.3185), (.07, .014, .002), "ClockGlow", 0)
    m.export()


def hood():
    m = Piece("Hood")
    m.box((0, .03, 0), (.56, .05, .44), "Steel", .006)
    m.block((0, .55, .08), (.26, 1.0, .26), "Steel", .006)
    m.box((0, .003, 0), (.4, .004, .3), "BlackMetal", 0)
    m.export()


def hall_furniture():
    m = Piece("Console")
    m.block((0, .8, 0), (1.1, .035, .32), "Oak", .008, 3)
    m.box((0, .72, .01), (1.0, .12, .28), "Oak", .004)
    for x in (-.25, .25):
        m.box((x, .72, -.134), (.47, .1, .014), "Oak", .004)
        m.lathe([(0, 0), (.009, 0), (.012, .014), (0, .02)], "Brass", steps=18, matrix=rot(-90, at=(x, .72, -.14)))
    m.legs((-.48, .48), (-.11, .11), .67, "Oak")
    m.solid((0, .72, 0), (1.0, .14, .28))
    m.export()

    m = Piece("CoatRack")
    m.box((0, 1.72, -.012), (1.0, .1, .024), "Walnut", .005)
    for i in range(5):
        x = -.4 + .2 * i
        m.tube([(x, 1.71, -.02), (x, 1.69, -.07), (x, 1.725, -.085)], [.007, .007, .009], "BlackMetal", 12)
    for x, mat, w, h in ((-.4, "Cushion", .34, .82), (.2, "BookNavy", .38, .95)):
        m.cushion((x, 1.69 - h / 2, -.1), (w, h, .1), mat, .02, .04, .02)
    m.export()

    m = Piece("ShoeRack")
    for y in (.1, .3):
        m.block((0, y, 0), (.8, .02, .28), "Oak", .004)
    for x in (-.4, .4):
        m.block((x, .2, 0), (.02, .4, .28), "Oak", .004)
    for x, y, mat in ((-.25, .11, "BlackPlastic"), (.02, .11, "BookRed"), (.27, .11, "Walnut"), (-.12, .31, "WhitePlastic"), (.2, .31, "BookNavy")):
        for s in (-.045, .045):
            m.cushion((x + s, y + .035, 0), (.075, .06, .25), mat, .004, .026, .001, cuts=6)
    m.export()

    for name, w, h in (("MirrorTall", .5, 1.3), ("MirrorWide", .8, .7)):
        m = Piece(name)
        m.box((0, 0, .008), (w, h, .02), "Oak" if w < .6 else "WhitePaint", .005)
        m.box((0, 0, -.004), (w - .05, h - .05, .004), "Mirror", 0)
        m.export()


# ---------- Bedroom ----------

def bed():
    """The headboard is on the +z side. There is room for a cat underneath."""
    m = Piece("Bed")
    m.block((0, .6, 1.02), (1.72, 1.1, .07), "Linen", .03, 4)
    for i in range(6):
        m.cushion((-.7 + .28 * i, .86, .98), (.275, .5, .07), "Linen", .018, .025, .002, cuts=8)
    m.box((0, .455, 0), (1.66, .07, 2.0), "Oak", .006)
    m.cushion((0, .575, 0), (1.6, .19, 1.96), "Paper", .012, .05, .003)
    for x in (-.78, .78):
        for z in (-.95, .95):
            m.box((x, .21, z), (.07, .42, .07), "Oak", .006, grain=1)
            m.solid((x, .21, z), (.07, .42, .07))
    # Duvet, falling over the sides
    nx, nz, top = 60, 56, []
    for j in range(nz + 1):
        row = []
        for i in range(nx + 1):
            s, t = i / nx * 2 - 1, j / nz
            x, z = s * 1.02, -1.09 + 1.62 * t
            over = max(0, abs(x) - .80)
            foot = max(0, -.98 - z)
            n = noise.noise(Vector((x * 2.6, z * 2.6, 4))) * .035 + noise.noise(Vector((x * 7, z * 7, 9))) * .012
            y = .705 + n - over * 1.45 - foot * 1.6 + .02 * math.sin(z * 9 + 3 * n) * (over > 0)
            row.append(m.bm.verts.new((math.copysign(min(abs(x), .82 + .03 * over + .3 * abs(n)), x), y, max(z, -1.02 - .1 * abs(n)))))
        top.append(row)
    faces = [m.bm.faces.new((a[i], a[i + 1], b_[i + 1], b_[i])) for a, b_ in zip(top, top[1:]) for i in range(nx)]
    m.finish(m.two_sided(faces), "Duvet")
    for x, a in ((-.4, 4), (.4, -5)):
        m.cushion((0, 0, 0), (.66, .16, .42), "Paper", .05, .05, .008, matrix=rot(-14, a, 0, (x, .77, .72)))
    m.cushion((0, 0, 0), (.44, .13, .32), "Cushion", .045, .04, .006, matrix=rot(-24, 8, 0, (.05, .8, .46)))
    m.solid((0, .56, 0), (1.66, .28, 2.0))
    m.solid((0, .77, .74), (1.5, .14, .42))
    m.export()


def bedroom_furniture():
    m = Piece("Nightstand")
    m.block((0, .32, 0), (.46, .36, .38), "Walnut", .005)
    for y in (.235, .41):
        m.box((0, y, -.193), (.43, .165, .014), "Walnut", .004)
        m.lathe([(0, 0), (.01, 0), (.013, .014), (0, .02)], "Brass", steps=18, matrix=rot(-90, at=(0, y, -.2)))
    m.legs((-.18, .18), (-.14, .14), .14, "Walnut", (.01, .016))
    m.export()

    m = Piece("Wardrobe")
    m.block((0, 1.12, 0), (1.8, 2.16, .6), "WhitePaint", .004)
    for i in range(4):
        x = -.675 + .45 * i
        m.box((x, 1.12, -.307), (.443, 2.06, .016), "WhitePaint", .003)
        for y, h in ((.62, .92), (1.62, .92)):
            m.box((x, y, -.314), (.33, h, .012), "WhitePaint", .006, 3)
        hx = x + (.18 if i % 2 == 0 else -.18)
        m.tube([(hx, 1.0, -.315), (hx, 1.0, -.342), (hx, 1.22, -.342), (hx, 1.22, -.315)], .006, "Brass", 12)
    m.export()

    m = Piece("Dresser")
    m.block((0, .47, 0), (1.1, .7, .44), "Walnut", .006)
    for r in range(3):
        for c in (-.27, .27):
            m.box((c, .25 + .22 * r, -.223), (.52, .2, .014), "Walnut", .004)
            m.tube([(c - .05, .25 + .22 * r, -.23), (c - .05, .25 + .22 * r, -.25), (c + .05, .25 + .22 * r, -.25), (c + .05, .25 + .22 * r, -.23)], .005, "Brass", 12)
    m.legs((-.48, .48), (-.16, .16), .12, "Walnut", (.012, .02))
    m.export()


# ---------- Cat room ----------

def rope_post(m, x, z, y0, y1, r=.045):
    """A post wound with sisal rope."""
    outline = [(0, y0)]
    n = int((y1 - y0) / .011)
    for i in range(n):
        y = y0 + (y1 - y0) * i / n
        outline += [(r - .003, y), (r + .0025, y + (y1 - y0) / n * .5)]
    m.lathe(outline + [(r - .003, y1), (0, y1)], "Rope", (x, 0, z), 20, uv=(4, (y1 - y0) * 14))


def pad(m, center, size, mat):
    """A carpeted platform."""
    m.cushion(center, size, mat, .004, min(size) * .42, .002, cuts=10)
    m.solid(center, size)


def cat_tree():
    m = Piece("CatTree")
    pad(m, (0, .03, 0), (.8, .06, .7), "Cushion")
    for x, z, y0, y1 in ((-.27, -.2, .06, .62), (.27, .2, .06, 1.16), (-.27, .2, .06, 1.72), (.27, -.2, .06, .4)):
        rope_post(m, x, z, y0, y1)
        m.solid((x, (y0 + y1) / 2, z), (.08, y1 - y0, .08))
    pad(m, (-.2, .65, -.14), (.44, .055, .44), "CushionDark")
    pad(m, (.2, 1.18, .14), (.44, .055, .44), "CushionDark")
    pad(m, (-.24, 1.74, .16), (.46, .055, .46), "CushionDark")
    # Raised rim on the top bed
    ring = [(-.24 + .2 * math.cos(a), 1.79, .16 + .2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 41)]
    m.tube(ring, .032, "CushionDark", 12)
    # Hideaway box with a round doorway
    m.box((.2, .53, -.12), (.42, .03, .42), "Cushion", .01)
    for c, s in (((.2, .24, .075), (.42, .36, .03)), ((.395, .24, -.12), (.03, .36, .42)), ((.005, .24, -.12), (.03, .36, .42))):
        m.box(c, s, "Cushion", .01)
    m.solid((.2, .3, -.12), (.42, .49, .42))
    m.box((.2, .24, -.315), (.42, .36, .03), "Cushion", .01)
    m.lathe([(0, 0), (.13, 0), (.13, .004), (0, .004)], "SinkShadow", steps=36, matrix=rot(-90, at=(.2, .25, -.329)))
    m.tube([(.42, 1.15, .3), (.42, .98, .3)], .0025, "Fringe", 6)
    m.lathe([(0, -.035), (.02, -.028), (.033, 0), (.02, .028), (0, .035)], "FeltPink", (.42, .95, .3), 20)
    m.export()


def climbing_wall():
    """Mounted on a wall behind it (+z). Steps, perches, a sisal panel to climb and a bridge."""
    m = Piece("ClimbingWall")
    m.box((-.95, 1.12, -.02), (.7, 2.0, .035), "Sisal", .006)
    for x in (-1.31, -.59):
        m.box((x, 1.12, -.025), (.03, 2.06, .05), "Oak", .004, grain=1)
    for y in (.1, 2.14):
        m.box((-.95, y, -.025), (.7, .03, .05), "Oak", .004)
    steps = [(-.28, .45, .42, "CushionDark"), (.32, .85, .42, "FeltTeal"), (.95, 1.25, .46, "CushionDark"), (.3, 1.62, .42, "FeltYellow"), (-.3, 1.95, .4, "FeltTeal")]
    for x, y, w, mat in steps:
        m.box((x, y - .012, -.16), (w, .022, .32), "Oak", .006)
        m.cushion((x, y + .012, -.16), (w - .03, .028, .29), mat, .003, .012, .001, cuts=8)
        m.solid((x, y, -.16), (w, .05, .32))
        for s in (-1, 1):
            m.box((x + s * (w / 2 - .06), y - .07, -.06), (.018, .1, .12), "BlackMetal", .003)
    # Fabric hammock slung under the right-hand perch
    rows = []
    for j in range(13):
        t = j / 12
        rows.append([m.bm.verts.new((.76 + .38 * i / 12, 1.0 - .13 * math.sin(math.pi * t) * (.6 + .4 * math.sin(math.pi * i / 12)), -.03 - .27 * t)) for i in range(13)])
    faces = [m.bm.faces.new((a[i], a[i + 1], b_[i + 1], b_[i])) for a, b_ in zip(rows, rows[1:]) for i in range(12)]
    m.finish(m.two_sided(faces), "FeltPink")
    for x in (.76, 1.14):
        for z in (-.03, -.3):
            m.tube([(x, 1.0, z), (x, 1.225, z)], .004, "Rope", 8)
    m.export()


def cat_room_furniture():
    m = Piece("ScratchPost")
    m.block((0, .02, 0), (.42, .04, .42), "Oak", .01, 3)
    rope_post(m, 0, 0, .04, .78, .055)
    m.lathe([(0, .78), (.06, .78), (.07, .8), (.06, .82), (0, .825)], "Oak", steps=32, uv=(.3, .3))
    m.solid((0, .42, 0), (.1, .8, .1))
    m.export()

    m = Piece("CatTunnel")   # along z, open at both ends
    r, rows = .25, []
    for j in range(61):
        t = j / 60
        k = r + .010 * math.cos(t * 2 * math.pi * 7)
        rows.append([m.bm.verts.new((k * math.cos(a), r + k * math.sin(a) * .97, -.65 + 1.3 * t)) for a in np.linspace(0, 2 * math.pi, 33)[:-1]])
    faces = [m.bm.faces.new((a[i], a[(i + 1) % 32], b_[(i + 1) % 32], b_[i])) for a, b_ in zip(rows, rows[1:]) for i in range(32)]
    m.finish(m.two_sided(faces), "FeltTeal")
    for z in (-.65, 0, .65):
        m.tube([((r + .012) * math.cos(a), r + (r + .012) * math.sin(a) * .97, z) for a in np.linspace(0, 2 * math.pi, 41)], .009, "FeltYellow", 10)
    for s in (-1, 1):
        m.solid((s * .255, .25, 0), (.03, .5, 1.3))
    m.solid((0, .515, 0), (.5, .03, 1.3))
    m.export()

    m = Piece("Catstle")   # a cardboard castle
    for s in (-1, 1):
        m.block((s * .33, .42, 0), (.02, .84, .56), "Cardboard", .002, grain=2)
    m.block((0, .42, .27), (.66, .84, .02), "Cardboard", .002)
    m.block((0, .56, 0), (.66, .02, .54), "Cardboard", .002)
    for x, w in ((-.24, .18), (.24, .18)):
        m.block((x, .28, -.27), (w, .56, .02), "Cardboard", .002)
    m.block((0, .68, -.27), (.66, .24, .02), "Cardboard", .002)
    for i in range(4):
        x = -.27 + .18 * i
        m.box((x, .87, -.27), (.1, .08, .02), "Cardboard", .002)
        m.box((x, .87, .27), (.1, .08, .02), "Cardboard", .002)
    m.picture((0, .69, -.2815), .5, .125, "PrintCatstle")
    m.export()

    m = Piece("LitterBox")
    m.cushion((0, .2, 0), (.44, .4, .54), "CushionDark", .02, .09, 0)
    m.box((0, .09, 0), (.46, .16, .56), "Cabinet", .03, 4)
    m.lathe([(0, 0), (.12, 0), (.12, .006), (0, .006)], "SinkShadow", steps=36, matrix=rot(-90, at=(0, .22, -.285)))
    m.solid((0, .2, 0), (.46, .4, .56))
    m.export()

    m = Piece("CatBowls")
    m.block((0, .03, 0), (.44, .05, .22), "Oak", .012, 3)
    for x, mat in ((-.11, "Water"), (.11, "Cookie")):
        vessel(m, [(.05, .056), (.062, .06), (.078, .095)], .003, "CeramicWhite", .06, 40)
        faces = [f for f in m.bm.faces if f.material_index == m.slot("CeramicWhite") and all(abs(v.co.x) < .09 for v in f.verts)]
        bmesh.ops.translate(m.bm, vec=(x, 0, 0), verts=list({v for f in faces for v in f.verts}))
        m.lathe([(0, .085), (.07, .085), (0, .0875)], mat, (x, 0, 0), 32)
    m.export()

    m = Piece("WindowPerch")
    pad(m, (0, 0, 0), (1.5, .06, .34), "Cushion")
    for x in (-.6, .6):
        m.tube([(x, -.03, .1), (x, -.24, .16)], .008, "BlackMetal", 10)
    m.export()

    m = Piece("PosterBoss")
    m.box((0, 0, .004), (.62, .82, .012), "Oak", .003)
    m.picture((0, 0, -.003), .58, .78, "PrintBoss")
    m.export()


# ---------- Study ----------

def study_furniture():
    m = Piece("Desk")   # the chair goes on the -z side
    m.block((0, .735, 0), (1.5, .035, .7), "Oak", .008, 3)
    m.block((.52, .36, .02), (.4, .7, .58), "WhitePaint", .004)
    for i in range(3):
        m.box((.52, .15 + .225 * i, -.277), (.38, .21, .014), "WhitePaint", .004)
        m.tube([(.46, .15 + .225 * i, -.284), (.46, .15 + .225 * i, -.304), (.58, .15 + .225 * i, -.304), (.58, .15 + .225 * i, -.284)], .005, "BlackMetal", 12)
    for z in (-.28, .28):
        m.tube([(-.7, 0, z), (-.7, .72, z)], .016, "BlackMetal", 14)
        m.solid((-.7, .36, z), (.035, .72, .035))
    m.box((-.1, .5, .3), (1.0, .3, .014), "WhitePaint", .003)
    m.export()

    m = Piece("OfficeChair")   # faces +z
    for i in range(5):
        a = 2 * math.pi * i / 5 + .3
        x, z = .28 * math.sin(a), .28 * math.cos(a)
        m.tube([(0, .11, 0), (x, .075, z)], [.02, .012], "BlackPlastic", 10)
        m.lathe([(0, -.012), (.026, -.012), (.03, 0), (.026, .012), (0, .012)], "BlackPlastic", steps=20, matrix=rot(0, math.degrees(a) + 90, 90, (x, .03, z)))
    m.tube([(0, .1, 0), (0, .43, 0)], .022, "Steel", 16)
    m.cushion((0, .47, 0), (.48, .08, .47), "OfficeMesh", .012, .035, .001)
    m.cushion((0, .82, -.23), (.44, .56, .06), "OfficeMesh", .012, .028, .001, matrix=rot(x=-7, at=(0, .06, .06)))
    for s in (-1, 1):
        m.tube([(s * .24, .45, -.05), (s * .27, .52, -.05), (s * .27, .66, -.03)], .011, "BlackPlastic", 10)
        m.box((s * .27, .675, .03), (.05, .024, .25), "BlackPlastic", .01, 3)
    m.solid((0, .47, 0), (.48, .08, .47))
    m.solid((0, .8, -.26), (.44, .56, .07))
    m.solid((0, .22, 0), (.1, .4, .1))
    m.export()

    m = Piece("FilingCabinet")
    m.block((0, .53, 0), (.42, 1.04, .52), "Cabinet", .006)
    for i in range(3):
        m.box((0, .2 + .335 * i, -.266), (.4, .32, .014), "Cabinet", .005)
        m.box((0, .29 + .335 * i, -.28), (.14, .018, .02), "Steel", .004)
        m.box((0, .24 + .335 * i, -.2745), (.09, .035, .002), "Paper", 0)
    m.export()

    m = Piece("Corkboard")
    m.box((0, 0, 0), (1.1, .7, .02), "Oak", .004)
    m.box((0, 0, -.008), (1.04, .64, .012), "Cork", 0)
    m.picture((-.26, .02, -.0155), .34, .44, "PrintEmployee")
    for x, y, a, c in ((.08, .15, 4, "Paper"), (.33, .16, -5, "FeltYellow"), (.1, -.13, -7, "FeltPink"), (.36, -.12, 6, "Paper")):
        m.box((0, 0, 0), (.18, .2, .0015), c, 0, matrix=rot(0, 0, a, (x, y, -.0155)))
        m.lathe([(0, 0), (.006, 0), (.006, .008), (0, .01)], "RedPlastic", steps=14, matrix=rot(-90, at=(x, y + .08, -.016)))
    m.export()


# ---------- Bathroom ----------

def bathroom_furniture():
    m = Piece("Bathtub")   # long side along x, tap at +x
    n = 64

    def ring(w, d, y, power=4.5):
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            c, s = math.cos(a), math.sin(a)
            k = (abs(c) ** power + abs(s) ** power) ** (-1 / power)
            pts.append(m.bm.verts.new((w / 2 * c * k, y, d / 2 * s * k)))
        return pts
    rings = [ring(1.62, .70, 0), ring(1.68, .74, .1), ring(1.72, .78, .5), ring(1.76, .82, .555), ring(1.75, .81, .575), ring(1.68, .74, .578), ring(1.6, .66, .55), ring(1.5, .58, .3), ring(1.36, .48, .16), ring(1.2, .36, .13)]
    faces = [m.bm.faces.new((a[i], a[(i + 1) % n], b_[(i + 1) % n], b_[i])) for a, b_ in zip(rings, rings[1:]) for i in range(n)]
    faces += [m.bm.faces.new(rings[0]), m.bm.faces.new(rings[-1])]
    m.finish(faces, "Porcelain")
    water = m.bm.faces.new(ring(1.55, .62, .42))
    m.finish(m.two_sided([water]), "Water", False)
    m.tube([(.72, .57, .0), (.72, .72, .0), (.7, .75, 0), (.6, .75, 0), (.58, .73, 0)], .013, "Steel", 14)
    for z in (-.1, .1):
        m.lathe([(0, .575), (.02, .575), (.022, .61), (.012, .63), (0, .632)], "Steel", (.74, 0, z), 20)
    for s in (-1, 1):
        m.solid((0, .29, s * .37), (1.74, .57, .06))
        m.solid((s * .85, .29, 0), (.06, .57, .8))
    m.solid((0, .1, 0), (1.7, .1, .74))
    m.export()

    m = Piece("Toilet")
    m.cushion((0, .68, .24), (.38, .38, .17), "Porcelain", .006, .04, 0)
    m.lathe([(0, 0), (.13, 0), (.11, .14), (.17, .33), (.19, .385), (.19, .4), (0, .4)], "Porcelain", (0, 0, -.06), 44)
    m.lathe([(0, .402), (.19, .402), (.195, .412), (.185, .425), (0, .428)], "WhitePlastic", (0, 0, -.06), 44)
    m.box((0, .2, .12), (.22, .4, .22), "Porcelain", .05, 5)
    m.lathe([(0, .87), (.018, .87), (.018, .876), (0, .878)], "Steel", (0, 0, .24), 24)
    m.solid((0, .21, 0), (.36, .43, .5))
    m.solid((0, .67, .24), (.38, .4, .17))
    m.export()

    m = Piece("Vanity")
    m.block((0, .45, 0), (.8, .66, .44), "Oak", .005)
    m.block((0, .8, -.005), (.82, .05, .47), "Porcelain", .008, 3)
    m.lathe([(0, .826), (.17, .826), (.165, .83), (0, .83)], "SinkShadow", (0, 0, -.03), 40)
    m.lathe([(.165, .825), (.18, .825), (.186, .835), (.178, .842), (.166, .836)], "Porcelain", (0, 0, -.03), 40)
    for x in (-.2, .2):
        m.box((x, .45, -.223), (.385, .62, .014), "Oak", .004, grain=1)
        m.tube([(x * .2, .5, -.23), (x * .2, .5, -.25), (x * .2, .6, -.25), (x * .2, .6, -.23)], .005, "BlackMetal", 12)
    m.tube([(0, .82, .17), (0, 1.0, .17), (0, 1.03, .14), (0, 1.03, .04), (0, 1.0, .02)], .011, "Steel", 14)
    m.solid((0, .93, .16), (.04, .2, .04))
    m.export()

    m = Piece("WashingMachine")
    m.block((0, .43, 0), (.6, .85, .56), "WhitePlastic", .012, 4)
    m.box((0, .78, -.284), (.58, .11, .014), "WhitePlastic", .005)
    m.lathe([(.15, 0), (.19, 0), (.2, .02), (.17, .034), (.15, .02)], "Steel", steps=48, matrix=rot(-90, at=(0, .42, -.28)))
    m.lathe([(0, .0), (.155, .0), (.12, .022), (0, .032)], "BlackGlass", steps=48, matrix=rot(-90, at=(0, .42, -.28)))
    m.lathe([(0, 0), (.026, 0), (.024, .02), (0, .02)], "Steel", steps=28, matrix=rot(-90, at=(.12, .78, -.291)))
    m.box((-.05, .78, -.2915), (.1, .035, .002), "ClockGlow", 0)
    m.export()

    m = Piece("BathMat")
    m.cushion((0, .012, 0), (.8, .024, .5), "Towel", .002, .01, .002)
    m.export()

    m = Piece("TowelRail")
    for y in (0, .35):
        m.tube([(-.3, y, 0), (-.3, y, -.07), (.3, y, -.07), (.3, y, 0)], .008, "Steel", 12)
    m.cushion((-.05, .13, -.075), (.42, .5, .035), "Towel", .004, .014, .006)
    m.cushion((.02, -.17, -.075), (.36, .42, .03), "Cushion", .004, .012, .006)
    m.export()


# ---------- More things to knock over ----------

def props():
    m = Piece("TableLamp")
    m.lathe(curve([(.05, 0), (.052, .01), (.075, .06), (.06, .12), (.022, .165), (.012, .2)]) + [(0, .2)], "CeramicBlue", steps=40)
    m.lathe([(.055, .335), (.1, .19), (.103, .19), (.058, .337)], "LampLinen", steps=48)
    m.lathe([(0, .2), (.018, .21), (.028, .25), (0, .28)], "Bulb", steps=20)
    m.export()

    m = Piece("FloorLamp")
    m.lathe([(0, 0), (.14, 0), (.14, .015), (.02, .025), (0, .025)], "BlackMetal", steps=40)
    m.tube([(0, .02, 0), (0, 1.32, 0)], .01, "BlackMetal", 12)
    m.lathe([(.12, 1.58), (.19, 1.28), (.193, 1.28), (.123, 1.582)], "LampLinen", steps=48)
    m.lathe([(0, 1.32), (.02, 1.34), (.03, 1.38), (0, 1.42)], "Bulb", steps=20)
    m.export()

    m = Piece("BigPlant")
    vessel(m, [(.13, 0), (.14, .005), (.18, .3), (.185, .32)], .012, "CeramicWhite", .02)
    m.lathe([(0, .28), (.17, .28), (0, .295)], "Soil", steps=32)
    for i in range(5):
        a = i * 1.3
        m.tube([(.03 * math.cos(a), .28, .03 * math.sin(a)), (.06 * math.cos(a), .7, .06 * math.sin(a)), (.12 * math.cos(a), 1.05 + .06 * i, .12 * math.sin(a))], [.012, .009, .005], "Walnut", 8)
        for k in range(8):
            t = .3 + .09 * k
            r = .04 + .09 * t
            leaf(m, .30, .075, rot(0, k * 137 + i * 60, 0, (r * math.cos(a), .28 + (.8 + .06 * i) * t, r * math.sin(a))), 38)
    m.export()

    m = Piece("AlarmClock")
    m.lathe([(0, -.022), (.044, -.022), (.047, -.016), (.047, .016), (.044, .022), (0, .022)], "RedPlastic", steps=40, matrix=rot(-90, at=(0, .06, 0)))
    m.lathe([(0, 0), (.039, 0), (.039, .001), (0, .001)], "Paper", steps=36, matrix=rot(-90, at=(0, .06, -.0225)))
    m.box((.0, .072, -.0245), (.003, .026, .001), "BlackPlastic", 0)
    m.box((.011, .06, -.0245), (.02, .003, .001), "BlackPlastic", 0)
    for s in (-1, 1):
        m.lathe([(0, .012), (.012, .009), (.021, 0), (0, 0)], "Steel", steps=24, matrix=rot(0, 0, -s * 28, (s * .028, .103, 0)))
        m.tube([(s * .02, .025, 0), (s * .034, 0, 0)], .004, "Steel", 8)
    m.export()

    m = Piece("PhotoFrame")
    m.box((0, .1, 0), (.15, .2, .014), "Brass", .003, matrix=rot(x=9))
    m.picture((0, .1, -.0085), .125, .172, "PrintWanted")
    f = [f for f in m.bm.faces if f[m.keep] == 1]
    bmesh.ops.transform(m.bm, matrix=rot(x=9), verts=list({v for q in f for v in q.verts}))
    m.box((0, .06, .045), (.05, .13, .003), "BlackPlastic", 0, matrix=rot(x=-14))
    m.export()

    m = Piece("Monitor")
    m.box((0, .3, 0), (.62, .37, .03), "BlackPlastic", .006)
    m.picture((0, .303, -.0156), .6, .34, "WorkScreen")
    m.box((0, .12, .035), (.05, .24, .02), "BlackPlastic", .006)
    m.box((0, .007, .02), (.24, .014, .18), "BlackPlastic", .005)
    m.export()

    m = Piece("Keyboard")
    m.box((0, .009, 0), (.42, .016, .135), "BlackPlastic", .004)
    for r in range(5):
        for c in range(14):
            m.box((-.188 + .029 * c, .0195, .046 - .0235 * r), (.0245, .007, .019), "RedPlastic" if (r, c) == (0, 0) else "Rubber", .0015, 1)
    m.export()

    m = Piece("DeskLamp")
    m.lathe([(0, 0), (.075, 0), (.075, .018), (0, .022)], "FeltYellow", steps=36)
    m.tube([(0, .02, 0), (0, .22, .1), (0, .4, -.04)], .007, "BlackMetal", 10)
    m.lathe([(0, .02), (.02, .015), (.055, -.07), (.052, -.07), (.017, .01), (0, .012)], "FeltYellow", steps=36, matrix=rot(24, at=(0, .4, -.05)))
    m.lathe([(0, -.02), (.018, -.035), (.012, -.056), (0, -.06)], "Bulb", steps=20, matrix=rot(24, at=(0, .4, -.05)))
    m.export()

    m = Piece("PaperStack")
    for i in range(12):
        m.box((0, 0, 0), (.21, .0045, .297), "Paper", 0, matrix=rot(0, rnd.uniform(-7, 7), 0, (rnd.uniform(-.006, .006), .003 + .005 * i, 0)))
    m.export()

    m = Piece("PenCup")
    vessel(m, [(.036, 0), (.038, .003), (.038, .1)], .003, "CushionDark", .006, 32)
    for i, c in enumerate(("BookRed", "BookNavy", "BookMustard", "Oak", "BookGreen")):
        a = i * 1.26
        m.tube([(.01 * math.cos(a), .008, .01 * math.sin(a)), (.032 * math.cos(a), .16 + .008 * i, .032 * math.sin(a))], .0036, c, 6)
    m.export()

    m = Piece("Globe")
    m.lathe([(0, 0), (.07, 0), (.07, .012), (.012, .02), (.01, .06), (0, .06)], "Walnut", steps=36)
    m.lathe([(0, -.105)] + [(.105 * math.sin(a), -.105 * math.cos(a)) for a in np.linspace(.05, math.pi - .05, 24)] + [(0, .105)], "GlobeMap", steps=48, matrix=rot(0, 0, 23, (0, .185, 0)))
    m.tube([(.12 * math.sin(a), .185 - .12 * math.cos(a), 0) for a in np.linspace(-.1, 2.75, 24)], .004, "Brass", 8)
    m.export()

    m = Piece("YarnBall")
    for k in range(26):
        t = rot(rnd.uniform(0, 360), rnd.uniform(0, 360), 0, (0, .055, 0))
        r = rnd.uniform(.045, .052)
        o = rnd.uniform(-.02, .02)
        q = math.sqrt(max(r * r - o * o, 1e-6))
        m.tube([(q * math.cos(a), o, q * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)], .0042, "FeltPink", 6, matrix=t)
    m.lathe([(0, -.044)] + [(.044 * math.sin(a), -.044 * math.cos(a)) for a in np.linspace(.1, math.pi - .1, 12)] + [(0, .044)], "FeltPink", (0, .055, 0), 20)
    m.export()

    m = Piece("ToyMouse")
    m.cushion((0, .024, 0), (.045, .045, .09), "Rubber", .006, .021, 0, cuts=8)
    for s in (-1, 1):
        m.lathe([(0, 0), (.012, 0), (.012, .003), (0, .003)], "FeltPink", steps=16, matrix=rot(-70, 0, 0, (s * .016, .048, -.022)))
    m.tube([(0, .02, .044), (.012, .012, .075), (-.006, .008, .11)], .0022, "FeltPink", 6)
    m.export()

    m = Piece("TreatJar")
    vessel(m, curve([(.045, 0), (.05, .005), (.052, .08), (.045, .11), (.045, .12)]), .003, "Glass", .006, 40)
    m.lathe([(0, .12), (.049, .12), (.049, .138), (0, .142)], "RedPlastic", steps=36)
    for i in range(26):
        a, y = i * 2.4, .012 + .0032 * i
        m.box((.03 * math.cos(a) * (.5 + .5 * (i % 3) / 2), y, .03 * math.sin(a)), (.014, .01, .008), "Cookie", .003, 1, matrix=None)
    m.export()

    m = Piece("ToiletRolls")
    for i in range(3):
        m.lathe([(.02, .102 * i), (.056, .102 * i), (.058, .102 * i + .004), (.058, .102 * i + .094), (.056, .102 * i + .098), (.02, .102 * i + .098)], "Paper", steps=36)
    m.export()

    for name, mat, cap in (("Shampoo", "FeltTeal", "WhitePlastic"), ("SoapPump", "CushionDark", "BlackPlastic")):
        m = Piece(name)
        m.lathe([(0, 0), (.032, 0), (.034, .004), (.034, .14), (.014, .158), (.014, .17), (0, .17)], mat, steps=36)
        m.lathe([(0, .17), (.017, .17), (.017, .19), (0, .192)], cap, steps=24)
        if name == "SoapPump":
            m.tube([(0, .19, 0), (0, .21, 0), (0, .212, -.04)], .005, cap, 8)
        m.export()

    m = Piece("ToothbrushCup")
    vessel(m, [(.03, 0), (.034, .003), (.036, .095)], .003, "CeramicWhite", .006, 32)
    for a, c in ((.4, "RedPlastic"), (2.6, "FeltTeal")):
        m.tube([(.008 * math.cos(a), .008, .008 * math.sin(a)), (.036 * math.cos(a), .18, .036 * math.sin(a))], .0036, c, 8)
    m.export()

    m = Piece("Perfume")
    m.box((0, .035, 0), (.06, .07, .028), "AmberPlastic", .006, 3)
    m.lathe([(0, .07), (.01, .07), (.01, .08), (.013, .08), (.013, .1), (0, .1)], "Brass", steps=24)
    m.export()

    m = Piece("LaundryBasket")
    vessel(m, [(.17, 0), (.18, .01), (.21, .42), (.215, .44)], .012, "Wicker", .02, 40)
    m.cushion((.02, .42, 0), (.34, .12, .32), "CushionDark", .03, .05, .03)
    m.cushion((-.05, .46, .04), (.24, .09, .22), "BookNavy", .03, .04, .03)
    m.export()

    m = Piece("FruitBowl")
    vessel(m, curve([(.05, 0), (.055, .006), (.1, .04), (.14, .085)]), .005, "Oak", .008, 44)
    for i, (x, z, c) in enumerate(((-.05, .02, "BookRed"), (.04, .05, "BookRed"), (.02, -.05, "FeltYellow"), (-.02, .0, "BookMustard"), (.06, -.01, "BookGreen"))):
        y = .07 + (.045 if i == 3 else 0)
        m.lathe([(0, -.03), (.02, -.036), (.037, -.01), (.036, .014), (.018, .033), (0, .026)], c, (x, y, z), 24)
    m.export()

    m = Piece("WineBottle")
    m.lathe([(0, 0), (.036, 0), (.038, .004), (.038, .18), (.03, .21), (.0145, .24), (.0145, .3), (0, .3)], "WineGlass", steps=36)
    m.lathe([(.0384, .06), (.0388, .06), (.0388, .15), (.0384, .15)], "Paper", steps=36)
    m.export()

    m = Piece("KeyBowl")
    vessel(m, curve([(.035, 0), (.04, .004), (.07, .025), (.085, .045)]), .004, "CeramicBlue", .006, 40)
    m.lathe([(.012, .03), (.016, .03), (.016, .033), (.012, .033)], "Steel", (.01, 0, .01), 20)
    m.box((-.02, .032, 0), (.045, .003, .012), "Brass", .001, 1)
    m.export()


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for job in (house, door_leaf, fire_escape, city, tv_unit, armchair, island, stool, fridge, oven_tower, hood, hall_furniture, bed, bedroom_furniture, cat_tree,
                climbing_wall, cat_room_furniture, study_furniture, bathroom_furniture, props):
        job()
    num = lambda v: " ".join(f"{x:.4g}" for x in v)
    (DATA / "Walls.txt").write_text("\n".join(f"{num(c)}|{num(s)}" for c, s in walls) + "\n")
    (DATA / "Colliders.txt").write_text("\n".join(f"{n}|{num(c)}|{num(s)}" for n, c, s in solids) + "\n")
    print(len(walls), "wall boxes,", len(solids), "furniture boxes")
