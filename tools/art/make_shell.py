"""Turns plan.py into the apartment itself: floors, walls, ceilings, windows, doors, trim and what is screwed to them.

make_house.py runs this. Coordinates are Unity's: x right, y up, z forward, in metres.
"""
import math

import numpy as np

from make_models import rot
from plan import BEAMS, COLUMNS, DOORS, HEIGHT, LOW, ROOMS, WALLS, outside

# Paint and tiles: room -> (material, from, to)
FINISH = {
    "Primary bedroom": [("WallBed", 0, HEIGHT)],
    "Cat room": [("WallCat", 0, HEIGHT)],
    "Study": [("WallStudy", 0, HEIGHT)],
    "Hall bath": [("Tiles", 0, 1.2), ("WallBath", 1.2, LOW)],
    "Primary bath": [("Terrazzo", 0, 1.2), ("Wall", 1.2, LOW)],
}
WET = ("Hall bath", "Primary bath", "Laundry")


class Run:
    """Places boxes along one wall of the plan. "off" is the distance from its centre line."""

    def __init__(self, axis, at, thick):
        self.axis, self.at, self.thick = axis, at, thick

    def spot(self, a, b, y0, y1, t, off=0.0):
        c, s = ((a + b) / 2, (y0 + y1) / 2, self.at + off), (b - a, y1 - y0, t)
        return (c, s) if self.axis == "x" else ((c[2], c[1], c[0]), (s[2], s[1], s[0]))

    def box(self, m, a, b, y0, y1, t, off, mat, bevel=.003, segments=2):
        if b - a > .002 and y1 - y0 > .002:
            m.box(*self.spot(a, b, y0, y1, t, off), mat, bevel, segments, grain=0 if self.axis == "x" else 2)


def rooms_beside(run, side):
    """The rooms on one side of a wall, with the stretch of wall they own."""
    p = run.at + side * (run.thick / 2 + .03)
    for name, (x0, x1, z0, z1, ceiling, _, _) in ROOMS.items():
        along, across = ((x0, x1), (z0, z1)) if run.axis == "x" else ((z0, z1), (x0, x1))
        if across[0] <= p <= across[1]:
            yield name, along, ceiling


def build(Piece, walls):
    m, panes, frosted, inner = Piece("House"), Piece("WindowPanes"), Piece("FrostedPanes"), Piece("PartitionPanes")

    def solid(spot, kind="wall"):
        walls.append((*spot, kind))

    for name, (x0, x1, z0, z1, ceiling, floor, _) in ROOMS.items():
        m.box(((x0 + x1) / 2, -.05, (z0 + z1) / 2), (x1 - x0, .1, z1 - z0), floor, 0)
        m.box(((x0 + x1) / 2, ceiling + .05, (z0 + z1) / 2), (x1 - x0 + .1, .1, z1 - z0 + .1), "Ceiling", 0)

    for axis, at, start, end, thick, holes in WALLS:
        run, cuts = Run(axis, at, thick), sorted(holes)
        spans, x = [], start
        for a, b, y0, y1, kind in cuts:
            spans += [(x, a, 0, HEIGHT), (a, b, 0, y0), (a, b, y1, HEIGHT)]
            x = b
        spans = [s for s in spans + [(x, end, 0, HEIGHT)] if s[1] - s[0] > .002 and s[3] - s[2] > .002]
        out = (1 if at > 0 else -1) if outside(WALLS[0]) and thick > .3 else 0
        for a, b, y0, y1 in spans:
            solid(run.spot(a, b, y0, y1, thick))
            if out:   # plaster inside, brick on the street
                run.box(m, a, b, y0, y1, thick - .06, -out * .03, "Wall", 0)
                run.box(m, a, b, y0, y1, .06, out * (thick / 2 - .03), "Brick", 0)
            else:
                run.box(m, a, b, y0, y1, thick, 0, "Wall", 0)

        for side in (1, -1):
            for room, (lo, hi), ceiling in rooms_beside(run, side):
                for a, b, y0, y1 in spans:
                    a, b = max(a, lo), min(b, hi)
                    for mat, low, high in FINISH.get(room, []):
                        if mat != "Wall":
                            run.box(m, a, b, max(y0, low), min(y1, high, ceiling), .008, side * (thick / 2 + .004), mat, 0)
                        if low > 0:   # a slim metal edge on top of the tiles
                            run.box(m, a, b, max(y0, low - .006), min(y1, low + .004), .014, side * (thick / 2 + .007), "BlackMetal", .001)
                    if y0 == 0 and room not in WET:   # flat baseboards
                        run.box(m, a, b, 0, .125, .014, side * (thick / 2 + (.013 if room in FINISH else .007)), "WhitePaint", .002)

        for a, b, y0, y1, kind in cuts:
            if y0 == 0:
                threshold(m, run, a, b, kind)
            if kind in ("steel", "sash", "frosted"):
                window(m, frosted if kind == "frosted" else panes, run, a, b, y0, y1, kind, out)
                solid(run.spot(a, b, y0, y1, .09, out * .07))
            elif kind == "glazed":
                partition(m, inner, run, a, b, y1, solid)
            elif kind in ("door", "flap", "closet"):
                casing(m, run, a, b, y1, kind)
            if kind == "closet" and axis == "x" and at > 0:
                sliding_doors(m, run, a, b, y1, solid)

    posts(m, solid)
    front_door(m)
    fittings(m)
    for piece in (m, panes, frosted, inner):
        piece.export()


def threshold(m, run, a, b, kind):
    """The strip of floor inside an opening. Wet rooms get a marble saddle, as they do in every New York bathroom."""
    names = [n for side in (1, -1) for n, (lo, hi), _ in rooms_beside(run, side) if lo - .01 <= (a + b) / 2 <= hi + .01]
    wet, cat = any(n in WET for n in names), "Cat room" in names
    c, s = run.spot(a, b, -.1, 0, run.thick)
    m.box(c, s, "Herringbone" if not cat else "Oak", 0)
    if wet and kind == "door":
        m.box(*run.spot(a, b, 0, .012, run.thick + .03), "Quartz", .005, 3)
    elif cat and kind == "door":
        m.box(*run.spot(a, b, 0, .006, .05), "BlackMetal", .002)


def casing(m, run, a, b, top, kind):
    """Flat modern trim around doors, closets and cat flaps."""
    t = run.thick
    if kind == "flap":
        for x in (a + .009, b - .009):
            run.box(m, x - .009, x + .009, 0, top, t + .03, 0, "Oak", .002)
        run.box(m, a, b, top - .018, top, t + .03, 0, "Oak", .002)
        for side in (1, -1):
            off = side * (t / 2 + .014)
            run.box(m, a - .035, a, 0, top + .035, .026, off, "Oak", .004)
            run.box(m, b, b + .035, 0, top + .035, .026, off, "Oak", .004)
            run.box(m, a, b, top, top + .035, .026, off, "Oak", .004)
        return
    for x in (a + .009, b - .009):
        run.box(m, x - .009, x + .009, 0, top, t + .02, 0, "WhitePaint", .002)
    run.box(m, a, b, top - .018, top, t + .02, 0, "WhitePaint", .002)
    for side in (1, -1):
        off = side * (t / 2 + .013)
        run.box(m, a - .07, a + .002, 0, top + .07, .022, off, "WhitePaint", .002)
        run.box(m, b - .002, b + .07, 0, top + .07, .022, off, "WhitePaint", .002)
        run.box(m, a + .002, b - .002, top - .002, top + .07, .022, off, "WhitePaint", .002)


def window(m, panes, run, a, b, y0, y1, kind, out):
    """Black steel windows set deep in the wall, with room for a cat on the sill."""
    off, black = out * .07, "BlackMetal"
    for q in ((a, a + .04, y0, y1), (b - .04, b, y0, y1), (a, b, y0, y0 + .04), (a, b, y1 - .04, y1)):
        run.box(m, *q, .07, off, black, .003)
    units = max(1, round((b - a) / .68))
    if kind == "frosted":
        units = 1
    w = (b - a) / units
    glass = "FrostedGlass" if kind == "frosted" else "WindowGlass"
    for i in range(units):
        l, r = a + w * i, a + w * (i + 1)
        if i:
            run.box(m, l - .02, l + .02, y0 + .04, y1 - .04, .07, off, black, .003)
        l, r = max(l + .02, a + .04), min(r - .02, b - .04)
        if kind == "sash":   # double hung: the lower half slides up on the inside
            middle = (y0 + y1) / 2
            for low, high, o in ((y0 + .04, middle + .02, off - out * .022), (middle - .02, y1 - .04, off + out * .018)):
                for q in ((l, l + .035, low, high), (r - .035, r, low, high), (l + .035, r - .035, low, low + .04), (l + .035, r - .035, high - .035, high)):
                    run.box(m, *q, .032, o, black, .003)
                run.box(panes, l + .035, r - .035, low + .04, high - .035, .005, o, glass, 0)
            run.box(m, (l + r) / 2 - .03, (l + r) / 2 + .03, middle + .02, middle + .034, .03, off - out * .03, "Steel", .003)
            continue
        rows = max(2, round((y1 - y0) / .45)) if kind == "steel" else 2
        if i % 2 == 0:   # this one opens, so it has a frame of its own and a handle
            for q in ((l, l + .028, y0 + .04, y1 - .04), (r - .028, r, y0 + .04, y1 - .04), (l + .028, r - .028, y0 + .04, y0 + .068), (l + .028, r - .028, y1 - .068, y1 - .04)):
                run.box(m, *q, .05, off - out * .018, black, .003)
            y = y0 + (y1 - y0) * .42
            run.box(m, r - .02, r - .008, y, y + .11, .014, off - out * .055, "Steel", .003)
        for j in range(1, rows):
            y = y0 + (y1 - y0) * j / rows
            run.box(m, l, r, y - .011, y + .011, .04, off, black, .002)
        run.box(panes, l, r, y0 + .04, y1 - .04, .006, off, glass, 0)
    # Stone sills on both sides
    t = run.thick / 2
    inner, outer = -out * (t + .045), off - out * .035
    lo, hi = sorted((inner, outer))
    run.box(m, a - .03, b + .03, y0 - .03, y0 + .001, abs(inner) - t + .002, -out * (t + .022), "Quartz", .005, 3)
    run.box(m, a, b, y0 - .002, y0 + .001, hi - lo, (hi + lo) / 2, "Quartz", 0)
    run.box(m, a - .08, b + .08, y0 - .1, y0 + .003, t + .06 - .105, out * (.105 + t + .06) / 2, "Cornice", .008)
    run.box(m, a - .15, b + .15, y1, y1 + .2, .03, out * (t + .012), "Cornice", .006)


def partition(m, panes, run, a, b, top, solid):
    """Steel and glass between the study and the living room, with an opening for the double doors."""
    left, right = DOORS[-2][2], DOORS[-1][2]
    black, head = "BlackMetal", 2.09
    for q in ((a, a + .045, 0, top), (b - .045, b, 0, top), (left - .045, left, 0, top), (right, right + .045, 0, top), (a, b, top - .045, top), (a, b, head, head + .04)):
        run.box(m, *q, .055, 0, black, .003)
    middle = (left + right) / 2
    run.box(m, middle - .012, middle + .012, head + .04, top - .045, .035, 0, black, .002)
    for l, r in ((a + .045, left - .045), (right + .045, b - .045)):
        run.box(m, l, r, 0, .26, .03, 0, black, .002)
        for y in (.72, 1.18, 1.64):
            run.box(m, l, r, y - .01, y + .01, .035, 0, black, .002)
        run.box(panes, l, r, .26, top - .045, .006, 0, "WindowGlass", 0)
        solid(run.spot(l - .045, r + .045, 0, top, .06), "glass")
    run.box(panes, left, right, head + .04, top - .045, .006, 0, "WindowGlass", 0)
    solid(run.spot(left, right, head, top, .06), "glass")


def sliding_doors(m, run, a, b, top, solid):
    """Two flush panels. One stands open, which is all a cat needs."""
    w = (b - a) / 2 + .02
    for x, off in ((b - w, .018), (b - w - .12, -.018)):
        run.box(m, x, x + w, .012, top - .03, .026, off, "WhitePaint", .003)
        run.box(m, x + .05, x + .075, .95, 1.25, .004, off + .0145, "BlackMetal", .001)
        run.box(m, x + .05, x + .075, .95, 1.25, .004, off - .0145, "BlackMetal", .001)
        solid(run.spot(x, x + w, 0, top, .03, off))
    run.box(m, a, b, top - .03, top - .018, .08, 0, "BlackMetal", .002)


def posts(m, solid):
    """Columns and beams in the colour of the room they stand in."""
    def cover(x0, x1, z0, z1, y0, y1, skirt):
        m.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0 - .004, y1 - y0, z1 - z0 - .004), "Wall", 0)
        for name, (rx0, rx1, rz0, rz1, ceiling, _, _) in ROOMS.items():
            a, b, c, d = max(x0, rx0), min(x1, rx1), max(z0, rz0), min(z1, rz1)
            if b - a < .02 or d - c < .02:
                continue
            paint = FINISH.get(name, [("Wall", 0, HEIGHT)])[0][0]
            m.box(((a + b) / 2, (y0 + min(y1, ceiling)) / 2, (c + d) / 2), (b - a, min(y1, ceiling) - y0, d - c), paint, .003)
            if skirt:
                m.box(((a + b) / 2, .0625, (c + d) / 2), (b - a + .028, .125, d - c + .028), "WhitePaint", .002)
    for x0, x1, z0, z1 in COLUMNS:
        cover(x0, x1, z0, z1, 0, HEIGHT, True)
        solid((((x0 + x1) / 2, HEIGHT / 2, (z0 + z1) / 2), (x1 - x0, HEIGHT, z1 - z0)))
    for x0, x1, z0, z1, low in BEAMS:
        cover(x0, x1, z0, z1, low, HEIGHT, False)
        solid((((x0 + x1) / 2, (low + HEIGHT) / 2, (z0 + z1) / 2), (x1 - x0, HEIGHT - low, z1 - z0)))


def lever(m, at, t, way=1, metal="BlackMetal"):
    """A lever handle on a round rose, facing -z. "way" is the side it points to."""
    x, y, z = at
    m.lathe([(0, 0), (.026, 0), (.026, .008), (.01, .01), (.01, .045), (0, .046)], metal, steps=28, matrix=t @ rot(-90, at=at))
    m.box((x + way * .052, y, z - .044), (.125, .016, .012), metal, .004, 3, matrix=t)


def front_door(m):
    """Steel, with more locks than strictly needed. It faces +z, into the gallery."""
    name, hinge, z, width, _, _ = DOORS[0]
    x, w = hinge - width / 2, width
    t = rot(y=180, at=(x, 0, z + .012))
    m.box((0, 1.03, 0), (w - .02, 2.06, .04), "DoorPaint", .004, matrix=t)
    for y, h in ((.52, .74), (1.5, .92)):
        for c, s in (((0, y - h / 2, -.021), (w - .26, .016, .008)), ((0, y + h / 2, -.021), (w - .26, .016, .008)),
                     ((-(w - .26) / 2, y, -.021), (.016, h, .008)), (((w - .26) / 2, y, -.021), (.016, h, .008))):
            m.box(c, s, "DoorPaint", .003, matrix=t)
    for s in (-1, 1):
        m.box((s * (w / 2 + .03), 1.065, -.004), (.08, 2.13, .05), "DoorPaint", .003, matrix=t)
    m.box((0, 2.1, -.004), (w + .14, .08, .05), "DoorPaint", .003, matrix=t)
    m.box((0, .008, .01), (w, .016, .09), "Quartz", .004, matrix=t)
    side = w / 2 - .075
    lever(m, (side, 1.0, -.02), t, -1)
    for y in (1.16, 1.29):   # two deadbolts
        m.lathe([(0, 0), (.027, 0), (.027, .012), (.02, .018), (0, .018)], "BlackMetal", steps=28, matrix=t @ rot(-90, at=(side, y, -.02)))
        m.box((side, y, -.045), (.008, .028, .016), "BlackMetal", .002, matrix=t)
    m.lathe([(0, 0), (.012, 0), (.012, .006), (0, .008)], "Steel", steps=20, matrix=t @ rot(-90, at=(0, 1.55, -.02)))
    m.box((side - .04, 1.45, -.028), (.12, .022, .012), "Steel", .003, matrix=t)
    m.tube([(side - .09 - .15 * i / 12, 1.45 - .05 * math.sin(math.pi * i / 12), -.036) for i in range(13)], .004, "Steel", 6, matrix=t)
    # A video intercom, for telling the delivery guy it is open
    t = rot(y=180, at=(x - w / 2 - .27, 1.45, z + .002))
    m.box((0, 0, -.01), (.13, .21, .02), "WhitePlastic", .006, 3, matrix=t)
    m.box((0, .035, -.0205), (.1, .1, .002), "BlackGlass", .001, matrix=t)
    m.box((0, -.065, -.0215), (.03, .03, .004), "ClockGlow", .002, matrix=t)


def fittings(m):
    """Lights, switches, outlets and vents. Nobody notices them, but a room looks wrong without them."""
    spots = {
        "Living room": [(x, z) for x in (1.1, 3.4, 5.2, 6.7) for z in (1.0, 4.3)],
        "Kitchen and dining": [(x, -4.98) for x in (3.2, 4.4, 5.6, 6.8)] + [(3.2, -2.1), (3.2, -.7), (6.9, -2.6)],
        "Gallery": [(1.05, -4.2), (1.05, -2.6), (1.05, -1.0)], "Hall": [(-4.9, -.445), (-3.2, -.445), (-1.4, -.445)],
        "Primary bedroom": [(-7.0, 1.1), (-4.3, 1.1), (-7.0, 4.2), (-4.3, 4.2)], "Study": [(-2.4, 1.6), (-.95, 1.6), (-2.4, 3.9), (-.95, 3.9)],
        "Cat room": [(-4.9, -4.3), (-2.95, -4.3), (-4.9, -2.5), (-2.95, -2.5)], "Primary bath": [(-7.35, -2.15), (-6.4, -2.6), (-7.4, -3.8)],
        "Hall bath": [(-1.05, -1.8), (-1.05, -3.2)], "Laundry": [(-.85, -4.4)], "Dressing": [(-6.7, -.445)],
    }
    for room, points in spots.items():
        y = ROOMS[room][4]
        for x, z in points:
            m.lathe([(.034, y), (.047, y), (.049, y - .004), (.047, y - .006), (.036, y - .004)], "WhitePaint", (x, 0, z), 28)
            m.lathe([(.036, y - .001), (0, y - .0012)], "Downlight", (x, 0, z), 24)
    # Air conditioning slots and smoke detectors
    for x, z, y, along in ((1.05, .02, LOW, "x"), (-2.0, -.95, LOW, "x"), (-6.9, -.95, LOW, "x")):
        m.box((x, y - .003, z), (.9, .008, .07), "WhitePaint", .002)
        for o in (-.014, .014):
            m.box((x, y - .0075, z + o), (.86, .002, .013), "BlackPlastic", 0)
    for x, z, y in ((-4.05, -.445, LOW), (1.05, -3.4, LOW), (4.9, -1.9, HEIGHT)):
        m.lathe([(0, y), (.06, y), (.058, y - .022), (.03, y - .032), (0, y - .032)], "WhitePlastic", (x, 0, z), 32)
        m.box((x + .03, y - .0325, z), (.006, .002, .006), "RedPlastic", 0)
    # Exhaust grilles in the bathrooms
    for x, z in ((-.55, -2.3), (-6.35, -3.2)):
        m.box((x, LOW - .004, z), (.24, .01, .24), "WhitePlastic", .003)
        for i in range(8):
            m.box((x, LOW - .0098, z - .084 + .024 * i), (.2, .002, .009), "SinkShadow", 0)
    # Switches at 1.10 m, outlets at 0.32 m: where, and which way they face
    north, south, east, west = 0, 180, 90, -90   # the wall they hang on
    plates = [(2.02, 1.1, .306, south), (-4.5, 1.1, .312, south), (-1.88, 1.1, .312, south), (-3.32, 1.1, -1.202, north), (-1.32, 1.42, -1.202, north), (2.094, 1.1, -4.72, east),
              (-7.12, 1.42, -1.202, north), (.006, 1.1, -3.98, west), (2.226, 1.1, -2.9, west), (-.126, 1.1, -1.12, east), (.006, 1.1, 1.9, west),
              (.006, .32, 1.92, west), (2.95, .32, 4.994, north), (-7.928, .32, 1.35, west), (-7.928, .32, 4.45, west), (-3.232, .32, 2.0, east), (-3.206, .32, 1.95, west),
              (-.134, .32, 1.3, east), (2.226, .32, -.25, west), (7.594, .32, -3.2, east), (-2.112, .32, -3.2, east), (-3.9, .32, .174, north), (2.094, .32, -3.0, east)]
    for x, y, z, turn in plates:
        t = rot(y=turn, at=(x, y, z))
        m.box((0, 0, 0), (.075, .118, .008), "WhitePlastic", .003, matrix=t)
        if y > 1:
            m.box((0, 0, -.0055), (.034, .068, .005), "WhitePlastic", .002, matrix=t)
            continue
        for o in (-.027, .027):
            m.box((0, o, -.0045), (.032, .036, .003), "WhitePlastic", .001, matrix=t)
            for q in (-.007, .007):
                m.box((q, o + .004, -.0062), (.002, .009, .001), "BlackPlastic", 0, matrix=t)
    # A thermostat that is never set the way either of them wants it
    t = rot(y=north, at=(-3.62, 1.45, .172))
    m.lathe([(0, 0), (.042, 0), (.042, .016), (.036, .02), (0, .02)], "Steel", steps=40, matrix=t @ rot(-90))
    m.lathe([(0, 0), (.034, 0), (0, .001)], "BlackGlass", steps=36, matrix=t @ rot(-90, at=(0, 0, -.0202)))
    m.box((0, 0, -.022), (.022, .012, .001), "ClockGlow", 0, matrix=t)
    # Steam risers: every old building has them, painted over once a decade
    for x, z, y in ((-2.18, -5.11, HEIGHT), (-7.86, -1.27, LOW)):
        m.tube([(x, 0, z), (x, y, z)], .03, "RadiatorPaint", 18)
        for h in (.004, y - .02):
            m.lathe([(.03, h), (.055, h), (.05, h + .016), (.03, h + .018)], "RadiatorPaint", (x, 0, z), 24)


def doors(Piece):
    """Door leaves. The hinge is at the origin and the leaf runs towards -z. plan.py says where they go and how far they stand open."""
    for name, w in (("DoorLeaf", .85), ("DoorLeafSmall", .75)):
        m = Piece(name)
        m.solid((0, 1.03, -w / 2), (.04, 2.04, w))
        m.box((0, 1.03, -w / 2), (.018, 1.86, w - .16), "WhitePaint", .001)
        for z in (-.055, -w + .055):
            m.box((0, 1.03, z), (.04, 2.04, .11), "WhitePaint", .003)
        for y, h in ((.12, .22), (1.0, .11), (1.985, .13)):
            m.box((0, y, -w / 2), (.04, h, w - .22), "WhitePaint", .003)
        for s in (-1, 1):
            lever(m, (0, 0, 0), rot(y=-90 * s, at=(s * .02, 1.0, -w + .06)), -s)
        for y in (.24, 1.03, 1.82):
            m.lathe([(0, y - .045), (.007, y - .045), (.007, y + .045), (0, y + .045)], "BlackMetal", (.024, 0, .003), 14)
        m.export()

    m = Piece("GlassDoor")   # one of the pair between the study and the living room
    w, top = .67, 2.07
    m.solid((0, top / 2, -w / 2), (.04, top, w))
    for z in (-.022, -w + .022):
        m.box((0, top / 2, z), (.036, top - .02, .044), "BlackMetal", .003)
    m.box((0, .14, -w / 2), (.026, .24, w - .088), "BlackMetal", .002)
    m.box((0, top - .032, -w / 2), (.036, .044, w - .088), "BlackMetal", .003)
    for y in (.72, 1.18, 1.64):
        m.box((0, y, -w / 2), (.03, .02, w - .088), "BlackMetal", .002)
    for s in (-1, 1):
        m.tube([(s * .018, .98, -w + .06), (s * .055, .98, -w + .06), (s * .055, 1.3, -w + .06), (s * .018, 1.3, -w + .06)], .008, "BlackMetal", 12)
    m.export()
    m = Piece("GlassDoorPanes")
    m.box((0, (.26 + top - .054) / 2, -w / 2), (.006, top - .054 - .26, w - .088), "WindowGlass", 0)
    m.export()


def door_list():
    """Lines for Doors.txt: model, position, angle."""
    for name, x, z, width, _, now in DOORS[1:]:
        for model in (["GlassDoor", "GlassDoorPanes"] if name.startswith("Study,") else ["DoorLeaf" if width > .8 else "DoorLeafSmall"]):
            yield f"{model}|{x:.4g} 0 {z:.4g}|{(now + 180) % 360:g}"
