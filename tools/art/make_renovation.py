"""What the renovation brought in: the open kitchen, the fireplace wall, closets that work, a walk-in shower and new rugs.

make_house.py runs this and writes the collision boxes. Coordinates are Unity's: x right, y up, z forward, in metres.
Every piece stands with its back towards +z and its front towards -z.
"""
import math

import numpy as np
from mathutils import Vector, noise

from make_models import book, rnd, rot
from plan import LOW


def handle(m, x, y, z, long, upright=False):
    """A slim black bar on two feet."""
    h = long / 2
    a, b = ((x, y - h, z), (x, y + h, z)) if upright else ((x - h, y, z), (x + h, y, z))
    m.tube([(a[0], a[1], z), (a[0], a[1], z - .028), (b[0], b[1], z - .028), (b[0], b[1], z)], .0052, "BlackMetal", 10)


def slab(m, x, y, w, h, z, mat, pull=None):
    """A flat cabinet front. "pull" is (dx, dy, upright)."""
    m.box((x, y, z), (w - .005, h - .005, .02), mat, .0018, 2, grain=1)
    if pull:
        handle(m, x + pull[0], y + pull[1], z - .01, .2 if w > .5 or pull[2] else .13, pull[2])


# ---------- Kitchen ----------

def kitchen(Piece):
    """4.34 m along one wall: coffee corner, range, sink and dishwasher. The refrigerator stands at the +x end."""
    m = Piece("Kitchen")
    low, high = "Cabinet", "CabinetWhite"
    for x0, x1 in ((-2.17, -.42), (.34, .79), (1.57, 2.17)):
        m.box(((x0 + x1) / 2, .485, .03), (x1 - x0, .75, .56), low, .002)
        m.solid(((x0 + x1) / 2, .43, .0), (x1 - x0, .86, .62))
    m.box((1.18, .39, .03), (.78, .56, .56), low, .002)
    m.solid((1.18, .34, .0), (.78, .68, .62))
    for x0, x1 in ((-2.17, -.42), (.34, 2.17)):
        m.box(((x0 + x1) / 2, .055, .05), (x1 - x0, .11, .5), "BlackPlastic", .001)
    # Quartz counter with a sink cut into it, and the same slab up the wall
    for c, s in (((-1.295, .88, -.0125), (1.75, .04, .665)), ((.585, .88, -.0125), (.49, .04, .665)), ((1.85, .88, -.0125), (.64, .04, .665)),
                 ((1.18, .88, -.2875), (.70, .04, .115)), ((1.18, .88, .245), (.70, .04, .15))):
        m.box(c, s, "Quartz", .003)
        m.solid(c, s)
    m.box((0, 1.17, .313), (4.34, .54, .014), "Quartz", 0)
    m.box((1.45, 1.93, .316), (1.44, 1.0, .008), "Quartz", 0)
    for y0, h in ((.755, .2), (.505, .29), (.235, .24)):   # drawers
        for x, w in ((-1.7325, .875), (-.8575, .875), (.565, .45)):
            slab(m, x, y0, w, h, -.26, low, (0, h / 2 - .045, False))
    for s in (-1, 1):
        slab(m, 1.18 + s * .195, .42, .39, .61, -.26, low, (-s * .13, .2, True))
    m.box((1.18, .8, -.262), (.775, .12, .02), low, .002)
    slab(m, 1.87, .4825, .60, .745, -.26, low, (0, .315, False))   # the dishwasher hides behind a cabinet front
    # Sink
    for c, s in (((1.18, .705, -.02), (.66, .012, .42)), ((.853, .79, -.02), (.012, .18, .42)), ((1.507, .79, -.02), (.012, .18, .42)), ((1.18, .79, -.227), (.66, .18, .012)), ((1.18, .79, .177), (.66, .18, .012))):
        m.box(c, s, "Steel", .002)
    m.lathe([(0, .7115), (.042, .7115), (.042, .7145), (0, .7145)], "Steel", (1.18, 0, .02), 28)
    m.solid((1.18, .69, -.02), (.7, .04, .46))
    arc = [(1.18, .9, .235), (1.18, 1.2, .235)] + [(1.18, 1.2 + .085 * math.sin(a), .15 + .085 * math.cos(a)) for a in np.linspace(.2, math.pi, 12)] + [(1.18, 1.1, .065)]
    m.tube(arc, .012, "BlackMetal", 16)
    m.tube([(1.18, 1.11, .065), (1.18, 1.03, .065)], .017, "BlackMetal", 16)
    m.box((1.225, .985, .235), (.07, .012, .012), "BlackMetal", .003)
    m.solid((1.18, 1.08, .19), (.05, .36, .15))

    # Gas range
    cx = -.04
    m.block((cx, .45, .0), (.755, .9, .62), "Steel", .004, 3)
    m.box((cx, .47, -.325), (.73, .5, .03), "Steel", .006, 3)
    m.box((cx, .47, -.342), (.54, .3, .008), "BlackGlass", .004)
    m.tube([(cx - .3, .755, -.335), (cx - .3, .755, -.385), (cx + .3, .755, -.385), (cx + .3, .755, -.335)], .011, "Steel", 14)
    m.box((cx, .13, -.325), (.73, .15, .03), "Steel", .005, 3)
    m.box((cx, .855, -.32), (.75, .085, .03), "Steel", .004)
    for i in range(5):
        x = cx - .28 + .14 * i
        m.lathe([(0, 0), (.024, 0), (.021, .03), (0, .032)], "BlackPlastic", steps=24, matrix=rot(-90, at=(x, .857, -.334)))
        m.box((x, .866, -.3665), (.004, .02, .003), "WhitePlastic", 0)
    m.box((cx, .905, -.01), (.74, .012, .58), "BlackMetal", .003)
    m.solid((cx, .925, -.01), (.74, .05, .58))
    for x in (cx - .19, cx + .19):
        for z in (-.15, .14):
            m.lathe([(0, .911), (.045, .911), (.045, .922), (.03, .93), (0, .93)], "BlackMetal", (x, 0, z), 28)
            for a in range(4):
                c, s = math.cos(a * math.pi / 2 + .785), math.sin(a * math.pi / 2 + .785)
                m.tube([(x + .035 * c, .945, z + .035 * s), (x + .13 * c, .945, z + .13 * s)], .006, "BlackMetal", 8)
        m.tube([(x - .16, .945, -.29), (x + .16, .945, -.29), (x + .16, .945, .27), (x - .16, .945, .27), (x - .16, .945, -.29)], .007, "BlackMetal", 8)

    # Wall cabinets up to the soffit, a microwave over the range and light under everything
    for x0, x1, y0, n in ((-2.17, -.42, 1.44, 4), (-.42, .34, 1.97, 2), (.34, .79, 1.44, 1)):
        y1, w = 2.435, (x1 - x0) / n
        m.block(((x0 + x1) / 2, (y0 + y1) / 2, .155), (x1 - x0, y1 - y0, .33), high, .001)
        for i in range(n):
            slab(m, x0 + w * (i + .5), (y0 + y1) / 2, w, y1 - y0, -.021, high)
        if y0 < 1.9:
            m.box(((x0 + x1) / 2, y0 - .004, .04), (x1 - x0 - .1, .008, .018), "Downlight", 0)
    m.block((cx, 1.745, .13), (.755, .43, .4), "Steel", .006, 3)
    m.box((cx - .09, 1.745, -.075), (.55, .37, .014), "BlackGlass", .004)
    m.box((cx + .3, 1.745, -.075), (.14, .39, .012), "BlackPlastic", .003)
    m.box((cx + .3, 1.88, -.0825), (.09, .035, .002), "ClockGlow", 0)
    for r in range(4):
        for c in range(3):
            m.box((cx + .27 + .03 * c, 1.79 - .045 * r, -.0825), (.018, .022, .002), "Rubber", 0)
    m.tube([(cx + .2, 1.59, -.08), (cx + .2, 1.59, -.12), (cx + .2, 1.9, -.12), (cx + .2, 1.9, -.08)], .009, "Steel", 12)
    # Floating oak shelves over the sink, for things that should not be up there with a cat in the house
    for y in (1.46, 1.88):
        m.block((1.48, y, .2), (1.36, .04, .24), "Oak", .003, 3)
        m.box((1.48, y - .0215, .27), (1.28, .004, .014), "Downlight", 0)
    m.export()

    m = Piece("Refrigerator")   # French doors over a freezer drawer, built in between two panels
    m.block((0, .9, .02), (.9, 1.78, .68), "Steel", .008, 3)
    for s in (-1, 1):
        m.box((s * .226, 1.27, -.355), (.446, 1.02, .06), "Steel", .01, 4)
        m.tube([(s * .035, .87, -.384), (s * .035, .87, -.43), (s * .035, 1.6, -.43), (s * .035, 1.6, -.384)], .011, "Steel", 14)
        m.block((s * .468, 1.2175, .03), (.022, 2.435, .64), "CabinetWhite", .001)
        slab(m, s * .228, 2.13, .455, .6, -.29, "CabinetWhite", (-s * .17, -.2, True))
    m.block((0, 2.13, .04), (.91, .61, .62), "CabinetWhite", .001)
    m.box((0, .4, -.355), (.898, .68, .06), "Steel", .01, 4)
    m.tube([(-.36, .67, -.384), (-.36, .67, -.43), (.36, .67, -.43), (.36, .67, -.384)], .011, "Steel", 14)
    m.box((-.24, 1.3, -.387), (.2, .34, .006), "BlackGlass", .004)
    m.box((-.24, 1.25, -.3885), (.15, .18, .006), "SinkShadow", .003)
    m.box((-.24, 1.42, -.3915), (.1, .02, .002), "ClockGlow", 0)
    m.picture((.24, 1.42, -.3865), .17, .23, "PrintBoss")
    m.picture((.2, 1.12, -.3865), .2, .13, "PrintSkyline")
    m.box((.33, 1.17, -.386), (.09, .13, .001), "FeltYellow", 0)
    for x, y, c in ((.24, 1.53, "RedPlastic"), (.2, 1.18, "BookNavy"), (.33, 1.23, "FeltTeal")):
        m.lathe([(0, 0), (.011, 0), (.011, .006), (0, .007)], c, steps=18, matrix=rot(-90, at=(x, y, -.387)))
    m.export()

    m = Piece("Island")   # drawers towards +z, stools at -z; the quartz runs down both ends
    m.block((0, .92, 0), (2.3, .05, .95), "Quartz", .004, 3)
    for s in (-1, 1):
        m.block((s * 1.125, .4475, 0), (.05, .895, .95), "Quartz", .004, 3)
    m.block((0, .5, .13), (2.2, .79, .62), "Oak", .002, grain=1)
    m.box((0, .055, .13), (2.2, .11, .54), "BlackPlastic", .001)
    for x in (-.825, -.275, .275, .825):
        for y, h in ((.755, .2), (.505, .29), (.235, .24)):
            m.box((x, y, .45), (.545, h - .005, .02), "Oak", .0018, 2, grain=1)
            m.tube([(x - .1, y + h / 2 - .045, .46), (x - .1, y + h / 2 - .045, .488), (x + .1, y + h / 2 - .045, .488), (x + .1, y + h / 2 - .045, .46)], .0052, "BlackMetal", 10)
    for i in range(55):   # fluted front
        m.box((-1.08 + .04 * i, .5, -.19), (.03, .77, .026), "Oak", .009, 3, grain=1)
    m.export()


# ---------- Fireplace wall ----------

def fireplace(Piece):
    """The old chimney, stripped back to the brick, with an electric fire in it and the television far too high above it."""
    m = Piece("ChimneyBreast")
    brick = "Brick"
    for c, s in (((-.735, .4, 0), (.43, .8, .4)), ((.735, .4, 0), (.43, .8, .4)), ((0, 1.9, 0), (1.9, 2.2, .4)), ((0, .07, .02), (1.04, .14, .36))):
        m.block(c, s, brick, 0)
    m.solid((0, .47, -.12), (1.04, .66, .05))
    # Firebox
    m.box((0, .47, .185), (1.04, .66, .02), "BlackPlastic", 0)
    for s in (-1, 1):
        m.box((s * .515, .47, .02), (.012, .66, .36), "BlackPlastic", 0)
        m.box((s * .53, .47, -.2), (.05, .72, .03), "BlackMetal", .003)
    m.box((0, .795, .02), (1.04, .012, .36), "BlackPlastic", 0)
    m.box((0, .815, -.2), (1.11, .05, .03), "BlackMetal", .003)
    m.box((0, .135, -.2), (1.11, .05, .03), "BlackMetal", .003)
    m.picture((0, .43, .12), .94, .46, "Flames")
    m.picture((.03, .36, .03), .86, .34, "Flames")
    m.box((0, .155, .04), (.96, .03, .2), "Ember", .01)
    for i, (x, z, a, w) in enumerate(((-.2, .0, 8, .5), (.22, .03, -12, .46), (.0, -.03, 3, .62), (.02, .02, -6, .5))):
        y = .2 + (.07 if i > 1 else 0)
        m.lathe([(0, -w / 2), (.036, -w / 2), (.042, -w / 5), (.037, w / 5), (.034, w / 2), (0, w / 2)], "Charred", steps=14, uv=(1, 2), matrix=rot(0, a, 90, (x, y, z)))
    # Hearth, a floating mantel and the television
    m.block((0, .025, -.36), (1.46, .05, .32), "Slate", .004)
    m.block((0, 1.18, -.29), (1.7, .1, .2), "Walnut", .005)
    m.block((0, 1.83, -.235), (1.46, .84, .035), "BlackPlastic", .006)
    m.picture((0, 1.835, -.254), 1.43, .8, "TvScreen")
    m.export()


def alcove(Piece):
    """Built-in shelves on either side of the chimney. The cat uses them as stairs."""
    for name, w, seed in (("AlcoveNorth", 1.08, 3), ("AlcoveSouth", 1.24, 8)):
        m = Piece(name)
        rnd.seed(seed)
        m.block((0, .30, 0), (w, .60, .34), "CabinetWhite", .001)
        for s in (-1, 1):
            slab(m, s * w / 4, .33, w / 2, .52, -.18, "CabinetWhite")
        m.box((0, .035, -.16), (w, .07, .02), "BlackPlastic", 0)
        m.block((0, .615, -.01), (w, .03, .36), "Oak", .003)
        for i, y in enumerate((1.02, 1.42, 1.82, 2.22)):
            m.block((0, y, .05), (w, .036, .24), "Oak", .003)
            m.box((0, y - .0195, .14), (w - .06, .004, .012), "Downlight", 0)
            # Books that stay where they are. The gaps are for things that do not.
            x, stop = (-w / 2 + .02, w * (.02 if i % 2 else -.08)) if (i + seed) % 2 else (w * .1, w / 2 - .02)
            while x < stop:
                t, h = rnd.uniform(.018, .042), rnd.uniform(.19, .29)
                if x + t > stop:
                    break
                book(m, (x + t / 2, y + .018, .07 + rnd.uniform(-.01, .012)), t, h, rnd.uniform(.14, .18), rnd.choice(("Paper", "Paper", "BookNavy", "CushionDark", "BookRed", "BookGreen", "Linen", "BookMustard", "Slate")))
                x += t + .0015
        m.export()


def sideboard(Piece):
    """Slatted doors, slim black legs."""
    m = Piece("Sideboard")
    m.block((0, .47, 0), (1.3, .56, .4), "Walnut", .004)
    for i in range(46):
        m.box((-.619 + .0275 * i, .47, -.205), (.019, .5, .014), "Walnut", .004, 2, grain=1)
    m.legs((-.58, .58), (-.14, .14), .19, "BlackMetal", (.009, .012))
    m.solid((0, .1, 0), (1.24, .19, .34))
    m.export()


def record_player(Piece):
    m = Piece("RecordPlayer")   # he owns eleven records and talks about them a lot
    m.box((0, .06, 0), (.40, .08, .30), "Walnut", .006, 3)
    for x in (-.16, .16):
        for z in (-.11, .11):
            m.lathe([(0, 0), (.018, 0), (.016, .02), (0, .02)], "Rubber", (x, 0, z), 20)
    m.lathe([(0, .1), (.138, .1), (.138, .112), (0, .112)], "Steel", (-.045, 0, 0), 48)
    m.lathe([(0, .1125), (.135, .1125), (.135, .1145), (0, .1145)], "BlackPlastic", (-.045, 0, 0), 48)
    m.lathe([(0, .1147), (.045, .1147), (0, .115)], "BookRed", (-.045, 0, 0), 32)
    m.lathe([(0, .1), (.024, .1), (.02, .13), (0, .135)], "Steel", (.15, 0, .09), 24)
    m.tube([(.15, .13, .09), (.145, .132, -.02), (.09, .122, -.085)], .0045, "Steel", 10)
    m.box((.083, .12, -.092), (.016, .012, .03), "BlackPlastic", .002)
    m.lathe([(0, .1), (.012, .1), (.012, .112), (0, .113)], "Steel", (.15, 0, -.11), 20)
    m.export()


# ---------- Closets ----------

def garment(m, x, y, z, w, h, mat, lean):
    """Something on a hanger, seen edge-on from the front."""
    m.tube([(x, y + .05, z), (x + .004, y + .015, z), (x, y, z)], .002, "Steel", 6)
    rows = []
    for j in range(9):
        t = j / 8
        half = w / 2 * (.28 + .72 * min(1, t * 6) ** .6) * (1 - .06 * t)
        thick = .014 + .012 * math.sin(math.pi * min(1, t * 1.1))
        ring = []
        for i in range(16):
            a = 2 * math.pi * i / 16
            n = noise.noise(Vector((x * 9, t * 3, i * .5))) * .006
            ring.append(m.bm.verts.new((x + lean * t * h + (thick + n) * math.cos(a), y - t * h, z + half * math.sin(a))))
        rows.append(ring)
    faces = [m.bm.faces.new((a[i], a[(i + 1) % 16], b[(i + 1) % 16], b[i])) for a, b in zip(rows, rows[1:]) for i in range(16)]
    faces += [m.bm.faces.new(rows[0]), m.bm.faces.new(rows[-1])]
    m.finish(faces, mat)


def coat(m, x, y, w, h, mat):
    """A coat on a hook, flat against the wall behind it, falling in folds."""
    n, rows, phase = 34, [], rnd.uniform(0, 6)
    for j in range(23):
        t = j / 22
        half = w / 2 * (.10 + .90 * math.sin(min(1, t * 2.6) * math.pi / 2) ** .8) * (1 + .05 * t)
        deep = .02 + .055 * math.sin(min(1, t * 1.7) * math.pi / 2)
        ring = []
        for i in range(n + 1):
            u = 2 * i / n - 1
            fold = .5 + .5 * math.cos(u * 10 + phase + 1.6 * noise.noise(Vector((u * 2, t * 2.4, phase))))
            edge = max(0, 1 - u * u) ** .5
            hem = .03 * noise.noise(Vector((u * 3, 9, phase))) * (t > .97)
            ring.append(m.bm.verts.new((x + half * u + .012 * noise.noise(Vector((t * 3, phase, u))), y - t * h + hem, -.006 - deep * edge * (.55 + .6 * fold * min(1, t * 3)))))
        ring += [m.bm.verts.new((x + half * (1 - 2 * i / 8) * .97, y - t * h, -.004)) for i in range(1, 8)]
        rows.append(ring)
    k = len(rows[0])
    faces = [m.bm.faces.new((a[i], a[(i + 1) % k], b[(i + 1) % k], b[i])) for a, b in zip(rows, rows[1:]) for i in range(k)]
    faces += [m.bm.faces.new(rows[0]), m.bm.faces.new(rows[-1])]
    m.finish(faces, mat)


def closets(Piece):
    cloth = ("Linen", "Cabinet", "Duvet", "FeltTeal", "Plaid", "OfficeMesh", "BookNavy", "Cushion", "Towel", "BookRed", "SectionalFabric", "BlackPlastic")

    m = Piece("Wardrobe")   # an open system of oak and black steel
    rnd.seed(21)
    w = 1.2
    for x in (-w / 2 + .012, .12, w / 2 - .012):
        m.box((x, 1.1, .0), (.024, 2.2, .5), "Oak", .002, grain=1)
    for x in (-w / 2 + .012, w / 2 - .012):
        m.solid((x, 1.1, 0), (.03, 2.2, .5))
    m.block((0, 2.0, 0), (w, .024, .5), "Oak", .002)
    for y in (.5, .85, 1.2, 1.6):
        m.block((.355, y, 0), (.45, .022, .5), "Oak", .002)
    m.tube([(-.576, 1.86, 0), (.108, 1.86, 0)], .012, "BlackMetal", 14)
    for i in range(14):
        garment(m, -.54 + .046 * i, 1.8, rnd.uniform(-.02, .02), rnd.uniform(.38, .44), rnd.uniform(.72, 1.05), rnd.choice(cloth), rnd.uniform(-.012, .012))
    for y, n in ((.511, 3), (.861, 4), (1.211, 3)):   # folded sweaters
        for i in range(n):
            m.cushion((.355 + rnd.uniform(-.01, .01), y + .035 + .062 * i, -.02), (.34, .066, .36), rnd.choice(cloth), .006, .02, .004, cuts=6)
    for x, y, s, c in ((-.38, 2.012, (.36, .22, .4), "Cardboard"), (.05, 2.012, (.4, .16, .42), "Linen"), (.42, 2.012, (.3, .26, .36), "Cabinet")):
        m.box((x, y + s[1] / 2, 0), s, c, .008)
    for i, c in enumerate(("BlackPlastic", "Walnut", "WhitePlastic")):
        for s in (-.045, .045):
            m.cushion((.2 + .15 * i + s, .05, .0), (.075, .075, .27), c, .004, .026, .001, cuts=6)
    m.export()

    m = Piece("CoatCloset")   # what the study closet really holds
    rnd.seed(33)
    w = 1.5
    m.box((0, 1.98, 0), (w, .022, .46), "WhitePaint", .002)
    m.tube([(-w / 2, 1.86, 0), (w / 2, 1.86, 0)], .013, "Steel", 14)
    for i in range(11):
        garment(m, -.66 + .07 * i, 1.8, rnd.uniform(-.02, .02), rnd.uniform(.4, .46), rnd.uniform(.85, 1.2), rnd.choice(cloth), rnd.uniform(-.015, .015))
    for x, y, s, a in ((-.46, 0, (.46, .34, .4), 4), (-.44, .34, (.4, .3, .36), -6), (-.47, .64, (.36, .24, .32), 9), (.4, 1.991, (.5, .3, .4), 0), (-.3, 1.991, (.44, .24, .38), 0)):
        m.box((0, s[1] / 2, 0), s, "Cardboard", .003, matrix=rot(y=a, at=(x, y, .02)))
        m.box((0, s[1] + .001, 0), (s[0], .002, .05), "Tape", 0, matrix=rot(y=a, at=(x, y, .02)))
        if y < 1:
            m.solid((x, y + s[1] / 2, .02), s)
    m.export()

    m = Piece("CatCloset")   # somebody gave up their closet
    w = 1.5
    for y, c in ((.78, "FeltTeal"), (1.42, "FeltYellow")):
        m.block((0, y, .03), (w, .036, .5), "Oak", .003)
        m.box((0, y - .02, .2), (w - .1, .004, .014), "Downlight", 0)
        m.cushion((.34, y + .045, .03), (.7, .06, .44), c, .012, .05, .002)
        m.cushion((-.42, y + .04, .03), (.5, .05, .42), "CushionDark", .01, .05, .002)
    for i in range(4):   # a ramp for the elderly and the lazy
        m.block((-.62 + .02 * i, .2 + .155 * i, -.13), (.2, .022, .16), "Oak", .003)
    m.box((0, 2.42, -.416), (.6, .18, .014), "BlackMetal", .003)
    m.picture((0, 2.42, -.4235), .56, .14, "PrintRestroom")
    m.export()


def utility(Piece):
    m = Piece("Vacuum")   # upright, asleep, and the only thing in the house the cat is afraid of
    m.box((0, .06, -.04), (.3, .1, .3), "RedPlastic", .03, 4)
    m.box((0, .035, -.04), (.31, .05, .31), "BlackPlastic", .015, 3)
    for s in (-1, 1):
        m.lathe([(0, 0), (.055, 0), (.055, .03), (0, .03)], "Rubber", steps=24, matrix=rot(z=90, at=(s * .165 + .015, .056, .09)))
        m.box((s * .08, .085, -.195), (.05, .022, .01), "Bulb", .004)
    m.lathe([(0, 0), (.055, 0), (.075, .05), (.08, .4), (.06, .47), (0, .48)], "Glass", steps=36, matrix=rot(x=12, at=(0, .15, .03)))
    m.lathe([(0, .02), (.05, .02), (.055, .22), (0, .24)], "Linen", steps=20, matrix=rot(x=12, at=(0, .15, .03)))
    m.tube([(0, .12, .07), (0, .6, .19), (0, 1.08, .29)], [.03, .024, .016], "BlackPlastic", 14)
    m.tube([(0, 1.06, .285), (0, 1.16, .27), (0, 1.17, .33), (0, 1.08, .3)], .012, "RedPlastic", 12)
    m.tube([(.05, .2, .1), (.12, .5, .2), (.07, .85, .26), (.02, .95, .27)], .014, "Rubber", 12)
    m.export()

    for name, wood, coats in (("Hooks", "Oak", ((-.36, "Cabinet", .34, .92), (.0, "Plaid", .36, .74), (.36, "FeltYellow", .32, 1.02))),
                              ("CoatRack", "Walnut", ((-.36, "Cushion", .34, .84), (-.18, "SectionalFabric", .3, .66), (.36, "BookNavy", .37, .98)))):
        m = Piece(name)
        rnd.seed(len(name))
        m.box((0, 1.7, -.01), (.96, .075, .02), wood, .003)
        for x in (-.36, -.18, 0, .18, .36):
            m.lathe([(0, 0), (.008, 0), (.008, .05), (.016, .055), (0, .062)], "BlackMetal", steps=16, matrix=rot(-90, at=(x, 1.7, -.02)))
        for x, mat, w, h in coats:
            coat(m, x, 1.735, w, h, mat)
        m.export()


# ---------- Bathroom ----------

def shower(Piece):
    """A walk-in shower for a corner: walls behind (+z) and to the left (-x). You step in from the front, on the right."""
    m = Piece("Shower")
    w, d = 1.2, .95
    m.block((0, .02, 0), (w, .04, d), "Quartz", .008, 3)
    m.box((0, .0415, .30), (.7, .003, .05), "Steel", .001)
    m.box((0, LOW / 2 + .6, d / 2 - .005), (w, LOW - 1.2, .009), "Terrazzo", 0)
    m.box((-w / 2 + .005, LOW / 2 + .6, 0), (.009, LOW - 1.2, d), "Terrazzo", 0)
    for c, s in (((-.15, 1.04, -d / 2 + .02), (.88, 2.0, .01)), ((w / 2 - .02, 1.04, 0), (.01, 2.0, d - .02))):
        m.solid(c, (max(s[0], .03), s[1], max(s[2], .03)))
    for c, s in (((-.15, 2.045, -d / 2 + .02), (.9, .02, .024)), ((-.15, .05, -d / 2 + .02), (.9, .02, .024)), ((.295, 1.04, -d / 2 + .02), (.018, 2.0, .024)),
                 ((w / 2 - .02, 2.045, 0), (.024, .02, d - .02)), ((w / 2 - .02, .05, 0), (.024, .02, d - .02)), ((w / 2 - .02, 1.04, -d / 2 + .02), (.024, 2.0, .024))):
        m.box(c, s, "BlackMetal", .002)
    # Rain shower on the left wall
    m.tube([(-.585, 2.12, .05), (-.25, 2.12, .05), (-.23, 2.1, .05), (-.23, 2.06, .05)], .011, "BlackMetal", 12)
    m.lathe([(0, 2.06), (.13, 2.06), (.13, 2.045), (0, 2.045)], "BlackMetal", (-.23, 0, .05), 40)
    m.tube([(-.56, 1.12, .05), (-.56, 2.12, .05)], .009, "BlackMetal", 12)
    m.box((-.565, 1.1, .05), (.045, .045, .26), "BlackMetal", .01, 3)
    m.tube([(-.55, 1.55, .13), (-.5, 1.6, .13)], [.012, .035], "BlackMetal", 16)
    m.tube([(-.55, 1.54, .13), (-.5, 1.2, .16), (-.53, 1.09, .1)], .006, "Steel", 10)
    m.block((-.545, 1.28, -.25), (.09, .014, .28), "Oak", .003)
    for z, c, h in ((-.34, "FeltTeal", .17), (-.26, "WhitePlastic", .2), (-.18, "BookMustard", .15)):
        m.lathe([(0, 1.287), (.026, 1.287), (.028, 1.287 + h * .8), (.012, 1.287 + h * .9), (.012, 1.287 + h), (0, 1.287 + h)], c, (-.548, 0, z), 20)
    m.export()
    m = Piece("ShowerPanes")
    m.box((-.15, 1.04, -d / 2 + .02), (.88, 1.99, .008), "WindowGlass", 0)
    m.box((w / 2 - .02, 1.04, 0), (.008, 1.99, d - .03), "WindowGlass", 0)
    m.export()


# ---------- Rugs ----------

def rugs(Piece):
    for name, w, d, edge in (("RugBerber", 3.0, 2.145, "Paper"), ("RugAbstract", 2.7, 1.93, "Linen"), ("RugRunner", 3.2, .8, "Slate")):
        m = Piece(name)
        m.box((0, .006, 0), (w, .012, d), edge, .005)
        m.picture((0, .0125, 0), w - .012, d - .012, name, "+y")
        if name == "RugBerber":
            for s in (-1, 1):
                for i in range(120):
                    z = -d / 2 + .02 + (d - .04) * i / 119
                    m.tube([(s * w / 2, .006, z), (s * (w / 2 + .035), .005, z + rnd.uniform(-.005, .005)), (s * (w / 2 + rnd.uniform(.055, .075)), .003, z + rnd.uniform(-.012, .012))], [.003, .0025, .0015], "Fringe", 4)
        m.export()
