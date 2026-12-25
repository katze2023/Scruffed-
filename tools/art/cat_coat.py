"""The cat's coat: where it is black, how long it grows, the fur shells, guard hairs and whiskers.

Fur is a stack of copies of the skin, each a little further out. The texture's alpha cuts every copy into hairs, and further out
fewer hairs are left. Single guard hairs on top break up the outline.
"""
import math

import cv2
import numpy as np

import mesh_tools as mt
from cat_body import BONES, EAR_TALL, EYE, EYE_SIZE, TAIL, WRIST, ear_sheet, ear_space, ear_width, eye_axes, from_ear, from_head, head_space, skull
from characters import cone, lattice, rasterise, save_atlas
from mesh_tools import tidy

SHELLS, SIZE = 16, 4096


def noise(p, freq, seed):
    return np.concatenate([lattice(c.astype(np.float32) * freq, 1, seed).astype(np.float32) for c in np.array_split(p, 1 + len(p) // 400000)]) - .5


def blob(p, c, r):
    return 1 - np.linalg.norm((p - np.array(c, np.float32)) / np.array(r, np.float32), axis=-1)


def blackness(p):
    """How deep inside a black patch each point lies, in about centimetres. 0 is the border, negative is white."""
    wob = p + np.stack([noise(p, 26, s) for s in (1, 2, 3)], -1) * .034 + np.stack([noise(p, 85, s) for s in (4, 5, 6)], -1) * .013
    h = head_space(p.astype(np.float32))
    hw = h + np.stack([noise(p, 70, s) for s in (7, 8, 9)], -1) * .0075
    m = np.full(len(p), -9.0)
    # Saddles on the back, the rump and one thigh
    for c, r in (((.030, .232, .030), (.052, .046, .058)), ((-.012, .245, -.050), (.048, .034, .052)), ((.012, .245, -.150), (.050, .052, .062)),
                 ((.052, .185, -.135), (.030, .036, .034)), ((-.044, .200, .092), (.024, .030, .030)), ((-.040, .118, .074), (.014, .015, .016))):
        m = np.maximum(m, 5 * blob(wob, c, r))
    tail = np.minimum((-.172 - wob[:, 2]) / .010, (wob[:, 2] - TAIL[8][2] - .040) / .008)   # with a white tip
    m = np.maximum(m, tail)
    # A cap over eyes and ears with a white blaze. It comes down further on his left cheek.
    head = np.linalg.norm(h, axis=1) < .082
    left = h[:, 0] < 0
    blaze = np.interp(h[:, 1], (-.004, .006, .018, .030), (.0105, .0062, .0036, .0010))
    edge = np.where(left, -.0100, -.0010) - np.where(left, .10, .30) * np.maximum(np.abs(hw[:, 0]) - .016, 0)
    cap = np.minimum.reduce([(np.abs(hw[:, 0] + .0008) - blaze) / .0028, (hw[:, 1] - edge) / .0040, (h[:, 2] + .052) / .010])
    m = np.where(head, np.maximum(np.where(h[:, 2] < -.02, m, -9), cap), m)
    # A crumb of something next to the nose that no amount of washing removes
    m = np.where(head, np.maximum(m, 5 * blob(hw, (-.0098, -.0100, .0400), (.0062, .0044, .0080))), m)
    return m


def nose(h):
    """1 on the bare nose."""
    x, y = np.abs(h[:, 0]), h[:, 1]
    inside = np.minimum.reduce([(.0062 - x + .55 * np.minimum(y + .0010, 0)) / .0010, (.0034 - y) / .0010, (y + .0072) / .0012, (h[:, 2] - .0405) / .0015])
    return np.clip(inside, 0, 1)


def inner_ear(h, n):
    """1 in the bowl of the ear, which is the side that looks forward and outward, away from the skull."""
    q = np.stack([np.abs(h[:, 0]), h[:, 1], h[:, 2]], 1).astype(np.float32)
    front = n[:, 2] * .85 + n[:, 0] * np.sign(h[:, 0]) * .50
    e = ear_space(q)
    t = np.clip(e[:, 1] / EAR_TALL, 0, 1)
    rim = np.clip((ear_width(t) - np.abs(e[:, 0]) - .0004) / .0014, 0, 1) * np.clip((.93 - t) / .06, 0, 1)      # the fur comes over the edge
    return np.clip((skull(q) - .0030) / .0030, 0, 1) * np.clip(front / .35, 0, 1) * np.clip((h[:, 1] - .0195) / .006, 0, 1) * (np.linalg.norm(h, axis=1) < .095) * rim


def length(p, n):
    """Fur length in metres."""
    y, z, ax = p[:, 1], p[:, 2], np.abs(p[:, 0])
    h = head_space(p.astype(np.float32))
    out = np.interp(y, (0, .008, .030, .060, .110, .160, .240), (.0012, .0018, .0032, .0052, .0085, .0115, .0125))
    out = np.where((np.abs(y - .150) < .05) & (ax < .034) & (np.abs(z + .02) < .11), .0140, out)       # belly
    ruff = np.clip(1 - np.abs(z - .118) / .045, 0, 1) * np.clip((y - .13) / .03, 0, 1) * np.clip((.262 - y) / .03, 0, 1)
    out = out + ruff * .0030
    throat = np.clip((z - .140) / .025, 0, 1) * np.clip((.300 - y) / .02, 0, 1)
    out = out * (1 - .45 * throat)
    out = np.where(z < -.176, np.interp(z, (TAIL[8][2], -.30, -.176), (.0100, .0108, .0115)), out)
    head = np.clip((h[:, 2] + .030) / .020, 0, 1) * (np.linalg.norm(h, axis=1) < .085)
    face = np.interp(h[:, 2], (-.020, .0, .015, .028, .040), (.0105, .0085, .0052, .0026, .0015))
    face = np.maximum(face, .0085 * np.clip((ax - .024) / .008, 0, 1) * np.clip((-.006 - h[:, 1]) / .006, 0, 1))      # cheeks
    face = np.where((h[:, 1] < -.0175) & (h[:, 2] > .012), .0034, face)                                               # chin
    out = out * (1 - head) + face * head
    ear = np.clip((h[:, 1] - .024) / .006, 0, 1) * (np.linalg.norm(h, axis=1) < .095)
    out = out * (1 - ear) + .0026 * (1 - inner_ear(h, n)) * ear      # hardly any inside, see ear_hairs
    eye = np.linalg.norm(np.stack([ax, h[:, 1], h[:, 2]], 1) * (0, 1, 1) + np.stack([np.abs(h[:, 0]), 0 * y, 0 * y], 1) - EYE, axis=1)
    out = np.minimum(out, np.clip((eye - EYE_SIZE - .0021) * .80, 0, 1))
    pads = np.clip((.0030 - y) / .0015, 0, 1)
    return out * (1 - np.clip(nose(h) * 2, 0, 1)) * (1 - pads)


def lay(p, n):
    """The direction the coat is combed in, along the skin."""
    h = head_space(p.astype(np.float32))
    body = np.stack([p[:, 0] * 2.2, np.full(len(p), -.55), np.full(len(p), -1.0)], 1)
    legs = np.clip((.150 - p[:, 1]) / .05, 0, 1)[:, None]
    body = body * (1 - legs) + np.array((0, -1.0, -.12)) * legs
    neck = np.clip((p[:, 2] - .09) / .04, 0, 1)[:, None]
    body = body * (1 - neck) + np.array((0, -.75, -.60)) * neck
    # On the face hair runs away from the nose, on the ears towards the tips
    face = h - np.array((0, .002, .050), np.float32)
    face = from_head(tidy(face)) - from_head(np.zeros(3))
    head = (np.clip((h[:, 2] + .030) / .025, 0, 1) * (np.linalg.norm(h, axis=1) < .09))[:, None]
    out = tidy(body) * (1 - head) + tidy(face) * head
    ear = (np.clip((h[:, 1] - .026) / .006, 0, 1) * (np.linalg.norm(h, axis=1) < .10))[:, None]
    out = out * (1 - ear) + np.array((0, 1.0, -.1)) * ear
    tail = (p[:, 2] < -.180)[:, None]
    out = np.where(tail, tidy(TAIL[8] - TAIL[0]), out)
    out = out + np.stack([noise(p, 38, s) for s in (21, 22, 23)], -1) * .75      # nobody brushes this cat for long
    out = out - n * (out * n).sum(1, keepdims=True)
    return tidy(out)


# ---------- Colour ----------

def ear_skin(h, p, where):
    """The inside of the ears: light shines through the thin rim, the way down is dark, and a few veins branch out."""
    q = ear_space(h * np.where(h[:, :1] < 0, (-1, 1, 1), (1, 1, 1)).astype(np.float32))
    t = np.clip(q[:, 1] / EAR_TALL, 0, 1)
    rim = np.clip(1 - (ear_width(t) - np.abs(q[:, 0])) / .010, 0, 1) ** 1.5
    deep = np.clip(1 - t / .55, 0, 1) * np.clip(1 - np.abs(q[:, 0]) / .017, 0, 1)
    wind = noise(p, 60, 41) * .006
    vein = np.minimum.reduce([np.abs(q[:, 0] - x - slope * q[:, 1] + wind) for x, slope in ((-.006, -.13), (.001, .02), (.007, .16), (.002, .30), (-.002, -.30))])
    vein = np.clip(1 - vein / .0007, 0, 1) * np.clip(t * 3, 0, 1) * np.clip((.95 - t) * 3, 0, 1)
    tone = np.array((.86, .645, .60), np.float32) * (1 + .10 * noise(p, 300, 35) + .16 * noise(p, 45, 42))[:, None]
    tone = tone * (1 - rim[:, None]) + np.array((.89, .71, .66), np.float32) * rim[:, None]
    tone = tone * (1 - .55 * deep[:, None] * np.array((.62, 1, 1), np.float32)) * (1 - .22 * vein[:, None] * np.array((.45, 1, .9), np.float32))
    out = np.zeros((len(where), 3), np.float32)
    out[where] = tone
    return out


def paint(v, tri, uv):
    n = mt.normals(v, tri)
    tex, hit = rasterise(uv, tri, np.column_stack([v, n]).astype(np.float32), SIZE)
    p, n = tex[hit][:, :3], tex[hit][:, 3:]
    del tex
    rng = np.random.default_rng(2)
    rank = lambda a: np.argsort(np.argsort(a, kind="stable"), kind="stable").astype(np.float32) / len(a)
    speck = lambda blur: cv2.GaussianBlur(rng.standard_normal((SIZE, SIZE)).astype(np.float32), (0, 0), blur)[hit]
    # Every hair is a dot. They gather in tufts, so the coat still has texture from across the room.
    strand = rank(.80 * rank(speck(1.35)) + .20 * rank(speck(7)))
    h = head_space(p)
    m = blackness(p) + (strand - .5) * 1.0 + noise(p, 420, 31) * 1.6      # single hairs cross the border
    black = np.clip(m * 1.6 + .5, 0, 1)[:, None]
    cream = np.clip(noise(p, 16, 32) * 1.8 + .15, 0, 1)[:, None]
    white = np.array((.905, .885, .850), np.float32) * (1 - cream * np.array((.03, .06, .12), np.float32))
    rust = np.clip(noise(p, 20, 33) * 2 + .3, 0, 1)[:, None]               # black fur bleaches a little in the sun
    dark = np.array((.036, .032, .032), np.float32) + rust * np.array((.030, .014, .006), np.float32)
    c = white * (1 - black) + dark * (.75 + .65 * strand[:, None]) * black
    c *= (1 + .10 * (strand - .5) + .06 * noise(p, 55, 34))[:, None]
    # Bare skin: nose with a freckle, bowl of the ear, pads with one black bean
    pink = np.array((.80, .53, .50), np.float32) * (1 + .12 * noise(p, 500, 35))[:, None]
    bowl = inner_ear(h, n) * np.clip((.0048 - length(p, n)) / .0015, 0, 1)
    c = c * (1 - bowl[:, None]) + ear_skin(h[bowl > 0], p[bowl > 0], bowl > 0) * bowl[:, None]
    pads = np.clip((.0036 - p[:, 1]) / .0012, 0, 1)
    bean = np.clip(5 * blob(p, (-.029, .003, .118), (.008, .010, .012)), 0, 1)
    pad = pink * (1 - .85 * bean[:, None])
    c = c * (1 - pads[:, None]) + pad * pads[:, None]
    leather = nose(h)
    freckle = np.clip(4 * blob(h, (.0030, .0012, .0465), (.0022, .0018, .004)), 0, 1)
    c = c * (1 - leather[:, None]) + pink * np.array((1.14, 1.20, 1.20), np.float32) * (1 - .45 * freckle[:, None]) * leather[:, None]
    # Eyeliner, nostrils and the line of the mouth
    q = np.stack([np.abs(h[:, 0]), h[:, 1], h[:, 2]], 1) - EYE.astype(np.float32)
    out, side, up = (a.astype(np.float32) for a in eye_axes())
    rim = np.clip((EYE_SIZE + .0032 - np.linalg.norm(q, axis=1)) / .0008, 0, 1) * (q @ out > .001)
    corner = np.clip((.0011 - cone(np.stack([q @ side, q @ up - .24 * (q @ side), 0 * q[:, 0]], 1), (-.0085, -.0006, 0), (-.0135, -.0044, 0), 0, 0)) / .0005, 0, 1) * (q @ out > 0)
    mouth = np.clip((.0014 - np.abs(h[:, 1] + .0160 - .0010 * np.cos(h[:, 0] * 260))) / .0008, 0, 1) * (h[:, 2] > .006) * (np.abs(h[:, 0]) < .017) * .8
    split = np.clip((.0008 - np.abs(h[:, 0])) / .0005, 0, 1) * (h[:, 1] < -.0055) * (h[:, 1] > -.0165) * (h[:, 2] > .036) * .7
    holes = np.clip((.0014 - cone(np.stack([np.abs(h[:, 0]), h[:, 1], h[:, 2]], 1), (.0026, -.0020, .0478), (.0052, -.0034, .0450), 0, 0)) / .0006, 0, 1)
    hollow = ((np.abs(h[:, 1] + .0165) < .0050) & (h[:, 2] < .030) & (h[:, 2] > -.004) & (np.abs(h[:, 0]) < .0088)).astype(np.float32)
    dirt = np.maximum.reduce([rim, corner, mouth, split, holes])[:, None]
    c = c * (1 - dirt) + np.array((.055, .038, .038), np.float32) * dirt
    c = c * (1 - hollow[:, None]) + np.array((.34, .13, .13), np.float32) * hollow[:, None]
    # Short fur is dense: on paws and face almost every hair reaches the outermost layer
    short = np.clip((.0062 - length(p, n)) / .0050, 0, 1) * .62
    alpha = strand + (1 - strand) * short
    # Fewer distinct values make a much smaller file, and nobody can tell
    c = np.round(c * 85) / 85
    save_atlas("CatFur", hit, np.column_stack([c, np.round((.04 + .95 * alpha) * 42) / 42]))


# ---------- Geometry ----------

def shells(v, tri, uv, w, shapes):
    """The fur. Material i + 1 of the stack belongs to shell i + 1. "Puff" makes every hair stand up."""
    n = mt.blur(mt.normals(v, tri), tri, 2)
    n = tidy(n)
    size = mt.blur(length(v, n)[:, None], tri, 2)[:, 0] * (.86 + .28 * (noise(v, 45, 8) + .5))
    down = lay(v, n)
    hairy = (size[tri] > .0009).all(1)
    h = head_space(v.astype(np.float32))
    brave = np.clip((h[:, 2] - .012) / .02, 0, 1) * (np.linalg.norm(h, axis=1) < .085)
    more = (.9 + 1.5 * (v[:, 2] < -.17)) * (1 - brave) * np.clip((v[:, 1] - .04) / .05, 0, 1)      # the tail doubles in size, the face stays small
    vs, puff = [], []
    for i in range(1, SHELLS + 1):
        t = i / SHELLS
        up, back = size * t * (1 - .28 * t), size * .58 * t ** 1.6
        vs.append(v + n * up[:, None] + down * back[:, None])
        puff.append(n * (size * t * (.15 + more) * .8)[:, None] - down * (back * .8)[:, None])
    count = len(v)
    out = dict(v=np.concatenate(vs), tri=np.concatenate([tri[hairy] + count * i for i in range(SHELLS)]), uv=np.concatenate([uv[hairy]] * SHELLS),
               look=np.repeat(np.arange(SHELLS), hairy.sum()), w=np.tile(w, (SHELLS, 1)), n=np.tile(n, (SHELLS, 1)),
               shapes={k: np.tile(d, (SHELLS, 1)) for k, d in shapes.items()})
    out["shapes"]["Puff"] = np.concatenate(puff)
    return out, size, down, n, more


def guard_hairs(v, tri, uv, w, shapes, size, down, n, more, count=15000):
    """Longer single hairs. They take their colour from the coat below them."""
    rng = np.random.default_rng(9)
    d = np.clip((size - .0030) / .004, 0, 1)
    t, bary = mt.scatter(v, tri, d * 4e6, rng)
    pick = rng.permutation(len(t))[:count]
    t, bary = t[pick], bary[pick]
    mix = lambda a: np.einsum("ij,ij...->i...", bary, a[tri[t]])
    p, up, way, long = mix(v), tidy(mix(n)), tidy(mix(down)), mix(size) * rng.uniform(.95, 1.45, len(t))
    way = tidy(way + rng.normal(0, .22, way.shape))
    s = np.linspace(0, 1, 4)[None, :, None]
    path = p[:, None] + long[:, None, None] * (up[:, None] * (.92 * s - .30 * s ** 2) + way[:, None] * (.62 * s ** 1.6))
    along = tidy(np.gradient(path, axis=1))
    side = tidy(np.cross(along, up[:, None] + rng.normal(0, .8, (len(t), 1, 3))))
    thick = np.array((.00026, .00024, .00016, 0))[None] * rng.uniform(.7, 1.2, (len(t), 1))
    out, f, _, owner = mt.ribbons(path, thick, side)
    step = np.linalg.norm(out[:, None] - path[owner], axis=2).argmin(1)
    # One colour per hair: the texel under its root
    root = np.einsum("ij,ijk->ik", bary, uv[t])
    made = {k: mix(d)[owner] for k, d in shapes.items()}
    level = (step / 3)[:, None]
    made["Puff"] = (up[owner] * level * (.15 + mix(more)[owner])[:, None] - way[owner] * level ** 1.6 * .45) * long[owner][:, None] * .85
    return dict(v=out, tri=f, uv=root[owner][f], w=mt.limit(mix(w)[owner]), n=up[owner], shapes=made)


def ear_hairs(v, tri, uv, w, shapes, each=360):
    """The long pale hairs that grow from the inner edge of the ear across its opening."""
    rng = np.random.default_rng(12)
    s = np.linspace(0, 1, 5)[:, None]
    white = np.flatnonzero((blackness(v[tri].mean(1)) < -1.5) & (v[tri].mean(1)[:, 1] > .15))
    paths, roots = [], []
    for sign in (1, -1):
        for k in range(each):
            if k < each * .68:       # from the edge outwards and up
                y = .030 * rng.uniform() ** 1.3 - .002
                t = max(y, 0) / EAR_TALL
                x = -ear_width(t) * rng.uniform(.35, .93)
                way = np.array((rng.uniform(.005, .021), rng.uniform(.003, .017), rng.uniform(.000, .005))) * (1 - .45 * t)
            else:                    # and a tuft out of the bottom
                x, y, t = rng.uniform(-.012, .008), rng.uniform(-.005, .003), 0
                way = np.array((rng.uniform(-.004, .006), rng.uniform(.010, .022), rng.uniform(.002, .008)))
            start = np.array((x, y, ear_sheet(x, t) + .0014))
            path = from_head(from_ear(start + way * s + np.array((rng.uniform(-.001, .005), -.001, -.003)) * s ** 2) * (sign, 1, 1))
            paths.append(path)
            roots.append(path[0])
    paths = np.array(paths)
    side = tidy(np.cross(tidy(np.gradient(paths, axis=1)), rng.normal(0, 1, (len(paths), 1, 3)) + (0, 0, 1.5)))
    thick = np.array((.00015, .00015, .00012, .00008, 0))[None] * rng.uniform(.7, 1.3, (len(paths), 1))
    out, f, _, owner = mt.ribbons(paths, thick, side)
    colour = uv[rng.choice(white, len(paths))].mean(1)
    up = np.broadcast_to(from_head((0, .3, 1)) - from_head((0, 0, 0)), out.shape)
    return dict(v=out, tri=f, uv=colour[owner][f], w=mt.limit(mt.borrow(np.array(roots), v, w, 4)[owner]), n=tidy(up), shapes={k: np.zeros_like(out) for k in shapes})


def whiskers():
    """(vertices, triangles, bone per vertex). They bend back and down under their own weight."""
    rng = np.random.default_rng(6)
    paths, width, bones = [], [], []

    def hair(start, tip, sag, thick, bone):
        s = np.linspace(0, 1, 11)[:, None]
        paths.append(from_head(np.array(start) + np.array(tip) * s + np.array(sag) * s ** 2))
        width.append(thick * (1 - s[:, 0]) ** .8)
        bones.append(bone)
    for sign, tag in ((1, "R"), (-1, "L")):
        for k in range(14):
            row, col = divmod(k, 4)
            start = (sign * (.0098 + .0022 * col), -.0062 - .0030 * row, .0415 - .0030 * col)
            long = rng.uniform(.048, .066) * (1 - .10 * (row == 0) - .22 * (col == 0))
            tip = (sign * long, .012 - .0085 * row + rng.uniform(-.003, .003), rng.uniform(-.004, .010))
            hair(start, tip, (0, -.020, -.030), .00030, "Whiskers" + tag)
        for k in range(4):      # above the eyes
            hair((sign * (.0135 + .0022 * k), .0180, .0205 - .0018 * k), (sign * rng.uniform(.010, .022), rng.uniform(.026, .036), .010), (sign * .008, -.006, -.018), .00020, "Head")
    for sign, tag in ((1, "R"), (-1, "L")):   # and a few behind the wrists
        for k in range(3):
            s = np.linspace(0, 1, 11)[:, None]
            a = np.array((WRIST[0] + .001 * k, WRIST[1] + .006, WRIST[2] - .008)) * (sign, 1, 1)
            paths.append(a + np.array((sign * .004 * (k - 1), -.004, -.016)) * s + np.array((0, -.006, 0)) * s ** 2)
            width.append(.00022 * (1 - s[:, 0]) ** .8)
            bones.append("FrontLower" + tag)
    vs, fs, owner, base, ring = [], [], [], 0, 4
    for path, r, bone in zip(paths, width, bones):
        along = tidy(np.gradient(path, axis=0))
        one = tidy(np.cross(along, (0, 1, .2)))
        two = np.cross(along, one)
        a = np.arange(ring) * 2 * math.pi / ring
        pts = path[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * one[:, None] + np.sin(a)[None, :, None] * two[:, None])
        i, j = np.repeat(np.arange(len(path) - 1), ring), np.tile(np.arange(ring), len(path) - 1)
        a0, a1 = i * ring + j, i * ring + (j + 1) % ring
        vs.append(pts.reshape(-1, 3))
        fs.append(np.concatenate([np.stack([a0, a1 + ring, a1], 1), np.stack([a0, a0 + ring, a1 + ring], 1)]) + base)
        owner += [bone] * len(vs[-1])
        base += len(vs[-1])
    w = np.zeros((base, len(BONES)))
    w[np.arange(base), [list(BONES).index(k) for k in owner]] = 1
    return np.concatenate(vs), np.concatenate(fs), w
