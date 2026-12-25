"""Sculpts, paints, rigs and exports the cat: Models/Cat.fbx, Textures/CatFur.png and Textures/CatEye.png.

Run with the bpy package (pip install bpy numpy opencv-python scikit-image pillow): python tools/art/make_cat.py
Coordinates are Unity's: x right, y up, z forward, in metres. The body is a blend of simple volumes, so changing the cat's
build means changing the numbers in sculpt(). The fur is a stack of shells that are cut into hairs by the texture's alpha.
"""
import math
import sys
from pathlib import Path

import bpy
import cv2
import numpy as np
from mathutils import Vector
from PIL import Image
from skimage.measure import marching_cubes

ART = Path(__file__).resolve().parents[2] / "Assets/Scruffed"
SHELLS, FACES, TEX = 16, 15000, 2048

# name: (parent, start, end, reach). Left is -x. Mirrored bones are added below.
BONES = {
    "Hips": (None, (0, .212, -.13), (0, .212, -.05), .085),
    "Spine": ("Hips", (0, .212, -.05), (0, .212, .04), .09),
    "Chest": ("Spine", (0, .212, .04), (0, .225, .135), .085),
    "Neck": ("Chest", (0, .235, .14), (0, .295, .195), .055),
    "Head": ("Neck", (0, .298, .2), (0, .325, .27), .065),
}
SIDE = {
    "Ear": ("Head", (.034, .362, .222), (.047, .408, .22), .02),
    "FrontUpper": ("Chest", (.046, .2, .1), (.054, .132, .082), .038),
    "FrontLower": ("FrontUpper", (.054, .132, .082), (.05, .045, .1), .022),
    "FrontPaw": ("FrontLower", (.05, .045, .1), (.05, .014, .128), .02),
    "BackUpper": ("Hips", (.05, .19, -.135), (.064, .122, -.095), .048),
    "BackLower": ("BackUpper", (.064, .122, -.095), (.054, .078, -.182), .025),
    "BackPaw": ("BackLower", (.054, .078, -.182), (.053, .014, -.14), .02),
}
for n, (p, a, b, r) in SIDE.items():
    for s, tag in ((1, "R"), (-1, "L")):
        BONES[n + tag] = (p + tag if p in SIDE else p, (a[0] * s, *a[1:]), (b[0] * s, *b[1:]), r)
for i in range(6):
    BONES[f"Tail{i + 1}"] = (f"Tail{i}" if i else "Hips", (0, .236 + .002 * i, -.2 - .046 * i), (0, .238 + .002 * i, -.246 - .046 * i), .02)


# ---------- Sculpting ----------

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def cone(p, a, b, ra, rb, squash=(1, 1, 1)):
    """Distance to a limb that goes from a to b and changes thickness on the way."""
    s = np.array(squash, np.float32)
    q, a, b = p * s, np.array(a, np.float32) * s, np.array(b, np.float32) * s
    d = b - a
    t = np.clip(((q - a) @ d) / (d @ d + 1e-12), 0, 1)
    return np.linalg.norm(q - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)


def ball(p, c, r):
    r = np.array(r if np.ndim(r) else (r, r, r), np.float32)
    q = (p - np.array(c, np.float32)) / r
    return (np.linalg.norm(q, axis=-1) - 1) * r.min()


def sculpt(p):
    """Signed distance to the skin for points with x >= 0."""
    flat = (1.06, 1, 1)
    d = cone(p, (0, .207, .112), (0, .2, .02), .071, .085, flat)
    d = smin(d, cone(p, (0, .2, .02), (0, .186, -.075), .085, .093, flat), .03)
    d = smin(d, cone(p, (0, .186, -.075), (0, .203, -.16), .093, .074, flat), .03)
    d = smin(d, ball(p, (0, .21, -.18), (.054, .056, .044)), .03)
    d = smin(d, cone(p, (0, .23, .13), (0, .297, .2), .056, .043), .035)
    # Shoulders, legs and paws
    d = smin(d, cone(p, (.042, .205, .1), (.053, .135, .083), .038, .0255), .028)
    d = smin(d, cone(p, (.053, .135, .083), (.05, .048, .1), .0235, .0145), .014)
    d = smin(d, cone(p, (.044, .195, -.135), (.06, .128, -.1), .05, .032), .03)
    d = smin(d, cone(p, (.06, .128, -.1), (.054, .08, -.18), .029, .0135), .016)
    d = smin(d, cone(p, (.054, .08, -.18), (.053, .026, -.162), .0135, .0135), .01)
    for x, z in ((.05, .116), (.053, -.146)):
        d = smin(d, ball(p, (x, .016, z), (.0195, .0155, .026)), .012)
        for i, dx in enumerate((-.0135, -.0048, .0048, .0135)):
            d = smin(d, ball(p, (x + dx, .0115, z + (.0165 if i in (0, 3) else .0215)), (.0066, .0098, .0098)), .004)
    # Head
    h = ball(p, (0, .328, .232), (.049, .044, .05))
    h = smin(h, ball(p, (.024, .311, .245), (.029, .027, .03)), .018)
    h = smin(h, cone(p, (0, .344, .252), (0, .3215, .287), .019, .0095), .014)
    h = smin(h, ball(p, (.0105, .308, .284), (.0142, .0118, .0142)), .007)
    h = smin(h, ball(p, (0, .2955, .276), (.0125, .0095, .0145)), .007)
    h = smin(h, ball(p, (0, .3185, .2955), (.0068, .0046, .0052)), .003)
    eye = np.array((.0235, .331, .2685), np.float32)
    h = -smin(-h, np.linalg.norm(p - eye - np.array((.002, 0, .009), np.float32), axis=-1) - .0125, .006)
    # Eyelids: a thin shell around the eyeball with an almond-shaped opening
    q = p - eye
    r = np.linalg.norm(q, axis=-1)
    out = np.array((.36, .06, .93), np.float32)
    out /= np.linalg.norm(out)
    side = np.cross((0, 1, 0), out)
    side /= np.linalg.norm(side)
    up = np.cross(out, side)
    u, v, w = q @ side.astype(np.float32), q @ up.astype(np.float32), q @ out.astype(np.float32)
    v = v - .28 * u
    gap = np.maximum(np.hypot(u, v + .0062) - .0142, np.hypot(u, v - .0062) - .0142)
    lid = np.maximum(np.abs(r - .0142) - .0014, -gap)
    lid = np.where(w > -.002, lid, .01)
    h = smin(h, lid, .0035)
    # Mouth crease
    for a, b in (((0, .3125, .3), (0, .3035, .299)), ((0, .3035, .299), (.0115, .3, .2925)), ((.0115, .3, .2925), (.02, .3035, .279))):
        h = -smin(-h, cone(p, a, b, .0011, .0011), .0014)
    # Ears: curved sheets, open to the front and slightly outwards
    c, s = math.cos(-.30), math.sin(-.30)
    e = p - np.array((.0315, .3575, .224), np.float32)
    ex, ey = e[..., 0] * c + e[..., 1] * s, -e[..., 0] * s + e[..., 1] * c
    c, s = math.cos(.42), math.sin(.42)
    ex, ez = ex * c - e[..., 2] * s, ex * s + e[..., 2] * c
    t = np.clip(ey / .054, 0, 1)
    half = .0235 * (1 - t ** 1.45) + .0012
    bend = -.0105 + 15 * ex ** 2 * (1 - .4 * t) - .004 * t
    ear = np.maximum.reduce([np.abs(ez - bend) - (.0034 - .0014 * t), (np.abs(ex) - half) * .9, ey - .054, -.02 - ey])
    h = smin(h, ear, .007)
    d = smin(d, h, .022)
    for i in range(6):
        _, a, b, _ = BONES[f"Tail{i + 1}"]
        d = smin(d, cone(p, a if i else (0, .225, -.175), b, .0165 - .0013 * i, .0152 - .0013 * i), .016 if i == 0 else .004)
    return d


def build_mesh(step=.0016):
    lo, hi = np.array((0, -.008, -.51)), np.array((.115, .43, .325))
    n = np.ceil((hi - lo) / step).astype(int)
    ys, zs = lo[1] + step * np.arange(n[1]), lo[2] + step * np.arange(n[2])
    half = np.empty(n, np.float32)
    yz = np.stack(np.meshgrid(ys, zs, indexing="ij"), -1).astype(np.float32)
    for i in range(n[0]):
        half[i] = sculpt(np.concatenate([np.full(yz.shape[:2] + (1,), i * step, np.float32), yz], -1))
    vol = np.concatenate([half[:0:-1], half], 0)
    v, f, _, _ = marching_cubes(vol, 0.0, spacing=(step,) * 3)
    v = v + np.array((-(n[0] - 1) * step, lo[1], lo[2]))
    return v, f


# ---------- Colour ----------

def lattice(p, freq, seed):
    """Smooth 3D value noise in 0..1."""
    r = np.random.default_rng(seed).random((32, 32, 32)).astype(np.float32)
    q = p * freq + 100
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for c in np.ndindex(2, 2, 2):
        w = np.prod(np.where(np.array(c) == 1, f, 1 - f), axis=-1)
        out = out + w * r[tuple(((i[..., k] + c[k]) % 32) for k in range(3))]
    return out


def blob(p, c, r):
    return 1 - np.linalg.norm((p - np.array(c)) / np.array(r), axis=-1)


def pattern(p):
    """(blackness, pinkness, fur length in metres) for points on the skin."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = np.abs(x)
    wob = p + (np.stack([lattice(p, 38, s) for s in (1, 2, 3)], -1) - .5) * .028 + (np.stack([lattice(p, 130, s) for s in (4, 5, 6)], -1) - .5) * .009
    wa = np.abs(wob[..., 0])
    m = np.full(x.shape, -1.0)
    for c, r in (((.045, .27, -.11), (.075, .07, .085)), ((-.075, .235, .035), (.05, .065, .06)), ((-.02, .275, -.17), (.07, .055, .05)),
                 ((.09, .215, .045), (.03, .032, .036))):
        m = np.maximum(m, blob(wob, c, r))
    m = np.maximum(m, np.minimum(np.minimum((-.185 - wob[..., 2]) / .03, (y - .175) / .02), 1))   # tail
    head = np.clip((z - .185) / .012, -1, 1)
    mask = np.minimum(np.minimum((wob[..., 1] - .322 + (wa - .02) * .35) / .012, (wa - .0045 - np.clip(.352 - wob[..., 1], 0, 1) * .16) / .006), head)
    mask = np.maximum(mask, np.minimum(np.minimum((y - .352) / .01, (wa - .003) / .004), np.clip((z - .15) / .02, -1, 1)))
    black = np.clip(np.maximum(m * 5, mask) * 2.0 + .5, 0, 1)
    nose = np.clip(1.25 - np.linalg.norm((p - np.array((0, .3185, .2985))) / np.array((.0074, .0048, .0062)), axis=-1), 0, 1)
    ear_front = np.clip((y - .368) / .008, 0, 1) * np.clip((ax - .022) / .005, 0, 1) * np.clip((z - .2195) / .003, 0, 1)
    pads = np.clip((.0035 - y) / .002, 0, 1)
    pink = np.clip(np.maximum.reduce([nose * 2.2, ear_front * .85, pads]), 0, 1)
    eye = np.linalg.norm(np.stack([ax - .0235, y - .331, z - .2685], -1), axis=-1)
    length = np.full(x.shape, .0125)
    length = np.where(y < .15, np.interp(y, (0, .04, .15), (.0014, .0038, .0125)), length)
    length = np.where((np.abs(y - .17) < .06) & (ax < .05) & (np.abs(z + .03) < .13), .0135, length)
    length = np.where(z < -.19, .0135, length)
    face = np.clip((z - .195) / .03, 0, 1)
    face_len = np.clip(.0085 - (z - .225) * .125, .0016, .0085)
    length = length * (1 - face) + face_len * face
    length = np.where(y > .362, np.minimum(length, .0026), length)
    length = np.minimum(length, np.clip((eye - .0158) * .5, 0, 1))
    length = length * (1 - np.clip(nose * 3, 0, 1)) * (1 - pads)
    return black, pink, length


def rasterise(uv, faces, attr, size):
    """Interpolates a per-vertex attribute over the UV layout."""
    out, hit = np.zeros((size, size, attr.shape[1]), np.float32), np.zeros((size, size), bool)
    px = uv * size - .5
    for t in range(len(faces)):
        a, b, c = px[t]
        x0, y0 = np.floor(px[t].min(0)).astype(int) - 1
        x1, y1 = np.ceil(px[t].max(0)).astype(int) + 1
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size - 1), min(y1, size - 1)
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9 or x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        wa = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / den
        wb = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / den
        wc = 1 - wa - wb
        m = (wa > -.08) & (wb > -.08) & (wc > -.08)
        w = np.stack([wa[m], wb[m], wc[m]], -1)
        out[gy[m], gx[m]] = w @ attr[faces[t]]
        hit[gy[m], gx[m]] = True
    return out, hit


def paint(uv, faces, verts):
    pos, hit = rasterise(uv, faces, verts.astype(np.float32), TEX)
    p = pos[hit]
    black, pink, _ = pattern(p)
    r = np.random.default_rng(2)
    # Hairs: random dots about 1 mm apart, gathered into clumps so the coat still has texture from a distance
    dots = cv2.GaussianBlur(r.standard_normal((TEX, TEX)).astype(np.float32), (0, 0), .85)
    clump = cv2.GaussianBlur(r.standard_normal((TEX, TEX)).astype(np.float32), (0, 0), 4)
    rank = lambda a: (np.argsort(np.argsort(a[hit])) / hit.sum()).astype(np.float32)
    strand = .86 * rank(dots) + .14 * rank(clump)
    strand = np.argsort(np.argsort(strand)) / len(strand)
    tone = 1 + .16 * (strand - .5) + .12 * (lattice(p, 60, 9) - .5)
    white, dark = np.array((.90, .875, .83)), np.array((.030, .027, .027))
    warm = np.clip(lattice(p, 22, 12) * 1.6 - .5, 0, 1)[..., None]
    c = white * (1 - .05 * warm * np.array((.2, .6, 1.2)))
    c = c * (1 - black[..., None]) + dark * (1 + .9 * (strand[..., None] - .4)) * black[..., None]
    c = c * tone[..., None]
    skin = np.array((.74, .50, .47)) * (.85 + .3 * lattice(p, 300, 5)[..., None])
    c = c * (1 - pink[..., None]) + skin * pink[..., None]
    # Dark eye rims and mouth line
    ax = np.abs(p[:, 0])
    eye = np.linalg.norm(np.stack([ax - .0235, p[:, 1] - .331, p[:, 2] - .2685], -1), axis=-1)
    rim = np.clip((.0152 - eye) / .0012, 0, 1) * (p[:, 2] > .262)
    mouth = np.minimum.reduce([cone(np.stack([ax, p[:, 1], p[:, 2]], -1), a, b, 0, 0) for a, b in (((0, .3125, .3), (0, .3035, .299)), ((0, .3035, .299), (.0115, .3, .2925)), ((.0115, .3, .2925), (.02, .3035, .279)))])
    dirt = np.maximum(rim, .75 * np.clip((.0019 - mouth) / .0010, 0, 1))[..., None]
    c = c * (1 - dirt) + np.array((.06, .04, .04)) * dirt
    img = np.zeros((TEX, TEX, 4), np.float32)
    img[hit, :3], img[hit, 3] = np.clip(c, 0, 1), .04 + .95 * strand
    # Bleed colours past the UV islands so distant mip levels stay clean
    todo = (~hit).astype(np.uint8)
    _, lab = cv2.distanceTransformWithLabels(todo, cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros((lab.max() + 1, 4), np.float32)
    lut[lab[hit]] = img[hit]
    img = lut[lab]
    Image.fromarray((np.clip(img, 0, 1)[::-1] * 255 + .5).astype(np.uint8), "RGBA").save(ART / "Textures/CatFur.png")

    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n * 2 - 1
    rad, ang = np.hypot(x, y), np.arctan2(y, x)
    fib = np.interp(ang, np.linspace(-np.pi, np.pi, 260), cv2.GaussianBlur(r.random((1, 260)).astype(np.float32), (0, 0), .8)[0])
    t = np.clip(rad / .86, 0, 1)[..., None]
    iris = np.array((.66, .60, .13)) * (1 - t) + np.array((.27, .47, .16)) * t
    iris = iris * (.62 + .75 * fib[..., None]) * (1 - .75 * np.clip((rad - .74) / .12, 0, 1)[..., None])
    pupil = np.clip((1 - np.hypot(x / .25, y / .70)) * 9, 0, 1)[..., None]
    iris = iris * (1 - pupil) + .008 * pupil
    out = np.clip((rad - .86) / .03, 0, 1)[..., None]
    iris = iris * (1 - out) + np.array((.05, .035, .03)) * out
    Image.fromarray((np.clip(np.dstack([iris, np.ones((n, n))]), 0, 1) * 255).astype(np.uint8), "RGBA").save(ART / "Textures/CatEye.png")


# ---------- Rig ----------

def weights(v):
    names = list(BONES)
    w = np.zeros((len(v), len(names)), np.float64)
    for i, n in enumerate(names):
        _, a, b, reach = BONES[n]
        d = np.maximum(cone(v.astype(np.float32), a, b, 0, 0), 1e-4)
        w[:, i] = np.minimum((reach / d) ** 5, 1e6)
        if a[0] != 0:
            w[:, i] *= np.clip((v[:, 0] * np.sign(a[0]) + .012) / .024, 0, 1)
        if n.startswith("Ear"):
            w[:, i] *= np.clip((v[:, 1] - .355) / .02, 0, 1)
        elif n == "Head":
            w[:, i] *= np.clip((v[:, 2] - .17) / .04, 0, 1)
        elif n.startswith("Tail"):
            w[:, i] *= np.clip((-.185 - v[:, 2]) / .03, 0, 1)
        elif not n.startswith(("Front", "Back")):
            w[:, i] *= np.clip((v[:, 1] - .06) / .08, 0.0, 1) + 1e-9
    w[(v[:, 2] > .235)] = 0
    w[(v[:, 2] > .235), names.index("Head")] = 1
    ears = (v[:, 1] > .366)
    for tag, s in (("R", 1), ("L", -1)):
        m = ears & (v[:, 0] * s > 0)
        k = np.clip((v[m, 1] - .366) / .012, 0, 1)
        w[m] = 0
        w[m, names.index("Head")], w[m, names.index("Ear" + tag)] = 1 - k, k
    return w / w.sum(1, keepdims=True)


def smooth_weights(w, faces, rounds=6):
    n = len(w)
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    count = np.bincount(e[:, 0], minlength=n)[:, None]
    for _ in range(rounds):
        s = np.zeros_like(w)
        np.add.at(s, e[:, 0], w[e[:, 1]])
        w = .5 * w + .5 * s / np.maximum(count, 1)
    top = np.argsort(-w, 1)[:, :4]
    keep = np.zeros_like(w)
    np.put_along_axis(keep, top, np.take_along_axis(w, top, 1), 1)
    return keep / keep.sum(1, keepdims=True)


def b(p):
    """Unity to Blender. Unity mirrors X when it imports."""
    return -p[0], -p[2], p[1]


def make_object(name, verts, faces, uvs, mats, face_mats, w, rig, bones=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([b(p) for p in verts], [], [tuple(reversed(f)) for f in faces.tolist()])
    lay = me.uv_layers.new(name="UVMap")
    lay.data.foreach_set("uv", uvs[:, ::-1].reshape(-1).astype(np.float32))
    for m in mats:
        me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set("material_index", face_mats.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for i, n in enumerate(bones or BONES):
        g = ob.vertex_groups.new(name=n)
        idx = np.nonzero(w[:, i] > 1e-3)[0]
        for k in idx.tolist():
            g.add([k], float(w[k, i]), "REPLACE")
    ob.parent = rig
    ob.modifiers.new("Rig", "ARMATURE").object = rig
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    v, f = build_mesh()
    print("sculpted", len(v), "vertices")
    me = bpy.data.meshes.new("raw")
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new("raw", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    s = ob.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = .5, 2
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio = FACES / len(f)
    for m in ("s", "d"):
        bpy.ops.object.modifier_apply(modifier=m)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data
    v = np.array([p.co for p in me.vertices])
    f = np.array([tuple(p.vertices) for p in me.polygons])
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    normal = np.array([p.vector for p in me.vertex_normals])
    bpy.data.objects.remove(ob)
    print("reduced to", len(v), "vertices")
    paint(uv, f, v)

    arm = bpy.data.armatures.new("CatRig")
    rig = bpy.data.objects.new("CatRig", arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (parent, a, e, _) in BONES.items():
        bone = arm.edit_bones.new(n)
        bone.head, bone.tail = b(a), b(e)
        bone.parent = arm.edit_bones[parent] if parent else None
    bpy.ops.object.mode_set(mode="OBJECT")

    w = smooth_weights(weights(v), f)
    make_object("CatBody", v, f, uv, ["CatSkin"], np.zeros(len(f)), w, rig)

    # Fur: copies of the skin, each a little further out and swept backwards along the lie of the coat
    _, _, length = pattern(v)
    length = length * (.86 + .28 * lattice(v, 45, 8))
    sweep = np.stack([v[:, 0] * .8, np.full(len(v), -.55), np.where(v[:, 2] > .2, -.5, -1.0)], -1)
    legs = np.clip((.15 - v[:, 1]) / .05, 0, 1)[:, None]
    sweep = sweep * (1 - legs) + np.array((0, -1, -.15)) * legs
    sweep -= normal * (sweep * normal).sum(1, keepdims=True)
    sweep /= np.linalg.norm(sweep, axis=1, keepdims=True) + 1e-6
    hairy = (length[f] > .0009).all(1)
    vs, fs, us, ms = [], [], [], []
    for i in range(1, SHELLS + 1):
        t = i / SHELLS
        vs.append(v + normal * (length * t * (1 - .28 * t))[:, None] + sweep * (length * .5 * t ** 1.6)[:, None])
        fs.append(f[hairy] + len(v) * (i - 1))
        us.append(uv[hairy])
        ms.append(np.full(hairy.sum(), i - 1))
    make_object("CatFur", np.concatenate(vs), np.concatenate(fs), np.concatenate(us), [f"CatFur{i:02d}" for i in range(1, SHELLS + 1)],
                np.concatenate(ms), np.tile(w, (SHELLS, 1)), rig)

    # Eyes and whiskers follow the head
    vs, fs, us = [], [], []
    out = np.array((.36, .06, .93)) / np.linalg.norm((.36, .06, .93))
    for s in (1, -1):
        o = out * np.array((s, 1, 1))
        side = np.cross((0, 1, 0), o)
        side /= np.linalg.norm(side)
        up = np.cross(o, side)
        base = sum(len(a) for a in vs)
        rings, steps = 14, 32
        pts, tex = [np.array((s * .0235, .331, .2685)) + o * .0133], [(.5, .5)]
        for i in range(1, rings + 1):
            a = i / rings * 1.75
            for j in range(steps):
                q = 2 * math.pi * j / steps
                pts.append(np.array((s * .0235, .331, .2685)) + .0133 * (o * math.cos(a) + math.sin(a) * (side * math.cos(q) + up * math.sin(q))))
                rr = min(a / 1.12, 1) * .5
                tex.append((.5 + rr * math.cos(q), .5 + rr * math.sin(q)))
        tri = [(0, 1 + j, 1 + (j + 1) % steps) for j in range(steps)]
        for i in range(rings - 1):
            for j in range(steps):
                a0, a1 = 1 + i * steps + j, 1 + i * steps + (j + 1) % steps
                tri += [(a0, a0 + steps, a1 + steps), (a0, a1 + steps, a1)]
        vs.append(np.array(pts))
        fs.append(np.array(tri) + base)
        us.append(np.array(tex)[np.array(tri)])
    ev, ef, eu = np.concatenate(vs), np.concatenate(fs), np.concatenate(us)
    head = np.zeros((len(ev), len(BONES)))
    head[:, list(BONES).index("Head")] = 1
    make_object("CatEyes", ev, ef, eu, ["CatEye"], np.zeros(len(ef)), head, rig)

    rng, vs, fs = np.random.default_rng(6), [], []
    for s in (1, -1):
        for k in range(12):
            row, col = divmod(k, 4)
            start = np.array((s * (.0125 + .0025 * col), .3105 - .0042 * row, .2925 - .0035 * col))
            if k >= 10:
                start = np.array((s * .02, .351 + .001 * k, .268))
            tip = np.array((s * rng.uniform(.055, .075), (.010 - .012 * row) + rng.uniform(-.004, .004) + (.04 if k >= 10 else 0), rng.uniform(-.018, .012)))
            n, ring = 10, 4
            base = sum(len(a) for a in vs)
            pts = []
            for i in range(n + 1):
                t = i / n
                r0 = .0002 if k >= 10 else .00036
                c = start + tip * t + np.array((0, -.014, -.012)) * t ** 2
                r = r0 * (1 - .85 * t)
                pts += [c + np.array((0, math.cos(a), math.sin(a))) * r for a in np.arange(ring) * 2 * math.pi / ring]
            tri = []
            for i in range(n):
                for j in range(ring):
                    a0, a1 = i * ring + j, i * ring + (j + 1) % ring
                    q = [(a0, a1, a1 + ring), (a0, a1 + ring, a0 + ring)]
                    tri += q if s < 0 else [t[::-1] for t in q]
            vs.append(np.array(pts))
            fs.append(np.array(tri) + base)
    wv, wf = np.concatenate(vs), np.concatenate(fs)
    head = np.zeros((len(wv), len(BONES)))
    head[:, list(BONES).index("Head")] = 1
    make_object("CatWhiskers", wv, wf, np.zeros((len(wf), 3, 2)), ["CatWhisker"], np.zeros(len(wf)), head, rig)

    for o in bpy.context.scene.objects:
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(ART / "Models/Cat.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=False,
                             add_leaf_bones=False, mesh_smooth_type="FACE", use_mesh_modifiers=False, bake_anim=False)
    if len(sys.argv) > 1:   # skeleton in Unity space, for testing the animation code outside Unity
        Path(sys.argv[1]).write_text("\n".join(f"{n}|{p or ''}|{a[0]} {a[1]} {a[2]}" for n, (p, a, _, _) in BONES.items()))


if __name__ == "__main__":
    main()
