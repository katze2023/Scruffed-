"""Builds the apartment and most of the furniture. The floor plan itself is in plan.py.

Run with the bpy package: python tools/art/make_house.py, or name the parts to build again: make_house.py shell kitchen
Coordinates are Unity's: x right, y up, z forward, in metres. Furniture fronts face -z unless noted.
Walls, rooms, doors and collision boxes are written to Assets/Scruffed/Data, so that the art and the physics cannot drift apart.
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector, noise

import make_american
import make_city
import make_renovation
import make_shell
from make_models import ALIGNED, OUT, TILE, Model, curve, leaf, rnd, rot, vessel
from plan import ROOMS

DATA = OUT.parent / "Data"
TILE.update({"Linen": 0.2, "Duvet": 0.24, "Sisal": 0.12, "Rope": 0.05, "Towel": 0.12, "PlayMat": 0.5,
             "FeltPink": 0.1, "FeltTeal": 0.1, "FeltYellow": 0.1, "Wicker": 0.1, "Brick": 0.9, "HexFloor": 0.75, "FacadeRed": 9, "FacadeTan": 9, "FacadeGlass": 9, "Leather": 0.7, "Plaid": 0.6, "WallBath": 1.6, "WallCat": 1.6, "WallBed": 1.6, "WallStudy": 1.6,
             "Herringbone": 1.909, "Terrazzo": 1.2, "Slate": 0.8, "Charred": 0.5})
ALIGNED.update({"Herringbone", "Terrazzo"})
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


# ---------- Kitchen and gallery ----------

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

def bedroom_furniture():
    m = Piece("Nightstand")
    m.block((0, .32, 0), (.46, .36, .38), "Walnut", .005)
    for y in (.235, .41):
        m.box((0, y, -.193), (.43, .165, .014), "Walnut", .004)
        m.lathe([(0, 0), (.01, 0), (.013, .014), (0, .02)], "Brass", steps=18, matrix=rot(-90, at=(0, y, -.2)))
    m.legs((-.18, .18), (-.14, .14), .14, "Walnut", (.01, .016))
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
    # A bowl on top of the counter, with a tall tap behind it
    vessel(m, [(.10, .825), (.15, .85), (.185, .90), (.195, .945)], .007, "Porcelain", .838, 44)
    faces = [f for f in m.bm.faces if f.material_index == m.slot("Porcelain") and all(v.co.y > .8249 and v.co.xz.length < .2 for v in f.verts)]
    bmesh.ops.translate(m.bm, vec=(0, 0, -.03), verts=list({v for f in faces for v in f.verts}))
    m.lathe([(0, .8385), (.022, .8385), (.022, .841), (0, .842)], "BlackMetal", (0, 0, -.03), 24)
    m.solid((0, .885, -.03), (.34, .12, .34))
    for x in (-.2, .2):
        m.box((x, .45, -.223), (.385, .62, .014), "Oak", .004, grain=1)
        m.tube([(x * .2, .5, -.23), (x * .2, .5, -.25), (x * .2, .6, -.25), (x * .2, .6, -.23)], .005, "BlackMetal", 12)
    m.tube([(0, .82, .195), (0, 1.08, .195), (0, 1.11, .165), (0, 1.11, .07), (0, 1.08, .05)], .011, "BlackMetal", 14)
    m.box((.035, .99, .195), (.05, .01, .01), "BlackMetal", .003)
    m.solid((0, .97, .19), (.04, .28, .04))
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


PARTS = {
    "shell": lambda: make_shell.build(Piece, walls), "doors": lambda: make_shell.doors(Piece),
    "outside": lambda: (make_city.fire_escape(Piece), make_city.city(Piece), make_city.court(Piece)),
    "kitchen": lambda: (make_renovation.kitchen(Piece), stool()),
    "fireplace": lambda: (make_renovation.fireplace(Piece), make_renovation.alcove(Piece), make_renovation.sideboard(Piece), make_renovation.record_player(Piece)),
    "closets": lambda: (make_renovation.closets(Piece), make_renovation.utility(Piece)),
    "shower": lambda: make_renovation.shower(Piece), "rugs": lambda: make_renovation.rugs(Piece),
    "gallery": hall_furniture, "bedroom": bedroom_furniture, "cats": lambda: (cat_tree(), climbing_wall(), cat_room_furniture()),
    "study": study_furniture, "bath": bathroom_furniture, "props": props, "american": lambda: make_american.build(Piece),
}


def write_data(everything):
    """Everything the scene builder needs to know that is not in the models."""
    def num(v):
        return " ".join(f"{x:.4g}" for x in v)

    def write(name, lines):
        (DATA / name).write_text("\n".join(lines) + "\n")
    if walls:
        write("Walls.txt", [f"{num(c)}|{num(s)}|{kind}" for c, s, kind in walls])
    write("Rooms.txt", [f"{name}|{num(r[:4])}|{r[4]:g}" for name, r in ROOMS.items()])
    write("Doors.txt", make_shell.door_list())
    fresh = [f"{n}|{num(c)}|{num(s)}" for n, c, s in solids]
    built = {n for n, _, _ in solids}
    old = [] if everything else [line for line in (DATA / "Colliders.txt").read_text().splitlines() if line.split("|")[0] not in built]
    write("Colliders.txt", old + fresh)
    print(len(walls), "wall boxes,", len(old) + len(fresh), "furniture boxes")


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    wanted = [a for a in sys.argv[1:] if a in PARTS]
    for part in wanted or PARTS:
        PARTS[part]()
    write_data(not wanted)
