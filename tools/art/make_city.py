"""What the windows look out on: the street with its fire escape, the city, and the light court behind the house.

make_house.py runs this. Coordinates are Unity's, with the floor of the apartment at y = 0 and the street 21 m below.
"""
import math

import numpy as np

from make_models import rot

STREET = -21.0


def fire_escape(Piece):
    """Outside the dining room window, down to the street like in every film."""
    m = Piece("FireEscape")
    x0, x1, z0, z1 = 7.96, 9.0, -2.45, .85
    mid = (z0 + z1) / 2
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
        for x in (x0 + .42, x0 + .94):
            m.box((0, 0, 0), (.03, .12, 3.98), "RustyBlack", 0, matrix=rot(x=53.4, at=(x, level + 1.6, mid)))
        for i in range(13):
            t = (i + .5) / 13
            m.box((x0 + .68, level + 3.2 * t, mid + 1.19 - 2.38 * t), (.5, .02, .17), "RustyBlack", 0)
    m.export()


def city(Piece):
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
    for near, far, depth, lo, hi in ((21, 0, 15, -15, 0), (54, 1, 18, -9, 15)):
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
                p += w + (0 if r.random() < .7 else 3 * r.randint(1, 3))
    # Hazy towers in the distance
    for i in range(150):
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


def court(Piece):
    """The light court behind the house: the other wing, the blank wall of the elevator shaft and everybody's air conditioners."""
    import random
    r = random.Random(4)
    m = Piece("Court")

    def wall(x0, x1, z0, z1, top, mat):
        m.box(((x0 + x1) / 2, (top + STREET) / 2, (z0 + z1) / 2), (x1 - x0, top - STREET, z1 - z0), mat, 0)
        m.box(((x0 + x1) / 2, top + .1, (z0 + z1) / 2), (x1 - x0 + .3, .25, z1 - z0 + .3), "Cornice", 0)
    wall(-19, 8, -20, -13.8, 6.3, "FacadeTan")        # the wing across the court
    wall(-20, -13.4, -14, 5.3, 9.3, "FacadeRed")      # the wing on the left
    wall(-13.4, -8.2, -4.6, 5.3, 9.3, "FacadeRed")    # the neighbours on our own floor
    wall(-1.94, 2.09, -14, -5.21, 9.3, "Brick")       # stairs and elevator
    wall(2.09, 7.94, -14, -6.55, 3.4, "FacadeTan")
    m.box((-6, STREET + .05, -9.5), (16, .1, 10), "Asphalt", 0)
    for i in range(16):
        x, y = -13 + 3 * r.randint(0, 3) + 1.5, STREET + 3 * r.randint(2, 8) + 1.02
        m.box((x, y, -13.68), (.66, .42, .42), "WhitePlastic", .02, 1)
        m.box((x, y, -13.46), (.56, .32, .01), "SinkShadow", 0)
    # Laundry on a line
    m.tube([(-12.6, 1.5, -6.0), (-7.4, 1.35, -9.8), (-2.0, 1.55, -13.6)], .012, "BlackPlastic", 6)
    for i, c in enumerate(("BookRed", "Paper", "FeltTeal", "Paper", "BookNavy", "Cushion", "FeltPink")):
        t = .22 + .075 * i
        m.box((0, 0, 0), (.42 if i % 3 else .7, .62 if i % 2 else .85, .012), c, .002, 1, matrix=rot(y=36, at=(-12.6 + 10.6 * t, 1.02, -6.0 - 7.6 * t)))
    m.tube([(-9.1, STREET, -13.72), (-9.1, 6.2, -13.72)], .06, "RustyBlack", 10)
    m.export()
