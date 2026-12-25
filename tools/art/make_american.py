"""American furniture, fittings and leftovers for the New York apartment. make_house.py runs this and writes the collision boxes.

Coordinates are Unity's: x right, y up, z forward, in metres. Fronts face -z unless noted; sofas and chairs face +z.
"""
import math

import bmesh
import numpy as np
from mathutils import Vector, noise

from make_models import curve, rnd, rot, vessel


# ---------- Living room ----------

def seating(Piece):
    m = Piece("Sectional")   # faces +z, with the chaise at -x
    fab = "SectionalFabric"
    m.box((0, .21, -.02), (2.7, .2, .94), fab, .04, 4)
    m.box((-.93, .21, .72), (.84, .2, .62), fab, .04, 4)
    for x in (.0, .87):
        m.cushion((x - .02 if x else -.06, .385, .1), (.86, .2, .74), fab, .025, .06, .004)
    m.cushion((-.93, .385, .4), (.84, .2, 1.34), fab, .022, .06, .004)
    m.cushion((0, .5, -.41), (2.68, .62, .17), fab, .01, .065, .003)
    for x in (-.9, -.02, .86):
        m.cushion((x, .67, -.235), (.86, .46, .22), fab, .05, .085, .008, matrix=rot(x=-3, at=(0, .02, .0)))
    for s in (-1, 1):
        m.cushion((s * 1.26, .42, .0 if s > 0 else .0), (.2, .46, .94), fab, .012, .075, .003)
    for x, z in ((-1.25, -.42), (1.25, -.42), (1.25, .4), (-1.25, .96), (-.58, .96)):
        m.box((x, .055, z), (.07, .11, .07), "Walnut", .006)
    for c, a, mat in (((-.98, .74, .0), (-20, -12, 5), "Cushion"), ((.92, .74, .0), (-20, 14, -6), "BookNavy"), ((.62, .70, .05), (-24, -8, 4), "Plaid")):
        m.cushion((0, 0, 0), (.44, .44, .15), mat, .05, .03, .006, matrix=rot(*a, c))
    # Plaid throw over the end of the chaise
    rows = []
    for j in range(25):
        t = j / 24
        z = .55 + .56 * t
        y = .502 - max(0, z - 1.02) * 4.2
        rows.append([m.bm.verts.new((-1.3 + .72 * i / 16, y + .008 * noise.noise(Vector((i * .5, j * .4, 2))) + .006, min(z, 1.075 + .01 * math.sin(i)))) for i in range(17)])
    faces = [m.bm.faces.new((p[i], p[i + 1], q[i + 1], q[i])) for p, q in zip(rows, rows[1:]) for i in range(16)]
    m.finish(m.two_sided(faces), "Plaid")
    m.solid((.0, .28, 0), (2.7, .4, .94))
    m.solid((-.93, .28, .72), (.84, .4, .64))
    m.solid((0, .68, -.33), (2.7, .42, .36))
    for s in (-1, 1):
        m.solid((s * 1.26, .55, .0), (.2, .22, .94))
    m.export()

    m = Piece("Recliner")   # big leather armchair, faces +z
    m.box((0, .22, 0), (.92, .26, .86), "Leather", .05, 5)
    m.cushion((0, .41, .06), (.58, .19, .7), "Leather", .035, .06, .005)
    m.cushion((0, .8, -.3), (.66, .78, .22), "Leather", .05, .09, .008, matrix=rot(x=-9, at=(0, .06, .03)))
    m.cushion((0, 1.02, -.27), (.56, .28, .14), "Leather", .04, .06, .005, matrix=rot(x=-9, at=(0, .06, .05)))
    for s in (-1, 1):
        m.cushion((s * .38, .46, .02), (.2, .5, .84), "Leather", .025, .085, .004)
    m.box((0, .2, .44), (.6, .24, .05), "Leather", .02, 4)
    m.tube([(.49, .34, .12), (.52, .34, .12), (.53, .42, .2)], .012, "Walnut", 10)
    m.solid((0, .28, 0), (.92, .42, .88))
    m.solid((0, .8, -.32), (.66, .72, .24))
    for s in (-1, 1):
        m.solid((s * .38, .58, .02), (.2, .24, .84))
    m.export()

    m = Piece("SideTable")
    m.lathe([(0, .56), (.24, .56), (.25, .57), (.25, .585), (.24, .595), (0, .595)], "Walnut", steps=44, uv=(.8, .5))
    m.lathe([(0, .03), (.02, .03), (.02, .56), (0, .56)], "BlackMetal", steps=20)
    m.lathe([(0, 0), (.17, 0), (.17, .015), (.03, .035), (0, .035)], "BlackMetal", steps=36)
    m.solid((0, .575, 0), (.44, .04, .44))
    m.solid((0, .28, 0), (.12, .54, .12))
    m.export()

    m = Piece("TrunkTable")   # an old steamer trunk used as a coffee table
    m.block((0, .235, 0), (.62, .37, 1.12), "Leather", .014, 3)
    m.box((0, .33, 0), (.632, .012, 1.132), "Brass", .002)
    for x in (-.31, .31):
        for z in (-.56, .56):
            m.box((x, .235, z), (.05, .38, .05), "Brass", .008, 3)
            m.box((x * .92, .025, z * .95), (.06, .05, .06), "BlackMetal", .006)
    for z in (-.3, .3):
        m.box((0, .235, z), (.64, .385, .045), "Walnut", .005)
    m.box((-.322, .31, 0), (.014, .1, .09), "Brass", .004)
    m.export()


def fittings(Piece):
    m = Piece("Radiator")   # cast iron steam radiator, back towards +z
    n = 14
    for i in range(n):
        x = -.42 + .84 * i / (n - 1)
        for z in (-.055, 0, .055):
            m.tube([(x, .1, z), (x, .56, z)], .0165, "RadiatorPaint", 10)
        m.tube([(x, .1, -.055), (x, .075, 0), (x, .1, .055)], .024, "RadiatorPaint", 10)
        m.tube([(x, .56, -.055), (x, .605, -.02), (x, .605, .02), (x, .56, .055)], .024, "RadiatorPaint", 10)
    for x in (-.42, .42):
        for z in (-.055, .055):
            m.tube([(x, 0, z * 1.25), (x, .1, z)], [.02, .024], "RadiatorPaint", 10)
    m.tube([(.43, .11, 0), (.53, .11, 0), (.53, 0, 0)], .017, "RadiatorPaint", 12)
    m.lathe([(0, .11), (.026, .11), (.026, .16), (.034, .165), (.034, .185), (0, .19)], "BlackPlastic", (.53, 0, 0), 20)
    m.lathe([(0, 0), (.014, 0), (.018, .03), (.01, .055), (0, .06)], "Steel", steps=16, matrix=rot(z=90, at=(-.44, .5, 0)))
    m.solid((0, .32, 0), (.92, .62, .17))
    m.export()

    m = Piece("CeilingFan")   # hangs from its origin; the blades are a separate model so they can turn
    m.lathe([(0, 0), (.07, 0), (.06, -.05), (.014, -.06), (.014, -.22), (.05, -.225), (.1, -.25), (.105, -.32), (.07, -.345), (0, -.35)], "BlackMetal", steps=40)
    m.lathe([(0, -.35), (.055, -.35), (.075, -.38), (.095, -.42), (.075, -.465), (.03, -.485), (0, -.487)], "Bulb", steps=36)
    m.export()
    m = Piece("FanBlades")
    for i in range(5):
        t = rot(y=72 * i)
        m.box((.16, 0, 0), (.16, .008, .035), "BlackMetal", .002, matrix=t)
        before = set(m.bm.faces)
        m.box((.46, 0, 0), (.52, .009, .135), "Walnut", .004, 2)
        new = [f for f in m.bm.faces if f not in before]
        verts = list({v for f in new for v in f.verts})
        for v in verts:
            v.co.z *= .78 + .5 * (v.co.x - .2)
        bmesh.ops.transform(m.bm, matrix=t @ rot(x=11), verts=verts)
    m.export()

    m = Piece("WindowUnit")   # an air conditioner that hums and drips on the neighbours
    m.block((0, .18, -.02), (.56, .36, .34), "WhitePlastic", .012, 3)
    for i in range(11):
        m.box((-.06, .07 + .021 * i, -.193), (.38, .007, .008), "WhitePaint", .001)
    m.box((.2, .18, -.193), (.09, .24, .006), "SinkShadow", .002)
    for y in (.13, .22):
        m.lathe([(0, 0), (.02, 0), (.017, .02), (0, .02)], "WhitePlastic", steps=20, matrix=rot(-90, at=(.2, y, -.196)))
    for s in (-1, 1):   # folding side panels fill up the rest of the window
        for i in range(5):
            m.box((s * (.289 + .021 * i), .18, .1 + .004 * (i % 2)), (.02, .36, .012), "WhitePaint", .001)
    m.export()

    for name, art, w, h in (("FrameTransit", "PrintTransit", .72, .96), ("FrameSkyline", "PrintSkyline", .9, .6)):
        m = Piece(name)
        for s in (-1, 1):
            m.box((s * (w / 2 + .012), 0, 0), (.024, h + .048, .03), "BlackMetal", .002)
            m.box((0, s * (h / 2 + .012), 0), (w, .024, .03), "BlackMetal", .002)
        m.picture((0, 0, -.002), w, h, art)
        m.export()

    m = Piece("UmbrellaStand")
    vessel(m, [(.11, 0), (.12, .01), (.12, .5)], .008, "BlackMetal", .02, 32)
    for a, c in ((.5, "BookRed"), (3.4, "BookNavy")):
        x, z = .06 * math.cos(a), .06 * math.sin(a)
        m.tube([(x * .4, .03, z * .4), (x, .5, z), (x * 1.3, .76, z * 1.3)], [.012, .034, .02], c, 12)
        m.tube([(x * 1.3, .76, z * 1.3), (x * 1.4, .86, z * 1.4), (x * 1.4 + .03, .9, z * 1.4), (x * 1.4 + .06, .87, z * 1.4)], .009, "Walnut", 10)
    m.solid((0, .25, 0), (.24, .5, .24))
    m.export()


# ---------- Bedroom and bathroom ----------

def bed(Piece):
    """Queen size, with a tufted headboard on the +z side and more pillows than anyone needs."""
    m = Piece("Bed")
    m.block((0, .72, 1.02), (1.76, 1.34, .08), "Linen", .035, 4)
    for r in range(3):
        for i in range(6):
            m.cushion((-.7 + .28 * i, .72 + .2 * r, .97), (.278, .198, .06), "Linen", .018, .022, .001, cuts=6)
    m.box((0, .455, 0), (1.66, .07, 2.0), "Walnut", .006)
    m.cushion((0, .60, 0), (1.62, .24, 1.96), "Paper", .012, .06, .003)
    for x in (-.78, .78):
        for z in (-.95, .95):
            m.box((x, .21, z), (.08, .42, .08), "Walnut", .006, grain=1)
            m.solid((x, .21, z), (.08, .42, .08))

    def cover(z0, z1, lift, drop, mat, uv=False):
        nx, nz, rows = 64, 50, []
        for j in range(nz + 1):
            row = []
            for i in range(nx + 1):
                s, t = i / nx * 2 - 1, j / nz
                x, z = s * drop, z0 + (z1 - z0) * t
                over, foot = max(0, abs(x) - .81), max(0, -.98 - z)
                n = noise.noise(Vector((x * 2.6, z * 2.6, 4))) * .03 + noise.noise(Vector((x * 7, z * 7, 9))) * .011      # the throw follows the duvet
                y = .75 + lift + n - over * 1.45 - foot * 1.6 + .018 * math.sin(z * 9 + 3 * n) * (over > 0)
                row.append(m.bm.verts.new((math.copysign(min(abs(x), .83 + lift + .03 * over + .3 * abs(n)), x), y, max(z, -1.03 - lift - .1 * abs(n)))))
            rows.append(row)
        faces = [m.bm.faces.new((p[i], p[i + 1], q[i + 1], q[i])) for p, q in zip(rows, rows[1:]) for i in range(nx)]
        m.finish(m.two_sided(faces), mat)
    cover(-1.09, .5, 0, 1.03, "Duvet")
    cover(-.98, -.42, .014, 1.02, "Plaid")
    # Decorative ones upright against the headboard, the ones for sleeping flat in front of them
    for x, a in ((-.38, -3), (.40, 5)):
        m.cushion((0, 0, 0), (.64, .15, .44), "Linen", .05, .05, .008, matrix=rot(-66, a, 0, (x, .985, .85)))
    for x, a in ((-.40, 3), (.41, -4)):
        m.cushion((0, 0, 0), (.70, .15, .44), "Paper", .05, .05, .010, matrix=rot(-7, a, 0, (x, .825, .60)))
    m.cushion((0, 0, 0), (.42, .15, .30), "BookNavy", .045, .04, .006, matrix=rot(-48, -9, 0, (-.33, .985, .66)))
    m.solid((0, .59, 0), (1.66, .32, 2.0))
    m.solid((0, .82, .62), (1.5, .14, .48))
    m.solid((0, .96, .90), (1.4, .42, .14))
    m.export()


def bath(Piece):
    m = Piece("ShowerCurtain")   # rod and curtain along x, 1.9 m wide, drawn back towards -x
    m.tube([(-.98, 2.05, 0), (.98, 2.05, 0)], .013, "Steel", 14)
    nx, ny, rows = 80, 16, []
    for j in range(ny + 1):
        t = j / ny
        rows.append([m.bm.verts.new((-.92 + .95 * i / nx, .16 + 1.85 * t, .034 * math.sin(i / nx * 2 * math.pi * 8 + .5 * math.sin(t * 2)))) for i in range(nx + 1)])
    faces = m.two_sided([m.bm.faces.new((p[i], p[i + 1], q[i + 1], q[i])) for p, q in zip(rows, rows[1:]) for i in range(nx)])
    m.finish(faces, "FishFabric", True, None)
    for f in faces:
        for l in f.loops:
            l[m.uv].uv = ((l.vert.co.x + .92) * 1.7, l.vert.co.y / 1.1)
    for i in range(9):
        x = -.9 + .11 * i
        m.tube([(x + .018 * math.cos(a), 2.045 + .024 * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 13)], .0025, "Steel", 6)
    m.tube([(.86, 1.95, .12), (.86, 2.0, .04), (.86, 2.02, -.02)], .01, "Steel", 10)
    m.export()

    m = Piece("ShowerHead")   # mounted on a wall behind it (+z)
    m.tube([(0, 0, 0), (0, .03, -.09), (0, 0, -.15)], .011, "Steel", 12)
    m.lathe([(0, 0), (.018, 0), (.05, -.045), (.05, -.055), (0, -.055)], "Steel", steps=30, matrix=rot(x=28, at=(0, 0, -.15)))
    for y in (-.95, ):
        m.lathe([(0, 0), (.055, 0), (.05, .012), (0, .014)], "Steel", steps=30, matrix=rot(-90, at=(0, y, 0)))
        m.tube([(0, y, -.01), (0, y + .01, -.05), (.05, y + .02, -.055)], .009, "Steel", 10)
    m.export()

    m = Piece("MedicineCabinet")
    m.block((0, 0, .02), (.52, .68, .12), "WhitePaint", .005)
    m.box((0, 0, -.044), (.5, .66, .012), "WhitePaint", .004)
    m.box((0, 0, -.0515), (.42, .58, .004), "Mirror", 0)
    m.lathe([(0, 0), (.008, 0), (.011, .014), (0, .018)], "Steel", steps=16, matrix=rot(-90, at=(.23, -.1, -.05)))
    m.box((0, .47, -.02), (.5, .06, .05), "Steel", .006)
    for x in (-.17, 0, .17):
        m.lathe([(0, 0), (.02, 0), (.034, .03), (.034, .05), (.02, .078), (0, .084)], "Bulb", steps=24, matrix=rot(-90, at=(x, .47, -.045)))
    m.export()

    m = Piece("LaundryStack")   # washer below, dryer on top
    for y, dark in ((.45, False), (1.36, True)):
        m.block((0, y, 0), (.66, .89, .62), "WhitePlastic", .014, 4)
        m.box((0, y + .37, -.315), (.64, .11, .014), "WhitePlastic", .005)
        m.lathe([(.17, 0), (.215, 0), (.225, .02), (.19, .036), (.17, .02)], "Steel", steps=48, matrix=rot(-90, at=(0, y - .03, -.31)))
        m.lathe([(0, 0), (.175, 0), (.13, .024), (0, .034)], "BlackGlass", steps=48, matrix=rot(-90, at=(0, y - .03, -.31)))
        m.lathe([(0, 0), (.03, 0), (.028, .022), (0, .022)], "Steel", steps=28, matrix=rot(-90, at=(.16, y + .37, -.322)))
        m.box((-.05, y + .37, -.3225), (.11, .035, .002), "ClockGlow", 0)
    m.export()


# ---------- Things to knock over ----------

def props(Piece):
    m = Piece("PizzaBox")
    m.box((0, .021, 0), (.41, .042, .41), "PaperBrown", .003, 1)
    m.picture((0, .0425, 0), .405, .405, "PrintPizza", "+y")
    m.export()

    m = Piece("DonutBox")
    m.box((0, .04, 0), (.36, .08, .225), "FeltPink", .003, 1)
    m.picture((0, .0808, 0), .355, .22, "PrintDonuts", "+y")
    m.export()

    m = Piece("TakeoutBox")   # the folded paper pail
    v = [m.bm.verts.new(p) for p in ((-.036, 0, -.028), (.036, 0, -.028), (.036, 0, .028), (-.036, 0, .028), (-.05, .085, -.041), (.05, .085, -.041), (.05, .085, .041), (-.05, .085, .041))]
    faces = [m.bm.faces.new([v[i] for i in q]) for q in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    m.finish(faces, "WhitePlastic", False)
    for s in (-1, 1):
        m.box((0, 0, 0), (.09, .034, .0015), "WhitePlastic", 0, matrix=rot(x=s * 52, at=(0, .096, s * .028)))
    m.tube([(.051 * math.cos(a), .075 + .085 * math.sin(a), 0) for a in np.linspace(0, math.pi, 17)], .0016, "Steel", 6)
    m.lathe([(0, 0), (.017, 0), (.017, .0006), (0, .0006)], "RedPlastic", steps=24, matrix=rot(-81, at=(0, .045, -.0352)))
    m.export()

    m = Piece("CoffeeToGo")
    m.lathe([(0, 0), (.028, 0), (.03, .003), (.04, .118), (0, .118)], "WhitePlastic", steps=36)
    m.lathe([(.0335, .034), (.0350, .034), (.0393, .092), (.0378, .092)], "PaperBrown", steps=36)
    m.lathe([(0, .116), (.0425, .116), (.0425, .124), (.037, .134), (0, .134)], "BlackPlastic", steps=36)
    m.export()

    m = Piece("CoffeeMaker")
    m.box((0, .015, 0), (.2, .03, .25), "BlackPlastic", .008, 3)
    m.box((0, .18, .085), (.2, .32, .08), "BlackPlastic", .01, 3)
    m.box((0, .32, -.01), (.2, .09, .25), "BlackPlastic", .014, 3)
    vessel(m, curve([(.06, .032), (.068, .04), (.072, .09), (.062, .15), (.05, .175)]), .003, "Glass", .038, 36)
    m.lathe([(0, .04), (.064, .04), (.069, .09), (.066, .11), (0, .11)], "Coffee", steps=36)
    m.tube([(-.055, .165, -.03), (-.1, .16, -.055), (-.105, .1, -.057), (-.07, .06, -.04)], .008, "BlackPlastic", 10)
    m.box((0, .32, -.136), (.08, .03, .003), "ClockGlow", 0)
    m.export()

    m = Piece("StandMixer")
    m.cushion((0, .025, .02), (.2, .05, .32), "CeramicRed", .004, .024, 0, cuts=8)
    m.cushion((0, .17, .12), (.11, .28, .11), "CeramicRed", .004, .045, 0, cuts=8)
    m.cushion((0, .32, -.0), (.13, .13, .34), "CeramicRed", .01, .06, 0, cuts=10)
    m.lathe([(0, 0), (.036, 0), (.036, .012), (.02, .02), (0, .02)], "Steel", steps=28, matrix=rot(-90, at=(0, .32, -.172)))
    vessel(m, curve([(.05, .052), (.06, .056), (.095, .11), (.1, .19)]), .003, "Steel", .06, 40)
    f = [q for q in m.bm.faces if q.material_index == m.slot("Steel") and all(v.co.y < .195 for v in q.verts)]
    bmesh.ops.translate(m.bm, vec=(0, 0, -.06), verts=list({v for q in f for v in q.verts}))
    m.tube([(0, .26, -.06), (0, .1, -.06)], .008, "Steel", 10)
    m.lathe([(0, 0), (.012, 0), (.014, .02), (0, .022)], "BlackPlastic", steps=16, matrix=rot(z=-90, at=(.066, .33, .05)))
    m.export()

    m = Piece("Kettle")
    m.lathe(curve([(.085, 0), (.095, .006), (.1, .05), (.075, .115), (.04, .135)]) + [(.036, .14), (0, .15)], "FeltTeal", steps=44)
    m.lathe([(0, .148), (.008, .15), (.014, .165), (0, .175)], "BlackPlastic", steps=20)
    m.tube([(.078, .07, 0), (.12, .11, 0), (.135, .135, 0)], [.02, .013, .011], "FeltTeal", 14)
    m.tube([(.055 * math.cos(a) * 1.25, .125 + .1 * math.sin(a), 0) for a in np.linspace(.25, math.pi - .25, 15)], .008, "BlackPlastic", 10)
    m.export()

    m = Piece("SnowGlobe")
    m.lathe([(0, 0), (.045, 0), (.047, .006), (.04, .03), (0, .03)], "Walnut", steps=36)
    m.lathe([(0, .03), (.034, .03)] + [(.044 * math.sin(a), .068 - .044 * math.cos(a)) for a in np.linspace(.9, math.pi - .02, 20)] + [(0, .112)], "Glass", steps=36)
    for x, h in ((-.02, .03), (-.008, .055), (.006, .04), (.018, .026)):
        m.box((x, .03 + h / 2, 0), (.01, h, .012), "SkylineMid", .0005, 1)
    m.lathe([(0, .03), (.034, .03), (.02, .036), (0, .037)], "WhitePlastic", steps=24)
    m.export()

    m = Piece("Popcorn")
    vessel(m, curve([(.06, 0), (.066, .005), (.1, .05), (.115, .095)]), .004, "CeramicRed", .008, 40)
    for i in range(90):
        a, q = i * 2.4, .1 * math.sqrt(rnd.random())
        y = .088 + .03 * (1 - (q / .1) ** 2) + rnd.uniform(-.006, .006)
        m.lathe([(0, -.009), (.008, -.006), (.011, .001), (.006, .009), (0, .01)], "Popcorn", (q * math.cos(a), y, q * math.sin(a)), 7)
    m.export()

    m = Piece("Baseball")
    m.lathe([(0, -.0365)] + [(.0365 * math.sin(a), -.0365 * math.cos(a)) for a in np.linspace(.08, math.pi - .08, 20)] + [(0, .0365)], "WhitePlastic", (0, .0365, 0), 32)
    for s in (-1, 1):
        m.tube([(s * (.0175 + .008 * math.cos(2 * a)), .0365 + .0315 * math.sin(a), .0315 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 40)], .0011, "RedPlastic", 5)
    m.export()

    m = Piece("SodaCans")   # a small pyramid
    for x, y in ((-.068, 0), (0, 0), (.068, 0), (-.034, .122), (.034, .122), (0, .244)):
        m.lathe([(0, y), (.024, y), (.033, y + .009), (.033, y + .108), (.026, y + .12), (0, y + .12)], ("RedPlastic", "BookNavy", "FeltTeal")[int((x + .07) * 30 + y * 10) % 3], (x, 0, 0), 28)
        m.lathe([(0, y + .118), (.025, y + .118), (.025, y + .1215), (0, y + .1205)], "Steel", (x, 0, 0), 24)
    m.export()


def build(Piece):
    seating(Piece)
    fittings(Piece)
    bed(Piece)
    bath(Piece)
    props(Piece)
