"""Paints the owner's skin: colour, smoothness and a normal map, all from landmarks on the mesh.

Colour works like real skin does: a pale base that melanin (brown) and blood (red) absorb light from. On top come pores, moles,
stubble, nails, tired eyes, the cat's opinion of being brushed (scratches) and the plaster that followed.
"""
import math

import bpy   # has to come before mathutils
import cv2
import numpy as np
from mathutils.bvhtree import BVHTree
from PIL import Image

import mesh_tools as mt
from make_cat import ART, lattice, rasterise
from owner_body import FINGERS, TAILS, at, bone
from owner_hair import beard, brow, ear, scalp, tidy

SIZE = 4096
MELANIN, BLOOD = np.array((.35, .60, .85), np.float32), np.array((.10, .90, .78), np.float32)


def occlusion(v, tri, n, rays=40, far=.045):
    """How much of the sky each point sees: dark in nostrils, ears and between fingers."""
    tree = BVHTree.FromPolygons(v.tolist(), tri.tolist())
    k = np.arange(rays) + .5
    r, a = np.sqrt(k / rays), k * math.pi * (1 + 5 ** .5)
    local = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1)
    side = tidy(np.cross(n, np.where(np.abs(n[:, :1]) < .7, (1., 0, 0), (0, 1., 0))))
    up = np.cross(n, side)
    out = np.empty(len(v))
    for i in range(len(v)):
        d = local @ np.stack([side[i], up[i], n[i]])
        o = v[i] + n[i] * 4e-4
        seen = 0.0
        for e in d.tolist():
            hit = tree.ray_cast(o.tolist(), e, far)[3]
            seen += 1 if hit is None else (hit / far) ** .5
        out[i] = seen / rays
    return mt.blur(out[:, None], tri, 1)[:, 0]


def nail(p, tag, finger):
    """Place on a finger nail: (inside 0..1, 0 at the cuticle and 1 at the tip)."""
    a, b = at(finger + "3" + tag), TAILS[bone(finger + "3" + tag)]
    first = tidy(TAILS[bone(finger + "1" + tag)] - at(finger + "1" + tag))
    size = np.linalg.norm(b - a)
    d = (b - a) / size
    up = first - d
    up = tidy(up - d * (up @ d))
    side = np.cross(d, up) * (1 if tag == "R" else -1)
    q = (p - a.astype(np.float32)) * 1000
    t, s, h = (q @ k.astype(np.float32) for k in (d, side, up))
    mid, half, start, end = (3.3, 6.1, 14.6, 31.2) if finger == "Thumb" else (.3, size * 172, size * 435, size * 975)
    x, y = (s - mid) / half, (t - (start + end) / 2) / ((end - start) / 2)
    away = (np.abs(x) ** 3 + np.abs(y) ** np.where(y < 0, 2.4, 4)) ** (1 / 3)
    return np.clip((1.02 - away) / .06, 0, 1) * (h > .5) * (np.abs(t) < 45), np.clip((t - start) / (end - start), 0, 1)


class Arm:
    """What there is to see on one arm: veins, knuckles, nails, scratches and plasters. "tag" is R or L, "s" the sign of x."""

    def __init__(self, p, up, mid, tag, s, noise):
        a, e, u = (at(n + tag).astype(np.float32) for n in ("LowerArm", "Hand", "UpperArm"))
        size = np.linalg.norm(e - a)
        d = (e - a) / size
        outer = tidy(np.array((s, 0, 0), np.float32) - d * (d[0] * s))   # towards the back of the hand
        thumb = np.cross(d, outer) * -s
        r = p - a
        t, x, w = r @ d, r @ outer, r @ thumb
        self.brown, self.red, self.height, self.line, self.halo, self.cover, self.nails, self.along_nail, self.paws = np.zeros((9, len(p)), np.float32)
        sleeve = (p - u) @ tidy(a - u) / np.linalg.norm(a - u)
        self.brown += .13 * np.clip((sleeve - .62 + .1 * mid) / .06, 0, 1)
        self.red += .18 * np.exp(-((t / .03) ** 2)) * (x < .3)
        back = np.clip(up @ outer * 1.6, 0, 1)
        palm = np.clip(-(up @ outer) * 1.8 - .2, 0, 1) * np.clip((t - size) / .015, 0, 1)
        self.brown -= palm * .16
        self.red += palm * .17
        vein = np.clip(1 - np.abs(noise(34, 11 if s > 0 else 12, (1, .55, 1), p)) / .035, 0, 1) * back
        vein *= np.clip((t - size * .55) / .08, 0, 1) * np.clip((size + .085 - t) / .02, 0, 1)
        self.height += .00016 * ease(vein)
        self.red -= .05 * vein
        for f in FINGERS:
            for joint in "123":
                k, end = at(f + joint + tag).astype(np.float32), TAILS[bone(f + joint + tag)].astype(np.float32)
                close = np.exp(-((p - k) ** 2).sum(1) / (.009 if joint == "1" else .0085) ** 2) * back
                self.red += (.20 if joint == "1" else .14) * close
                if joint != "1":
                    self.height -= .00012 * close * (np.abs(np.sin(((p - k) @ tidy(end - k)) * 2100 + 2 * mid)) < .35)
            self.red += .16 * np.exp(-((p - end) ** 2).sum(1) / .011 ** 2)
            on, how = nail(p, tag, f)
            self.nails = np.maximum(self.nails, on)
            self.along_nail = np.where(on > 0, how, self.along_nail)
        around = np.arctan2(w, x) * .040
        self.scratches(t, around, x, tag, noise, p)
        if tag == "L":   # a plaster on the forearm
            c, n1 = math.cos(.5), math.sin(.5)
            i, k = (t - .118) * c + (around + .012) * n1, -(t - .118) * n1 + (around + .012) * c
            self.cover = np.clip((.0092 - np.hypot(np.maximum(np.abs(i) - .0265, 0), k)) / .0004, 0, 1) * (x > -.03)
            pad = np.clip((.0115 - np.abs(i)) / .0012, 0, 1) * np.clip((.0074 - np.abs(k)) / .0012, 0, 1)
            self.paws = self.cover * paw(i / .0098, k / .0098)
            self.height += self.cover * (.00035 + .0005 * ease(pad))
        else:            # and one around a finger
            a2, b2 = at("Index2R").astype(np.float32), TAILS[bone("Index2R")].astype(np.float32)
            d2 = b2 - a2
            k = ((p - a2) @ d2) / (d2 @ d2)
            off = np.linalg.norm(p - a2 - k[:, None] * d2, axis=1)
            self.cover = np.clip(np.minimum(k - .10, .86 - k) / .02, 0, 1) * (off < .0125)
            self.paws = self.cover * paw(k * 2.6, np.arctan2((p - a2) @ outer, (p - a2) @ thumb) * .96)
            self.height += .0003 * self.cover

    def scratches(self, t, around, x, tag, noise, p):
        """Groups of parallel lines along the arm: start, offset around the arm, length, slant and number of claws."""
        for start, off, length, slant, count in {"R": ((.075, .004, .085, .010, 3), (.150, -.018, .050, -.014, 2)),
                                                 "L": ((.050, .012, .075, -.012, 3), (.165, .000, .040, .010, 3))}[tag]:
            for j in range(count):
                k = (t - start - .006 * j) / (length * (1 - .13 * j))
                gap = np.abs(around - (off + .0062 * j + slant * k + .0009 * np.sin(k * 7 + j)))
                there = (k > 0) * (k < 1) * np.clip(np.minimum(k, 1 - k) * 9, 0, 1) * (x > -.02)
                self.line = np.maximum(self.line, there * np.clip((.00062 - gap) / .0004, 0, 1) * (noise(260, 20 + j, where=p) > -.22))
                self.halo = np.maximum(self.halo, there * np.exp(-(gap / .0026) ** 2))


def paint(skin):
    v, tri = skin["v"], skin["tri"]
    n = mt.normals(v, tri)
    ao = occlusion(v, tri, n)
    tex, hit = rasterise(skin["uv"], tri, np.column_stack([v, n, skin["lips"], skin["lids"], skin["inside"], ao]).astype(np.float32), SIZE)
    data, place = tex[hit], tex[..., :3].copy()
    del tex
    p, up, lips, lids, mouth, ao = data[:, :3], data[:, 3:6], data[:, 6], data[:, 7], data[:, 8], data[:, 9]
    row, col = np.nonzero(hit)
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    q = np.stack([ax, y, z], 1)
    rng = np.random.default_rng(8)

    def noise(freq, seed, squash=(1, 1, 1), where=None):
        f = np.array(squash, np.float32) * freq
        return np.concatenate([lattice(c * f, 1, seed).astype(np.float32) for c in np.array_split(p if where is None else where, 24)]) - .5

    def g(c, r):
        return np.exp(-(((q - np.array(c, np.float32)) / np.array(r, np.float32)) ** 2).sum(1))

    def dots(weight, count, blur, low=.5):
        """Random specks, more of them where the weight is high."""
        total = np.cumsum(weight, dtype=np.float64)
        pick = np.searchsorted(total, rng.random(count) * total[-1])
        img = np.zeros((SIZE, SIZE), np.float32)
        img[row[pick], col[pick]] = rng.uniform(low, 1, count)
        img = cv2.GaussianBlur(img, (0, 0), blur) * (2 * math.pi * blur * blur)
        return np.minimum(img[hit], 1)

    face, arm = (y > 1.5) & (ax < .11), ax > .14
    big, mid, small, fine = noise(22, 1), noise(90, 2), noise(330, 3), noise(1050, 4)
    pale = noise(30, 5)

    # Where the skin is browner and where more blood shines through
    brown = .20 + .16 * big + .10 * mid + .07 * fine
    red = .10 + .12 * pale + .12 * noise(150, 6) + .05 * small
    red += .13 * g((.046, 1.655, .135), (.024, .020, .035)) + .17 * g((0, 1.646, .178), (.013, .012, .02)) + .12 * g((.017, 1.641, .160), (.008, .010, .014))
    red += .15 * ear(p) + .05 * g((0, 1.578, .155), (.02, .012, .03)) + .06 * np.exp(-((lids - 5) / 2.2) ** 2) + .04 * (face & (y < 1.565))
    brown += .10 * np.exp(-((lids - 6) / 2) ** 2) + .05 * g((0, 1.735, .15), (.05, .022, .05)) + .04 * (face & (y < 1.565))
    tired = g((.0315, 1.6715, .147), (.0155, .0048, .02)) + .6 * g((.022, 1.6745, .15), (.007, .005, .02))
    brown += .24 * tired
    red += .04 * tired
    height = -.000045 * np.clip(noise(1500, 7) * 3.2, 0, 1) - .00002 * small      # pores and unevenness
    smooth = .37 + .10 * g((0, 1.70, .16), (.03, .06, .04)) + .07 * g((0, 1.65, .18), (.02, .02, .03)) + .10 * fine
    soft = .50 * np.sin(y * 2 * math.pi / .0155 + 3 * big) * g((0, 1.742, .155), (.05, .011, .03))              # worry lines
    height += .00022 * np.minimum(soft, .12)
    crow = np.abs(np.sin(np.arctan2(y - 1.683, ax - .044) * 5.5)) < .10
    height -= .00018 * crow * g((.0585, 1.683, .118), (.007, .011, .03))

    # Forearms: tanned up to the sleeve, with veins on the back of the hand. Each arm only touches its own pixels.
    line, halo, cover, plaster, nails, along_nail, paws = np.zeros((7, len(p)), np.float32)
    for tag, s in (("L", -1), ("R", 1)):
        here = np.nonzero(p[:, 0] * s > .14)[0]
        own = Arm(p[here], up[here], mid[here], tag, s, noise)
        brown[here] += own.brown
        red[here] += own.red
        height[here] += own.height
        for whole, mine in ((line, own.line), (halo, own.halo), (cover, own.cover), (plaster, own.cover), (nails, own.nails), (along_nail, own.along_nail), (paws, own.paws)):
            whole[here] = mine
    red += .42 * halo
    height += .00012 * halo + .00010 * line

    colour = np.array((.93, .80, .72), np.float32) * np.exp(-np.clip(brown, 0, 2)[:, None] * MELANIN - np.clip(red, 0, 2)[:, None] * BLOOD)
    colour *= (1 + .035 * fine)[:, None]
    freckles = dots(np.clip(g((.04, 1.66, .14), (.035, .025, .04)) + .25 * arm, 0, 1), 900, 1.7, .2)
    colour *= 1 - freckles[:, None] * np.array((.10, .17, .22), np.float32)
    for c, r in (((-.031, 1.642, .143), .0011), ((.052, 1.668, .125), .0008), ((-.045, 1.545, .07), .0013), ((.022, 1.722, .158), .0007)):   # moles
        away = ((p - np.array(c, np.float32)) ** 2).sum(1)
        spot = np.clip((r - np.sqrt(away - away.min())) / .0004, 0, 1)[:, None]
        colour = colour * (1 - .62 * spot * np.array((.8, 1, 1.1), np.float32).clip(0, 1))

    # Lips and the inside of the mouth
    lip = np.clip((7.35 - lips + 1.2 * small) / .75, 0, 1) * face
    crease = noise(1250, 9, (1, .10, .12))
    pink = np.array((.70, .43, .39), np.float32) * (1 + .16 * small + .14 * crease)[:, None]
    colour = colour * (1 - .82 * lip[:, None]) + pink * .82 * lip[:, None]
    height -= lip * .00010 * np.clip(crease * 2.5, 0, 1)
    smooth = smooth * (1 - lip) + lip * (.52 + .2 * crease)
    seam = np.clip((2.6 - lips) / 1.4, 0, 1) * face
    wet = np.maximum(seam, mouth)
    colour = colour * (1 - wet[:, None]) + np.array((.45, .19, .17), np.float32) * wet[:, None] * np.clip(1 - .75 * mouth * np.clip((.150 - z) / .03, 0, 1), .15, 1)[:, None]
    smooth = smooth * (1 - wet) + .72 * wet
    # Rims of the eyelids
    rim = np.clip((3.7 - lids) / 1.0, 0, 1) * face
    colour = colour * (1 - .75 * rim[:, None]) + np.array((.74, .47, .43), np.float32) * .75 * rim[:, None]
    smooth = smooth * (1 - rim) + .68 * rim

    # Stubble, brows and scalp are painted as well, so the strands on top never show bare skin between them
    shade = beard(p, lips) * (1 - mouth) * face * np.clip(1.05 + 1.3 * mid, .4, 1.2)
    specks = dots(shade, 42000, .75)
    colour *= 1 - (.29 * shade)[:, None] * np.array((.92, 1.0, .98), np.float32)
    colour *= 1 - (specks * .62)[:, None] * np.array((.92, .96, .98), np.float32)
    height += .00006 * specks
    smooth -= .08 * shade
    dark = np.array((.125, .082, .058), np.float32)
    under = brow(p) * face * .55
    colour = colour * (1 - under[:, None]) + dark * under[:, None]
    h = scalp(p)
    hairy = np.clip((h + .0025 + .012 * fine + .004 * mid) / .006, 0, 1) * face * (y > 1.58)
    colour = colour * (1 - .90 * hairy[:, None]) + dark * (.90 * hairy * (1 + .5 * fine))[:, None]
    smooth = smooth * (1 - hairy) + .25 * hairy

    # Nails: pink bed, pale half moon and a white edge that could use a file
    edge = np.clip((along_nail - .86 + .03 * mid) / .03, 0, 1)
    moon = np.clip((.20 - along_nail) / .05, 0, 1)
    plate = np.array((.86, .65, .58), np.float32)[None] * (1 - .05 * np.clip(noise(1400, 14), 0, 1))[:, None]
    plate = plate * (1 - .5 * moon[:, None]) + np.array((.90, .78, .72), np.float32) * .5 * moon[:, None]
    plate = plate * (1 - edge[:, None]) + np.array((.88, .84, .77), np.float32) * edge[:, None]
    colour = colour * (1 - nails[:, None]) + plate * nails[:, None]
    smooth = smooth * (1 - nails) + .70 * nails
    height = height * (1 - nails)

    # Dried blood, and the only plasters the vet had left
    colour = colour * (1 - line[:, None]) + np.array((.42, .10, .085), np.float32) * line[:, None]
    tape = (np.array((.20, .47, .62), np.float32) * (1 - paws[:, None]) + np.array((.90, .90, .86), np.float32) * paws[:, None]) * (1 + .05 * fine)[:, None]
    colour = colour * (1 - cover[:, None]) + tape * cover[:, None]
    smooth = smooth * (1 - plaster) + .30 * plaster

    # Light that has bounced around inside skin keeps shadows warm
    ao = np.clip(ao * 1.08, .04, 1)
    colour *= np.stack([ao ** .55, ao ** .85, ao ** .95], 1)
    save("OwnerSkin", hit, np.column_stack([colour, smooth]))
    relief(hit, place, height)


def paw(x, y):
    """A pattern of paw prints, one per unit square, with every other row shifted."""
    x = (x + .5 * (np.floor(y) % 2)) % 1 - .5
    y = y % 1 - .5
    out = np.zeros(len(x), np.float32)
    for dx, dy, rx, ry in ((0, -.12, .17, .13), (-.21, .06, .07, .10), (-.08, .19, .07, .10), (.08, .19, .07, .10), (.21, .06, .07, .10)):
        out = np.maximum(out, np.clip((1 - np.hypot((x - dx) / rx, (y - dy) / ry)) / .25, 0, 1))
    return out


def ease(x):
    return x * x * (3 - 2 * x)


def save(name, hit, values):
    """Bleeds colours past the UV islands, so distant mip levels stay clean, and writes the texture."""
    img = np.zeros((*hit.shape, 4), np.uint8)
    img[hit] = (np.clip(values, 0, 1) * 255 + .5).astype(np.uint8)
    _, lab = cv2.distanceTransformWithLabels((~hit).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros((lab.max() + 1, 4), np.uint8)
    lut[lab[hit]] = img[hit]
    Image.fromarray(lut[lab][::-1], "RGBA").save(ART / f"Textures/{name}.png")


def relief(hit, place, height, size=2048):
    """Turns heights in metres into a normal map."""
    full = np.zeros(hit.shape, np.float32)
    full[hit] = height
    solid = hit.astype(np.float32)
    half = lambda a: cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA)
    share = half(solid)
    h = half(full) / np.maximum(share, 1e-3)
    pos = half(place * solid[..., None]) / np.maximum(share, 1e-3)[..., None]
    whole = cv2.erode((share > .99).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    grad = lambda a, axis: (np.roll(a, -1, axis) - np.roll(a, 1, axis)) / 2
    out = np.zeros((size, size, 3), np.float32)
    for axis, k in ((1, 0), (0, 1)):
        step = np.linalg.norm(grad(pos, axis), axis=-1)
        out[..., k] = np.where(whole, -grad(h, axis) / np.maximum(step, 2e-5), 0)
    out[..., 2] = 1
    out /= np.linalg.norm(out, axis=-1, keepdims=True)
    Image.fromarray(((out[::-1] * .5 + .5) * 255 + .5).astype(np.uint8), "RGB").save(ART / "Textures/OwnerSkin_N.png")
