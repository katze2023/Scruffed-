"""Sculpts, paints, rigs and exports the owner: Models/Owner.fbx and Textures/OwnerSkin.png.

Run with the bpy package: python tools/art/make_owner.py
Coordinates are Unity's: x right, y up, z forward, in metres. He is 1.78 m tall and has not slept well since adopting the cat.
"""
import math
import sys
from pathlib import Path

import bpy
import cv2
import numpy as np
from PIL import Image
from skimage.measure import marching_cubes

from make_cat import ART, b, ball, cone, lattice, make_object, rasterise, smin, smooth_weights

BONES = {
    "Hips": (None, (0, .98, 0), (0, 1.06, 0), .15),
    "Spine": ("Hips", (0, 1.06, 0), (0, 1.22, -.005), .15),
    "Chest": ("Spine", (0, 1.22, -.005), (0, 1.44, -.015), .16),
    "Neck": ("Chest", (0, 1.47, -.02), (0, 1.56, .0), .06),
    "Head": ("Neck", (0, 1.57, .005), (0, 1.72, .02), .1),
}
SIDE = {
    "Shoulder": ("Chest", (.05, 1.43, -.015), (.165, 1.43, -.02), .06),
    "UpperArm": ("Shoulder", (.175, 1.425, -.02), (.275, 1.17, -.03), .055),
    "LowerArm": ("UpperArm", (.275, 1.17, -.03), (.345, .935, .02), .045),
    "Hand": ("LowerArm", (.345, .935, .02), (.375, .84, .045), .04),
    "Fingers": ("Hand", (.37, .855, .045), (.385, .765, .065), .035),
    "UpperLeg": ("Hips", (.095, .94, 0), (.105, .515, .012), .09),
    "LowerLeg": ("UpperLeg", (.105, .515, .012), (.11, .09, -.03), .06),
    "Foot": ("LowerLeg", (.11, .09, -.03), (.122, .03, .13), .055),
}
for n, (p, a, e, r) in SIDE.items():
    for s, tag in ((1, "R"), (-1, "L")):
        BONES[n + tag] = (p + tag if p in SIDE else p, (a[0] * s, *a[1:]), (e[0] * s, *e[1:]), r)
NAMES = list(BONES)
EYE = np.array((.0315, 1.668, .0745), np.float32)


def bump(p, freq, seed):
    return lattice(p, freq, seed) - .5


def head(p):
    d = ball(p, (0, 1.695, .0), (.077, .092, .097))
    d = smin(d, ball(p, (0, 1.655, .035), (.064, .07, .06)), .03)
    d = smin(d, cone(p, (.042, 1.612, .012), (.012, 1.578, .07), .021, .017), .03)       # jaw
    d = smin(d, ball(p, (0, 1.578, .078), (.019, .015, .016)), .018)                      # chin
    d = smin(d, ball(p, (.043, 1.64, .058), (.022, .018, .02)), .02)                      # cheekbone
    d = smin(d, cone(p, (.012, 1.687, .087), (.045, 1.688, .069), .0095, .009), .012)     # brow
    d = smin(d, cone(p, (0, 1.68, .088), (0, 1.643, .108), .0075, .0095), .009)           # nose
    d = smin(d, ball(p, (0, 1.6385, .1075), (.0095, .0085, .0095)), .006)
    d = smin(d, ball(p, (.0105, 1.6365, .098), (.0065, .0065, .0085)), .004)
    socket = np.linalg.norm(p - EYE - np.array((.0, 0, .009), np.float32), axis=-1) - .0135
    d = -smin(-d, socket, .008)
    q = p - EYE
    r = np.linalg.norm(q, axis=-1)
    gap = np.maximum(np.hypot(q[..., 0], q[..., 1] + .0128) - .0162, np.hypot(q[..., 0], q[..., 1] - .0098) - .0150)
    lid = np.where(q[..., 2] > .001, np.maximum(np.abs(r - .0137) - .0013, -gap), .01)
    d = smin(d, lid, .004)
    # Lips
    d = smin(d, cone(p, (0, 1.6155, .0905), (.0225, 1.6115, .0795), .0050, .0022), .006)
    d = smin(d, cone(p, (0, 1.6055, .0895), (.020, 1.6095, .0795), .0055, .0022), .006)
    d = -smin(-d, cone(p, (0, 1.6107, .0962), (.0240, 1.6098, .0815), .0009, .0009), .0016)
    d = -smin(-d, cone(p, (.018, 1.638, .095), (.034, 1.612, .078), .0005, .0004), .003)  # smile line
    # Ear
    c, s = math.cos(.35), math.sin(.35)
    e = p - np.array((.0775, 1.655, -.004), np.float32)
    ex, ez = e[..., 0] * c + e[..., 2] * s, -e[..., 0] * s + e[..., 2] * c
    ring = np.hypot(np.hypot(e[..., 1] / 1.75, ez) - .0135, ex) - .0032
    ear = np.maximum(np.hypot(np.hypot(e[..., 1] / 1.75, ez) / .0165, ex / .0035) - 1, -1) * .0035
    return smin(d, smin(ring, ear, .003), .006)


def skin(p):
    d = head(p)
    d = smin(d, cone(p, (0, 1.60, -.004), (0, 1.47, -.022), .0475, .052), .025)
    d = smin(d, cone(p, (0, 1.485, -.03), (.12, 1.435, -.03), .042, .04), .04)
    for part, ra, rb in (("UpperArm", .047, .038), ("LowerArm", .040, .0245)):
        _, a, e, _ = BONES[part + "R"]
        d = smin(d, cone(p, a, e, ra, rb), .02)
    d = smin(d, cone(p, (.288, 1.12, -.02), (.315, 1.04, -.005), .037, .03), .02)
    # Hand: palm, four fingers and a thumb
    d = smin(d, cone(p, (.352, .915, .025), (.374, .862, .043), .0215, .025, (1.25, 1, 1)), .015)
    for i, (dz, reach, r) in enumerate(((.024, .083, .0085), (.008, .092, .009), (-.008, .086, .0085), (-.022, .07, .0076))):
        k = (.377 + .001 * i, .848, .047 + dz)
        m = (.386, .848 - reach * .5, .054 + dz * 1.02)
        t = (.381, .848 - reach, .062 + dz * .98)
        d = smin(d, smin(cone(p, k, m, r, r * .93), cone(p, m, t, r * .93, r * .78), .002), .007)
    d = smin(d, smin(cone(p, (.352, .905, .042), (.348, .868, .076), .0135, .0105), cone(p, (.348, .868, .076), (.355, .836, .089), .0105, .0085), .004), .01)
    # Ankles
    d = np.minimum(d, cone(p, (.108, .3, -.02), (.11, .06, -.032), .045, .036))
    return d


def shirt(p):
    d = cone(p, (0, 1.38, -.01), (0, 1.22, 0), .118, .122, (.74, 1, 1.05))
    d = smin(d, cone(p, (0, 1.22, 0), (0, 1.0, .004), .122, .142, (.78, 1, 1.0)), .06)
    d = smin(d, ball(p, (.06, .95, -.03), (.118, .11, .118)), .05)
    d = smin(d, ball(p, (0, 1.13, .05), (.125, .12, .095)), .06)                           # a modest belly
    d = smin(d, cone(p, (0, 1.455, -.022), (.165, 1.425, -.022), .058, .062), .05)
    d = smin(d, cone(p, (.07, 1.35, .035), (.085, 1.33, .03), .07, .07), .05)
    arm = cone(p, (.17, 1.425, -.022), (.246, 1.245, -.028), .064, .066)
    d = smin(d, arm, .035)
    folds = bump(p * np.array((1, .55, 1), np.float32), 17, 31) * .012 + bump(p, 40, 32) * .003
    d = d + folds * np.clip((1.42 - p[..., 1]) / .15, .15, 1) - .004
    a, e = np.array((.17, 1.425, -.022)), np.array((.246, 1.245, -.028))
    along = (p - a.astype(np.float32)) @ ((e - a) / np.linalg.norm(e - a)).astype(np.float32)
    cuff = np.maximum(along - .185, .15 - p[..., 0])
    sleeve = (p[..., 0] > .15) & (p[..., 1] > 1.13)
    solid = np.maximum(d, np.where(sleeve, cuff, .93 - p[..., 1]))
    hollow = np.maximum(d + .006, np.where(sleeve, along - 9, -9))
    solid = np.maximum(solid, -np.where((along > .15) & sleeve & (p[..., 0] > .18) | (p[..., 1] < .97), hollow, 9))
    neck = np.linalg.norm((p - np.array((0, 1.515, .012), np.float32)) * np.array((1, 1, .95), np.float32), axis=-1) - .071
    solid = -smin(-solid, neck, .003)
    collar = np.hypot(np.hypot(p[..., 0], (p[..., 2] - .002) * .96) - .0600, p[..., 1] - 1.4800 + .30 * (p[..., 2] - .0)) - .0055
    return np.minimum(solid, collar)


def trousers(p):
    d = smin(cone(p, (0, 1.03, .002), (0, .93, -.005), .108, .116, (.80, 1, 1.0)), ball(p, (.07, .93, -.045), (.078, .085, .078)), .05)
    leg = smin(cone(p, (.092, .9, -.004), (.105, .52, .012), .092, .067), cone(p, (.105, .52, .012), (.11, .1, -.022), .067, .060), .03)
    d = smin(d, leg, .04)
    stack = np.exp(-((p[..., 1] - .17) / .10) ** 2) * np.sin(p[..., 1] * 150 + 5 * bump(p, 14, 41)) * .0045
    knee = np.exp(-((p[..., 1] - .52) / .09) ** 2) * np.sin(p[..., 1] * 95 + 7 * bump(p, 11, 44)) * .003
    d = d + bump(p * np.array((1, .45, 1), np.float32), 20, 42) * .012 + stack + knee
    cuff = cone(p, (.11, .115, -.022), (.11, .08, -.024), .047, .045)
    d = np.minimum(np.maximum(d, .1 - p[..., 1]), np.maximum(cuff, .068 - p[..., 1]))
    return np.maximum(d, p[..., 1] - 1.0)


def slippers(p):
    q = p - np.array((.116, .0, .035), np.float32)
    w = .047 + .006 * np.clip((q[..., 2] + .02) / .1, 0, 1) - .008 * np.clip((-q[..., 2] - .06) / .06, 0, 1)
    foot = np.hypot(q[..., 0], np.maximum(np.abs(q[..., 2]) - .092, 0)) - w
    sole = np.maximum(foot, np.abs(q[..., 1] - .011) - .010)
    top = np.maximum(cone(p, (.119, .034, .115), (.112, .068, .015), .046, .058), foot + .002)
    top = np.maximum.reduce([top, -(cone(p, (.119, .034, .115), (.112, .068, .015), .039, .051)), .012 - p[..., 1], -(q[..., 2] + .015)])
    pom = ball(p, (.119, .082, .1), .017) + bump(p, 200, 51) * .006
    return np.minimum(smin(sole, top, .004), pom)


def feet(p):
    return smin(cone(p, (.111, .06, -.03), (.12, .036, .09), .036, .029), ball(p, (.121, .032, .115), (.037, .021, .04)), .02)


def hair(p):
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    comb = np.stack([x + .5 * z, y * .35, z * .25], -1).astype(np.float32)
    wave = bump(p, 45, 60) * .010 + bump(comb, 260, 61) * .008 + bump(comb, 620, 62) * .005
    cap = ball(p, (0, 1.70, -.004), (.0885, .101, .108))
    quiff = cone(p, (.0, 1.773, .06), (.028, 1.775, .045), .026, .025)
    cap = smin(cap, quiff, .03) + wave
    front = np.where(z > .035, 1.7225 + .045 * (x / .07) ** 2 * -1 - y, np.where(z > -.012, 1.668 - y, 1.612 - .2 * (z + .05) - y))
    around_ear = .024 - np.hypot(y - 1.655, z + .002)
    return np.maximum.reduce([cap, front * .8, np.where(x > .05, around_ear, -1)])


def brow(p):
    d = cone(p, (.013, 1.6865, .0985), (.031, 1.694, .0925), .0042, .0040)
    return smin(d, cone(p, (.031, 1.694, .0925), (.049, 1.687, .075), .0040, .0022), .003) + bump(p * np.array((.4, 1.2, 1), np.float32), 500, 71) * .0025


def mesh(field, lo, hi, step, name, faces):
    lo, hi = np.array(lo, float), np.array(hi, float)
    n = np.ceil((hi - lo) / step).astype(int)
    ys, zs = lo[1] + step * np.arange(n[1]), lo[2] + step * np.arange(n[2])
    yz = np.stack(np.meshgrid(ys, zs, indexing="ij"), -1).astype(np.float32)
    half = np.stack([field(np.concatenate([np.full(yz.shape[:2] + (1,), i * step + lo[0], np.float32), yz], -1)).astype(np.float32) for i in range(n[0])])
    if lo[0] == 0:
        half = np.concatenate([half[:0:-1], half], 0)
        lo[0] = -(n[0] - 1) * step
    v, f, _, _ = marching_cubes(half, 0.0, spacing=(step,) * 3)
    v = v + lo
    me = bpy.data.meshes.new("raw")
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new("raw", me)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new("s", "SMOOTH")
    m.factor, m.iterations = .5, 2
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = min(1, faces / len(f))
    for k in ("s", "d"):
        bpy.ops.object.modifier_apply(modifier=k)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data
    v = np.array([q.co for q in me.vertices])
    f = np.array([tuple(q.vertices) for q in me.polygons])
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    normal = np.array([q.normal for q in me.polygons])
    bpy.data.objects.remove(ob)
    print(name, len(f), "faces")
    return v, f, uv.reshape(-1, 3, 2), normal


def cloth_uv(v, f, normal, tile):
    """Box-projected UVs, so the shared fabric texture keeps its real size."""
    p = v[f] / tile
    a = np.abs(normal).argmax(1)
    return np.where((a == 0)[:, None, None], p[..., [2, 1]], np.where((a == 1)[:, None, None], p[..., [0, 2]], p[..., [0, 1]]))


def weights(v, only=None):
    w = np.zeros((len(v), len(NAMES)))
    for i, n in enumerate(NAMES):
        if only and not n.startswith(only):
            continue
        _, a, e, reach = BONES[n]
        w[:, i] = np.minimum((reach / np.maximum(cone(v.astype(np.float32), a, e, 0, 0), 1e-4)) ** 6, 1e6)
        if a[0] != 0:
            w[:, i] *= np.clip((v[:, 0] * np.sign(a[0]) + .012) / .024, 0, 1)
        if n.startswith(("LowerArm", "Hand", "Fingers")):
            w[:, i] *= v[:, 1] < 1.24
            w[:, i] *= np.abs(v[:, 0]) > .23
        if n.startswith(("UpperLeg", "LowerLeg", "Foot")):
            w[:, i] *= np.abs(v[:, 0]) < .23
    w[v[:, 1] > 1.6] = 0
    w[v[:, 1] > 1.6, NAMES.index("Head")] = 1
    return w / np.maximum(w.sum(1, keepdims=True), 1e-9)


def paint_skin(v, f, uv, size=2048):
    pos, hit = rasterise(uv, f, v.astype(np.float32), size)
    p = pos[hit]
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    q = np.stack([ax, y, z], -1).astype(np.float32)
    g = lambda c, r: np.exp(-(((q - np.array(c, np.float32)) / np.array(r, np.float32)) ** 2).sum(-1))
    c = np.array((.80, .60, .49)) * (1 + .07 * bump(p, 30, 81) + .05 * bump(p, 160, 82) + .07 * bump(p, 900, 83))[:, None]
    red = .55 * g((.043, 1.64, .07), (.026, .02, .03)) + .7 * g((0, 1.64, .115), (.014, .014, .02)) + .5 * g((.085, 1.655, 0), (.02, .035, .03)) + .3 * ((y < .86) & (ax > .3))
    c = c * (1 - red[:, None] * np.array((.03, .20, .20)))
    tired = .55 * g((.029, 1.6545, .088), (.017, .0055, .02))
    c = c * (1 - tired[:, None] * np.array((.35, .42, .30)))
    lips = np.clip(1.25 - cone(q, (0, 1.6105, .094), (.0225, 1.6105, .0795), 0, 0) / .0080, 0, 1) * (z > .06)
    c = c * (1 - lips[:, None]) + np.array((.66, .40, .36)) * lips[:, None]
    line = np.clip((.0020 - cone(q, (0, 1.6107, .0962), (.0240, 1.6098, .0815), 0, 0)) / .0014, 0, 1)
    c = c * (1 - .7 * line[:, None])
    beard = np.clip((1.634 - .25 * np.clip(ax - .03, 0, 1) + .012 * bump(p, 60, 86) * 2 - y) / .034, 0, 1) * np.clip((y - 1.55) / .02, 0, 1) * np.clip((z + .01) / .03, 0, 1)
    beard = np.maximum(beard, .8 * g((0, 1.6245, .1), (.024, .005, .02))) * (1 - lips) * (.55 + .9 * lattice(p, 1500, 84))
    c = c * (1 - np.clip(beard, 0, 1)[:, None] * np.array((.36, .34, .29)))
    lash = np.clip((.0166 - np.linalg.norm(q - EYE, axis=-1)) / .0014, 0, 1) * (z > .079) * np.clip((y - 1.668) / .003, .25, 1)
    c = c * (1 - .8 * lash[:, None])
    img = np.zeros((size, size, 4), np.float32)
    img[hit, :3], img[hit, 3] = np.clip(c, 0, 1), np.clip(.40 + .16 * g((0, 1.68, .1), (.05, .05, .05)) + .25 * lips - .12 * np.clip(beard, 0, 1) + .1 * bump(p, 700, 85), 0, 1)
    _, lab = cv2.distanceTransformWithLabels((~hit).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros((lab.max() + 1, 4), np.float32)
    lut[lab[hit]] = img[hit]
    Image.fromarray((np.clip(lut[lab], 0, 1)[::-1] * 255 + .5).astype(np.uint8), "RGBA").save(ART / "Textures/OwnerSkin.png")
    n = 256
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n * 2 - 1
    r, a = np.hypot(xx, yy), np.arctan2(yy, xx)
    white = np.array((.86, .83, .80)) - np.array((.02, .16, .16)) * np.clip((r - .55) / .45, 0, 1)[..., None]
    fib = .75 + .5 * np.interp(a, np.linspace(-np.pi, np.pi, 90), np.random.default_rng(3).random(90))
    iris = np.array((.22, .13, .07)) * fib[..., None] * (1 - .6 * np.clip((r - .30) / .08, 0, 1))[..., None]
    k = np.clip((.40 - r) / .025, 0, 1)[..., None]
    e = white * (1 - k) + iris * k
    e = e * (1 - np.clip((.17 - r) / .02, 0, 1)[..., None])
    Image.fromarray((np.clip(np.dstack([e, np.ones((n, n))]), 0, 1) * 255).astype(np.uint8), "RGBA").save(ART / "Textures/OwnerEye.png")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = {}
    parts["OwnerHead"] = mesh(skin, (0, 1.40, -.13), (.115, 1.83, .135), .0016, "head", 15000)
    parts["OwnerArms"] = mesh(skin, (.17, .74, -.10), (.43, 1.36, .13), .0022, "arm", 5000)
    parts["OwnerFeet"] = mesh(lambda p: np.minimum(feet(p), cone(p, (.109, .3, -.02), (.11, .06, -.03), .043, .037)), (.04, .0, -.1), (.19, .26, .18), .003, "foot", 1500)
    parts["OwnerShirt"] = mesh(shirt, (0, .90, -.2), (.34, 1.56, .22), .003, "shirt", 14000)
    parts["OwnerTrousers"] = mesh(trousers, (0, .04, -.19), (.24, 1.06, .16), .0032, "trousers", 14000)
    parts["OwnerSlippers"] = mesh(slippers, (.03, -.004, -.14), (.21, .12, .2), .0022, "slipper", 5000)
    parts["OwnerHair"] = mesh(hair, (0, 1.58, -.14), (.115, 1.85, .125), .0018, "hair", 14000)
    parts["OwnerBrows"] = mesh(brow, (0, 1.67, .055), (.07, 1.71, .12), .001, "brow", 2400)
    # One-sided parts were sculpted on the right only
    for k in ("OwnerArms", "OwnerFeet", "OwnerSlippers"):
        v, f, uv, n = parts[k]
        v2, n2 = v * np.array((-1, 1, 1)), n * np.array((-1, 1, 1))
        parts[k] = (np.concatenate([v, v2]), np.concatenate([f, f[:, ::-1] + len(v)]), np.concatenate([uv * (.5, 1), uv[:, ::-1] * (.5, 1) + (.5, 0)]), np.concatenate([n, n2]))

    # All skin shares one texture: the head gets the left 60%, the arms the rest
    hv, hf, hu, _ = parts["OwnerHead"]
    av, af, au, _ = parts["OwnerArms"]
    sv, sf, su = np.concatenate([hv, av]), np.concatenate([hf, af + len(hv)]), np.concatenate([hu * (.62, 1), au * (.37, .62) + (.63, 0)])
    paint_skin(sv, sf, su)

    arm = bpy.data.armatures.new("OwnerRig")
    rig = bpy.data.objects.new("OwnerRig", arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (parent, a, e, _) in BONES.items():
        bone = arm.edit_bones.new(n)
        bone.head, bone.tail = b(a), b(e)
        bone.parent = arm.edit_bones[parent] if parent else None
    bpy.ops.object.mode_set(mode="OBJECT")

    def add(name, v, f, uv, mat, w):
        make_object(name, v, f, uv, [mat], np.zeros(len(f)), w, rig, BONES)

    add("OwnerSkin", sv, sf, su, "OwnerSkin", smooth_weights(weights(sv), sf, 4))
    for name, mat, tile in (("OwnerShirt", "OwnerShirt", .16), ("OwnerTrousers", "OwnerTrousers", .13), ("OwnerFeet", "OwnerSocks", .1)):
        v, f, _, n = parts[name]
        add(name, v, f, cloth_uv(v, f, n, tile), mat, smooth_weights(weights(v), f, 10))
    v, f, uv, _ = parts["OwnerSlippers"]
    add("OwnerSlippers", v, f, cloth_uv(v, f, parts["OwnerSlippers"][3], .1), "OwnerSlippers", weights(v, "Foot"))
    for name in ("OwnerHair", "OwnerBrows"):
        v, f, uv, _ = parts[name]
        add(name, v, f, uv, "OwnerHair", np.tile(np.eye(len(NAMES))[NAMES.index("Head")], (len(v), 1)))

    vs, fs, us = [], [], []
    for s in (1, -1):
        base, c, rad = sum(len(a) for a in vs), EYE * np.array((s, 1, 1)), .0131
        pts, tex = [c + np.array((0, 0, rad))], [(.5, .5)]
        for i in range(1, 11):
            a = i / 10 * 1.6
            for j in range(24):
                q = 2 * math.pi * j / 24
                pts.append(c + rad * np.array((math.sin(a) * math.cos(q), math.sin(a) * math.sin(q), math.cos(a))))
                tex.append((.5 + min(a / 1.1, 1) * .5 * math.cos(q), .5 + min(a / 1.1, 1) * .5 * math.sin(q)))
        tri = [(0, 1 + j, 1 + (j + 1) % 24) for j in range(24)]
        for i in range(9):
            for j in range(24):
                a0, a1 = 1 + i * 24 + j, 1 + i * 24 + (j + 1) % 24
                tri += [(a0, a0 + 24, a1 + 24), (a0, a1 + 24, a1)]
        vs.append(np.array(pts)), fs.append(np.array(tri) + base), us.append(np.array(tex)[np.array(tri)])
    ev, ef = np.concatenate(vs), np.concatenate(fs)
    add("OwnerEyes", ev, ef, np.concatenate(us), "OwnerEye", np.tile(np.eye(len(NAMES))[NAMES.index("Head")], (len(ev), 1)))

    for o in bpy.context.scene.objects:
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(ART / "Models/Owner.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=False,
                             add_leaf_bones=False, mesh_smooth_type="FACE", use_mesh_modifiers=False, bake_anim=False)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text("\n".join(f"{n}|{p or ''}|{a[0]} {a[1]} {a[2]}" for n, (p, a, _, _) in BONES.items()))


if __name__ == "__main__":
    main()
