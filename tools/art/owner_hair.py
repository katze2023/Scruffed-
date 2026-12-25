"""The owner's hair: where it grows, the cards on his head, and single strands for brows, lashes, stubble and arms.

His barber retired in the spring. The strands follow the skin's blend shapes, so his brows can express how he feels about the cat.
"""
import math

import cairocffi as cairo
import cv2
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

import mesh_tools as mt
from make_cat import ART, lattice
from owner_body import BODY, DATA, SHAPES, WEIGHTS, at, part

CROWN = np.array((.014, 1.793, .012))
BROW = np.array(((.0095, 1.7005), (.018, 1.7055), (.030, 1.7100), (.042, 1.7085), (.050, 1.7035), (.0565, 1.6970)))
LOCKS = 8   # columns in the hair texture


# ---------- Where hair grows ----------

def around(p):
    """Degrees from the front of the skull, on either side."""
    return np.degrees(np.arctan2(np.abs(p[..., 0]), p[..., 2] - .045))


def scalp(p):
    """Height above the hairline in metres, negative on bare skin."""
    line = np.interp(around(p), (0, 12, 24, 33, 40, 46, 51, 55, 59, 64, 70, 73, 77, 100, 108, 114, 122, 135, 150, 165, 180),
                     (1.7525, 1.7535, 1.7580, 1.7585, 1.7490, 1.7330, 1.7130, 1.6900, 1.6690, 1.6640, 1.6650, 1.6900, 1.7045, 1.7050, 1.6950, 1.6750, 1.6510, 1.6300, 1.6160, 1.6080, 1.6060))
    return np.where(ear(p) > .3, -1, p[..., 1] - line)


def ear(p):
    """How far a point sticks out of the side of the head, 0 on the skull and 1 on the ear."""
    side = np.interp(p[..., 1], (1.63, 1.66, 1.68, 1.70), (.0700, .0755, .0785, .0800))
    return np.clip((np.abs(p[..., 0]) - side) / .006, 0, 1) * np.clip((1.7025 - p[..., 1]) / .004, 0, 1) * (p[..., 2] > .004) * (p[..., 2] < .092) * (p[..., 1] > 1.63)


def beard(p, lips):
    """Density of his stubble, 0 to 1. He has been meaning to shave."""
    a, y = around(p), p[..., 1]
    top = np.interp(a, (0, 5, 9, 13, 18, 26, 36, 46, 56, 64), (1.6335, 1.6335, 1.6320, 1.6250, 1.6170, 1.6190, 1.6280, 1.6400, 1.6560, 1.6700))
    low = np.interp(a, (0, 20, 45, 65, 80), (1.5300, 1.5350, 1.5600, 1.5850, 1.6100))
    d = np.clip((top - y) / .009, 0, 1) * np.clip((y - low) / .022, 0, 1) * np.clip((70 - a) / 8, 0, 1) * (p[..., 2] > .02)
    bare = np.exp(-(((np.abs(p[..., 0]) - .019) / .008) ** 2 + ((y - 1.597) / .006) ** 2))   # beside the soul patch
    return d * np.clip((lips - 7.4) / .9, 0, 1) * (1 - .6 * bare)


def brow(p):
    """Density of his eyebrows, 0 to 1."""
    x, y = np.abs(p[..., 0]), p[..., 1]
    mid = np.interp(x, BROW[:, 0], BROW[:, 1])
    half = np.interp(x, (.0095, .016, .034, .050, .0565), (.0034, .0043, .0037, .0023, .0010))
    ends = np.clip((x - .0085) / .004, 0, 1) * np.clip((.0580 - x) / .004, 0, 1)
    return np.clip((half - np.abs(y - mid)) / .0022 + .35, 0, 1) * ends * (p[..., 2] > .09)


# ---------- Geometry ----------

def ribbons(paths, widths, side):
    """Flat strips along the paths, (count, steps, 3). Where the last width is 0 they end in a point.

    Returns vertices, triangles, UVs per corner (across, along), and which path each vertex belongs to."""
    n, k = paths.shape[:2]
    a = paths[:, :, None] + side[:, :, None] * widths[:, :, None, None] * np.array((-.5, .5))[None, None, :, None]
    v = a.reshape(-1, 3)
    i = (np.arange(n)[:, None] * k + np.arange(k - 1)[None]).ravel() * 2
    tri = np.stack([np.stack([i, i + 1, i + 3], 1), np.stack([i, i + 3, i + 2], 1)], 1).reshape(-1, 3)
    t = np.tile(np.repeat(np.linspace(0, 1, k), 2), n)
    coord = np.stack([np.tile((0., 1.), n * k), t], 1)
    if (widths[:, -1] == 0).all():
        tip = (tri // 2 % k == k - 1).sum(1) == 2   # second triangle of the last step has no area
        tri = tri[~tip]
    tri, v, coord, owner = mt.compact(tri, v, coord, np.repeat(np.arange(n), 2 * k))
    return v, tri, coord[tri], owner


def tidy(d):
    return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)


def grow(skin, density, count, direction, length, width, lift, droop, steps, rng, stray=.3):
    """Strands with their roots spread over the skin by density. "direction(points, normals)" gives the way they lie."""
    v, tri = skin["v"], skin["tri"]
    n = mt.normals(v, tri)
    t, bary = mt.scatter(v, tri, density * 1e6, rng)
    pick = rng.permutation(len(t))[:count]
    t, bary = t[pick], bary[pick]
    mix = lambda a: np.einsum("ij,ij...->i...", bary, a[tri[t]])
    p, up = mix(v), tidy(mix(n))
    lie = direction(p, up) + rng.normal(0, stray, p.shape)
    lie = tidy(lie - up * (lie * up).sum(1, keepdims=True))
    size = length(p) * rng.uniform(.65, 1.15, len(p))
    s = np.linspace(0, 1, steps)[None, :, None]
    path = p[:, None] - up[:, None] * .0004 + size[:, None, None] * (lie[:, None] * (s * .5 + s ** 2 * .5) + up[:, None] * (lift * s - droop * s ** 2))
    along = tidy(np.gradient(path, axis=1))
    side = tidy(np.cross(along, up[:, None] + rng.normal(0, .5, (len(p), 1, 3))))
    thick = width * rng.uniform(.75, 1.2, (len(p), 1)) * np.array((1, .95, .75, .5, .3))[np.linspace(0, 4, steps).astype(int)][None]
    thick[:, -1] = 0
    out, f, uv, owner = ribbons(path, thick, side)
    return dict(v=out, tri=f, uv=uv, w=mt.limit(mix(skin["w"])[owner]), shapes=mix(skin["shapes"].transpose(1, 0, 2))[owner].transpose(1, 0, 2),
                n=up[owner])


def brows(skin, rng):
    def way(p, n):
        x = np.abs(p[:, 0])
        s = np.sign(p[:, 0])
        rise = np.interp(x, (.010, .016, .028, .042, .054), (1.5, .8, .25, -.12, -.45)) - (p[:, 1] - np.interp(x, BROW[:, 0], BROW[:, 1])) * 95
        return np.stack([s, rise, 0 * x], 1)
    return grow(skin, brow(skin["v"]), 1000, way, lambda p: np.interp(np.abs(p[:, 0]), (.01, .03, .055), (.0065, .0090, .0065)), .00015, .26, .20, 4, rng, .24)


def stubble(skin, rng):
    v = skin["v"]
    d = beard(v, skin["lips"]) * (1 - skin["inside"])

    def way(p, n):
        return np.stack([np.sign(p[:, 0]) * np.clip(np.abs(p[:, 0]) * 9, 0, .5), np.full(len(p), -1.0), np.full(len(p), .12)], 1)
    return grow(skin, d, 9000, way, lambda p: np.interp(np.abs(p[:, 0]), (0, .03, .07), (.0046, .0036, .0026)), .00016, .55, .22, 3, rng, .35)


def arm_hair(skin, rng):
    v = skin["v"]
    d = np.zeros(len(v))
    lie = {}
    for tag, s in (("R", 1), ("L", -1)):
        a, e = at("LowerArm" + tag), at("Hand" + tag)
        t = (v - a) @ (e - a) / ((e - a) @ (e - a))
        out = v - a - t[:, None] * (e - a)
        outer = np.clip(out[:, 0] * s / .03 + .55, .06, 1)
        m = (v[:, 0] * s > .15) & (t > -.15) & (t < 1.12)
        d[m] = (outer * np.clip((t + .15) / .3, 0, 1) * np.clip((1.12 - t) / .25, 0, 1))[m]
        lie[s] = tidy(e - a)

    def way(p, n):
        along = np.where(p[:, :1] > 0, lie[1], lie[-1])
        return along + np.cross(along, n) * .45
    return grow(skin, d, 3200, way, lambda p: np.full(len(p), .0115), .00011, .22, .16, 3, rng, .3)


def lashes(rng):
    """Follows the lash strips of the base mesh, which already move with the eyelids."""
    paths, thick, shapes = [], [], []
    for group, count, keep in (("helper-r-eyelashes-2", 150, .95), ("helper-l-eyelashes-2", 150, .95), ("helper-r-eyelashes-1", 85, .60), ("helper-l-eyelashes-1", 85, .60)):
        quads, uv = part(group)
        lo, hi = uv.reshape(-1, 2).min(0), uv.reshape(-1, 2).max(0)
        uv = (uv - lo) / (hi - lo)
        # The root is the side of the strip that touches the lid
        root = BODY[quads][uv[..., 1] < .1][:, 2].mean() < BODY[quads][uv[..., 1] > .9][:, 2].mean()
        u = np.sort(rng.uniform(.015, .985, count))
        u += .010 * np.sin(u * 2 * math.pi * count / 3.2)   # they gather into little points
        s = np.linspace(0, 1, 5)
        reachy = rng.uniform(.72, 1.0, count) * keep
        tip = u + rng.normal(0, .012, count)
        q = np.stack([u[:, None] * (1 - s) + tip[:, None] * s, s * reachy[:, None]], -1).clip(.002, .998)
        if not root:
            q[..., 1] = 1 - q[..., 1]
        weights = inside(uv, q.reshape(-1, 2))
        take = lambda a: np.einsum("ij,ij...->i...", weights[1], a[quads[weights[0]]]).reshape(count, 5, -1)
        paths.append(take(BODY))
        shapes.append(np.stack([take(d.astype(float)) for d in DATA["shapes"]], 1))
        thick.append(np.array((.00017, .00016, .00013, .00009, 0))[None] * rng.uniform(.8, 1.15, (count, 1)))
    path, thick, shape = np.concatenate(paths), np.concatenate(thick), np.concatenate(shapes)
    along = tidy(np.gradient(path, axis=1))
    side = tidy(np.cross(along, np.array((0, .35, 1.0))))
    v, tri, uv, owner = ribbons(path, thick, side)
    # Every vertex takes the movement of the nearest point on its own lash
    level = np.linalg.norm(path[owner] - v[:, None], axis=2).argmin(1)
    body = np.unique(part("body")[0])
    w = mt.limit(mt.borrow(v, BODY[body], WEIGHTS[body], 4))
    return dict(v=v, tri=tri, uv=uv, w=w, shapes=shape[owner, :, level].transpose(1, 0, 2), n=np.tile((0, 0, 1.), (len(v), 1)))


def inside(uv, q):
    """For each point in the UV plane: a quad that contains it and the weights of its corners."""
    best, share = np.zeros(len(q), int), np.zeros((len(q), 4))
    err = np.full(len(q), 9.)
    for i, c in enumerate(uv):
        a, u, w = c[0], c[1] - c[0], c[3] - c[0]
        m = np.stack([u, w], 1)
        if abs(np.linalg.det(m)) < 1e-9:
            continue
        st = (q - a) @ np.linalg.inv(m).T
        for _ in range(4):   # not every quad is a parallelogram
            x, y = st[:, 0], st[:, 1]
            p = a + x[:, None] * u + y[:, None] * w + (x * y)[:, None] * (c[2] - c[1] - c[3] + c[0])
            st = st + (q - p) @ np.linalg.inv(m).T
        off = np.maximum(np.abs(st - .5) - .5, 0).sum(1)
        better = off < err
        st = st.clip(0, 1)
        x, y = st[:, 0], st[:, 1]
        best[better], err[better] = i, off[better]
        share[better] = np.stack([(1 - x) * (1 - y), x * (1 - y), x * y, (1 - x) * y], 1)[better]
    return best, share


# ---------- Hair on his head ----------

def cards(skin, rng):
    """Locks of hair as curved strips that grow out of the scalp, lie over the head and never quite agree on a direction."""
    v, tri = skin["v"], skin["tri"]
    high = v[:, 1] > 1.55
    n = mt.blur(mt.normals(v, tri), tri, 25)
    height = scalp(v)
    ears = height < -.9
    skull, sn = v[high & ~ears], tidy(n[high & ~ears])
    tree = cKDTree(skull)
    d = np.clip(height / .003, 0, 1) * (1 + .8 * np.clip(1 - height / .02, 0, 1))   # denser along the hairline
    t, bary = mt.scatter(v, tri, d * 1e6, rng)
    root = np.einsum("ij,ijk->ik", bary, v[tri[t]])[:14000]
    # Thin out until they are evenly spread
    chosen, taken = [], np.zeros(len(root), bool)
    near = cKDTree(root).query_ball_point(root, .0031)
    for i in range(len(root)):
        if not taken[i]:
            chosen.append(i)
            taken[near[i]] = True
    root = root[chosen]
    m = len(root)
    up = sn[tree.query(root)[1]]
    h, a = scalp(root), around(root)
    front = np.clip((62 - a) / 25, 0, 1)
    top = np.clip((root[:, 1] - 1.735) / .035, 0, 1)
    length = np.interp(h, (0, .012, .035, .07), (.010, .017, .030, .048)) * (1 - front) + front * np.interp(h, (0, .02), (.036, .054))
    length *= rng.uniform(.75, 1.2, m)
    rise = np.interp(length, (.010, .03, .055), (.0022, .007, .016)) * rng.uniform(.25, 1.35, m)
    # Bed hair: neighbouring locks agree with each other, the rest of the head does not
    clump = lambda f, s: lattice(root.astype(np.float32), f, s) - .5
    twist = clump(38, 5) * 2.6 + clump(95, 6) * 1.6
    rebel = np.clip(clump(55, 7) * 9 - 2.5, 0, 1) * top
    steps = 7
    p, path, ups = root - up * .001, [root - up * .001], [up]
    ds = (length / (steps - 1))[:, None]
    for k in range(1, steps):
        i = tree.query(p)[1]
        nn = sn[i]
        now = ((p - skull[i]) * nn).sum(1)
        flow = p - CROWN
        flow = tidy(flow - nn * (flow * nn).sum(1, keepdims=True))
        across = np.cross(nn, flow)
        flow = flow + across * (twist * (.55 + .12 * k))[:, None] + np.array((1.0, .0, 0)) * (front * (.55 + .1 * k))[:, None]
        s = k / (steps - 1)
        goal = rise * math.sin(min(1, s * 1.25) * math.pi * .62) + (front * .014 + rebel * .03) * s ** .7
        down = np.array((0, -1.0, 0)) * (.35 * (1 - top))[:, None]
        step = tidy(flow) + nn * np.clip((goal - now)[:, None] / ds, -.7, 1.9) + down
        p = p + tidy(step) * ds
        path.append(p)
        ups.append(nn)
    path, ups = np.stack(path, 1), np.stack(ups, 1)
    along = tidy(np.gradient(path, axis=1))
    lean = rng.normal(0, .42, (m, 1, 1))
    side = np.cross(along, ups)
    side = tidy(side * np.cos(lean) + ups * np.sin(lean))
    wide = np.interp(length, (.010, .02, .05), (.0055, .0075, .0105)) * rng.uniform(.8, 1.2, m)
    taper = np.array((.75, 1, 1, .95, .85, .7, .5))
    out, f, uv, owner = ribbons(path, wide[:, None] * taper[None], side)
    # Short locks use the tips of the texture, and wisps stay on the outside
    column = np.where(rise > .009, rng.integers(4, LOCKS, m), rng.integers(0, 5, m))
    first = np.clip(1 - length / .045, 0, .55)
    who = owner[f]
    uv = np.stack([(column[who] + .02 + .96 * uv[..., 0]) / LOCKS, first[who] + (1 - first[who]) * uv[..., 1]], -1)
    flat = tidy(np.cross(side, along))
    flat *= np.sign((flat * ups).sum(-1, keepdims=True))
    normal = tidy(.62 * ups + .38 * flat).repeat(2, 1).reshape(-1, 3)
    print(m, "locks of hair,", len(f), "triangles")
    return dict(v=out, tri=f, uv=uv, w=mt.limit(mt.borrow(out, v[high], skin["w"][high], 4)), shapes=None, n=normal)


def paint_locks(size=(2048, 1024)):
    """Eight different locks side by side, roots at the bottom."""
    rng = np.random.default_rng(12)
    w, h = size
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surface)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    cell = w / LOCKS
    for k in range(LOCKS):
        count = (80, 74, 78, 70, 50, 40, 22, 12)[k]
        c.save()
        c.rectangle(k * cell + 1, 0, cell - 2, h)
        c.clip()
        heads = rng.normal(0, .16, 5)
        for j in range(count):
            r = np.clip(rng.normal(0, .23), -.45, .45)
            e = r * rng.uniform(.25, .8) + heads[j % 5]
            sway, phase = rng.normal(0, .035), rng.uniform(0, 6)
            end = rng.uniform(.74, 1.0) if j > count * .25 else rng.uniform(.45, .85)
            tone = rng.normal(1, .20)
            col = np.array((.335, .225, .150)) * max(tone, .5) if rng.random() > .02 else np.array((.60, .56, .51))
            thick = rng.uniform(4.0, 7.5)
            pts = 26
            last = None
            for i in range(pts + 1):
                t = i / pts * end
                x = (k + .5 + r * (1 - t) + e * t + sway * math.sin(t * 5 + phase)) * cell
                y = h * (1 - t)
                if last:
                    root = .42 + .58 * min(1, t / .45)
                    c.set_source_rgba(*(col[::1] * root).clip(0, 1), 1)
                    c.set_line_width(max(.9, thick * (1 - (t / end) ** 2.2 * .85)))
                    c.move_to(*last)
                    c.line_to(x, y)
                    c.stroke()
                last = (x, y)
        c.restore()
    a = np.frombuffer(surface.get_data(), np.uint8).reshape(h, w, 4)[..., [2, 1, 0, 3]].copy()
    alpha = a[..., 3]
    solid = alpha > 200
    _, lab = cv2.distanceTransformWithLabels((~solid).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros((lab.max() + 1, 3), np.uint8)
    lut[lab[solid]] = a[solid][:, :3]
    a[..., :3] = np.where(solid[..., None], a[..., :3], lut[lab])
    Image.fromarray(a, "RGBA").save(ART / "Textures/OwnerHair.png")
