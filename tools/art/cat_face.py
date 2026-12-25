"""The cat's eyes, teeth, tongue and claws."""
import math

import numpy as np
from PIL import Image

from cat_body import BONES, EYE, EYE_SIZE, eye_axes, from_head
from characters import ART
from mesh_tools import tidy

IRIS, DEPTH = .0083, .0070       # radius of the iris, and how far it lies in front of the middle of the eye
SLIT, ROUND = (.0010, .0068), .0066


def eye(sign, steps=48):
    """Iris and white of one eye. "Pupil" opens the slit until the eye is almost black."""
    out, side, up = eye_axes()
    mirror = np.array((sign, 1, 1))
    q = np.arange(steps) * 2 * math.pi / steps
    c, s = np.cos(q), np.sin(q)
    slit, wide = 1 / np.hypot(c / SLIT[0], s / SLIT[1]), np.full(steps, ROUND)

    def points(pupil):
        rows = [np.zeros((1, 3)) + out * (DEPTH - .0010)]
        for r, z in [(pupil * .5, np.full(steps, DEPTH - .0010)), (pupil, np.full(steps, DEPTH - .0006))] + [
                (pupil + (IRIS - pupil) * t, np.full(steps, DEPTH - .0006 * (1 - t))) for t in np.linspace(0, 1, 9)[1:]]:
            rows.append((c * r)[:, None] * side + (s * r)[:, None] * up + z[:, None] * out)
        for a in np.linspace(math.asin(IRIS / EYE_SIZE), 1.65, 6)[1:]:
            rows.append(EYE_SIZE * .992 * (math.sin(a) * (c[:, None] * side + s[:, None] * up) + math.cos(a) * out))
        return from_head((np.concatenate(rows) + EYE) * mirror)
    radii = np.r_[.06, .15, .16 + .64 * np.linspace(0, 1, 9)[1:], np.linspace(.8, 1, 6)[1:]] * .5
    tex = np.concatenate([[(.5, .5)], *[np.stack([.5 + r * c, .5 + r * s], 1) for r in radii]])
    tri = fan(steps, len(radii))
    if sign < 0:
        tri = tri[:, ::-1]
    v = points(slit)
    return v, tri, tex[tri], {"Pupil": points(wide) - v}


def cornea(sign, steps=32):
    """The clear dome in front of the iris."""
    out, side, up = eye_axes()
    mirror = np.array((sign, 1, 1))
    q = np.arange(steps) * 2 * math.pi / steps
    rows = [[out * (EYE_SIZE + .0011)]]
    angles = np.r_[np.linspace(0, .86, 9)[1:], 1.1, 1.4, 1.65]
    for a in angles:
        r = EYE_SIZE * 1.002 + .0011 * max(0, 1 - (a / .90) ** 2)
        rows.append(r * (math.sin(a) * (np.cos(q)[:, None] * side + np.sin(q)[:, None] * up) + math.cos(a) * out))
    tri = fan(steps, len(angles))
    if sign < 0:
        tri = tri[:, ::-1]
    v = from_head((np.concatenate(rows) + EYE) * mirror)
    return v, tri, np.zeros((len(tri), 3, 2)), {}


def fan(steps, rows):
    """Triangles for a point surrounded by rings."""
    tri = [(0, 1 + j, 1 + (j + 1) % steps) for j in range(steps)]
    for i in range(rows - 1):
        for j in range(steps):
            a0, a1 = 1 + i * steps + j, 1 + i * steps + (j + 1) % steps
            tri += [(a0, a0 + steps, a1 + steps), (a0, a1 + steps, a1)]
    return np.array(tri)


def paint_eye(n=1024):
    rng = np.random.default_rng(3)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n * 2 - 1
    r, a = np.hypot(xx, yy), np.arctan2(-yy, xx)
    ring = lambda count: np.interp(a, np.linspace(-np.pi, np.pi, count + 1), np.r_[(k := rng.random(count)), k[:1]])
    fibre = .45 * ring(420) + .35 * ring(150) + .20 * ring(40)
    t = np.clip((r - .16) / .64, 0, 1)
    k = np.clip((t - .20 - .16 * (ring(70) - .5)) / .55, 0, 1)[..., None]
    iris = np.array((.80, .60, .13)) * (1 - k) + np.array((.42, .60, .22)) * k
    iris = iris * (.62 + .72 * fibre)[..., None]
    iris *= (1 - .80 * np.clip((t - .84) / .13, 0, 1))[..., None]
    iris *= (1 - .35 * np.clip((.06 - t) / .06, 0, 1))[..., None]
    iris *= (1 - .28 * np.clip(-yy / .8, 0, 1) ** 1.5)[..., None]              # shadow of the upper lid
    iris *= np.clip((r - .150) / .012, 0, 1)[..., None]                        # the pupil lets nothing out
    white = np.array((.40, .33, .28)) * (1 - .55 * np.clip((r - .82) / .15, 0, 1))[..., None]
    k = np.clip((r - .795) / .02, 0, 1)[..., None]
    Image.fromarray((np.clip(np.dstack([iris * (1 - k) + white * k, np.full((n, n), .9)]), 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(ART / "Textures/CatEye.png")


# ---------- Teeth, tongue and claws ----------

def spike(start, tip, bend, radius, ring=7, steps=5):
    """A curved tooth or claw."""
    s = np.linspace(0, 1, steps)[:, None]
    start, tip, bend = (np.asarray(a, float) for a in (start, tip, bend))
    path = start + (tip - start) * s + bend * s * (1 - s)
    along = tidy(np.gradient(path, axis=0))
    one = tidy(np.cross(along, (.31, .52, .80)))
    two = np.cross(along, one)
    a = np.arange(ring) * 2 * math.pi / ring
    r = radius * (1 - s[:, 0] ** 1.5)
    v = (path[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * one[:, None] + np.sin(a)[None, :, None] * two[:, None])).reshape(-1, 3)
    i, j = np.repeat(np.arange(steps - 1), ring), np.tile(np.arange(ring), steps - 1)
    a0, a1 = i * ring + j, i * ring + (j + 1) % ring
    return v, np.concatenate([np.stack([a0, a1, a1 + ring], 1), np.stack([a0, a1 + ring, a0 + ring], 1)])


def outward(v, tri):
    """Turns the triangles so that they face away from the middle."""
    c = v[tri].mean(1) - v.mean(0)
    n = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    return tri if (c * n).sum() > 0 else tri[:, ::-1]


def collect(parts):
    """Joins (vertices, triangles, bone, offsets) into one mesh. Offsets belong to a single shape."""
    v, tri, w, move, base = [], [], [], [], 0
    names = list(BONES)
    for pv, pt, bone, d in parts:
        v.append(pv), tri.append(outward(pv, pt) + base), move.append(np.broadcast_to(d, pv.shape))
        k = np.zeros((len(pv), len(names)))
        k[:, names.index(bone)] = 1
        w.append(k)
        base += len(pv)
    return np.concatenate(v), np.concatenate(tri), np.concatenate(w), np.concatenate(move)


def teeth():
    parts = []

    def tooth(start, tip, bend, r, bone):
        for s in (1, -1):
            m = np.array((s, 1, 1))
            v, t = spike(np.array(start) * m, np.array(tip) * m, np.array(bend) * m, r)
            parts.append((from_head(v), t, bone, (0, 0, 0)))
    tooth((.0058, -.0128, .0322), (.0062, -.0208, .0318), (.0004, 0, .0016), .0014, "Head")
    tooth((.0046, -.0190, .0290), (.0052, -.0130, .0305), (.0004, 0, .0012), .0012, "Jaw")
    for i in range(3):
        tooth((.0008 + .0014 * i, -.0148, .0350 - .0004 * i * i), (.0008 + .0014 * i, -.0168, .0352 - .0004 * i * i), (0, 0, 0), .00065, "Head")
        tooth((.0007 + .0012 * i, -.0172, .0318 - .0004 * i * i), (.0007 + .0012 * i, -.0153, .0322 - .0004 * i * i), (0, 0, 0), .0006, "Jaw")
    for i in range(3):
        tooth((.0076 + .0009 * i, -.0130, .0240 - .0055 * i), (.0078 + .0009 * i, -.0168, .0236 - .0055 * i), (0, 0, 0), .0017, "Head")
        tooth((.0062 + .0009 * i, -.0182, .0225 - .0055 * i), (.0064 + .0009 * i, -.0148, .0222 - .0055 * i), (0, 0, 0), .0015, "Jaw")
    return collect(parts)


def tongue():
    """Lies in the lower jaw. "Tongue" sticks it out, for washing or because the cat forgot."""
    long, across = 15, 9
    s, u = np.meshgrid(np.linspace(0, 1, long), np.linspace(-1, 1, across), indexing="ij")
    wide = .0066 * np.sqrt(np.clip(1 - (np.maximum(s - .60, 0) / .40) ** 2.4, .0, 1)) + .0002
    thick = .0016 * np.clip((1 - s) * 5, .25, 1)
    base = np.stack([u * wide, -.0152 - .0016 * (1 - np.abs(u)) * (s > .1), -.002 + .0275 * s], -1)
    out = np.stack([u * wide * 1.10, -.0140 - .0010 * (1 - np.abs(u)) - .0125 * np.clip((s - .62) / .38, 0, 1) ** 1.8, .000 + .0455 * s - .0035 * np.clip((s - .7) / .3, 0, 1) ** 2], -1)
    top = np.arange(long * across).reshape(long, across)
    q = lambda g: np.concatenate([np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:]], -1).reshape(-1, 3), np.stack([g[:-1, :-1], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 3)])
    both = lambda g: np.concatenate([g.reshape(-1, 3), (g - np.array((0, 1, 0)) * (thick * np.sqrt(np.clip(1 - u ** 2, .05, 1)))[..., None]).reshape(-1, 3)])
    v = from_head(both(base))
    tri = np.concatenate([q(top)[:, ::-1], q(top + long * across)])
    n = np.cross(v[tri[0, 1]] - v[tri[0, 0]], v[tri[0, 2]] - v[tri[0, 0]])
    if n[1] < 0:
        tri = tri[:, ::-1]
    w = np.zeros((len(v), len(BONES)))
    w[:, list(BONES).index("Jaw")] = 1
    return v, tri, w, from_head(both(out)) - v


def claws():
    """Hidden in the toes until "Claws" brings them out."""
    parts = []
    for s, tag in ((1, "R"), (-1, "L")):
        for x, tip, spread, bone in ((.0370, .1265, .0112, "FrontToes"), (.0400, -.1105, .0105, "BackToes")):
            for dx, back in ((-1, .0050), (-.36, 0), (.36, 0), (1, .0050)):
                at = np.array((s * (x + dx * spread), .0112, tip - .0085 - back))
                v, t = spike(at, at + (0, -.0042, .0072), (0, .0032, .0010), .0011, 6, 5)
                parts.append((v, t, bone + tag, (0, -.0008, .0062)))
    return collect(parts)


