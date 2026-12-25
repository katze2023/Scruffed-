"""The owner's body: reads human.npz, relaxes the pose and works out which skin the clothes leave free."""
import math
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse import csgraph

import mesh_tools as mt

DATA = np.load(Path(__file__).resolve().parent / "human.npz")
NAMES = DATA["bones"].tolist()
PARENT = DATA["parents"].tolist()
GROUPS = DATA["names"].tolist()
SHAPES = DATA["shape_names"].tolist()
SIDES = "RL"
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Pinky")


def bone(name):
    return NAMES.index(name)


# ---------- Standing at ease ----------

def relax():
    """Lowers the arms and closes the legs, so that the resting pose is close to how he usually stands.

    Returns a function that moves any points along, given their weights, and the new places of the bones."""
    heads, tails = DATA["heads"].astype(float), DATA["tails"].astype(float)
    turn = {}
    for tag, s in (("R", 1), ("L", -1)):
        arm, fore = heads[bone("LowerArm" + tag)] - heads[bone("UpperArm" + tag)], heads[bone("Hand" + tag)] - heads[bone("LowerArm" + tag)]
        arm, fore = arm / np.linalg.norm(arm), fore / np.linalg.norm(fore)
        down = mt.rotation((0, 0, 1), -s * 17)
        turn["Shoulder" + tag] = mt.rotation((0, 0, 1), -s * 5)
        turn["UpperArm" + tag] = down
        hinge = down @ np.cross(arm, fore)
        bent = math.degrees(math.acos(np.clip(arm @ fore, -1, 1)))
        turn["LowerArm" + tag] = mt.rotation(hinge, -(bent - 24))
        turn["Hand" + tag] = mt.rotation((0, 1, 0), s * 12)
        turn["UpperLeg" + tag] = mt.rotation((0, 0, 1), -s * 5.0)
        turn["Foot" + tag] = mt.rotation((0, 0, 1), s * 5.0)
    n = len(NAMES)
    spin, place = [np.eye(3)] * n, heads.copy()
    for i in range(n):
        p = PARENT[i]
        if p >= 0:
            spin[i] = turn.get(NAMES[i], np.eye(3)) @ spin[p]
            place[i] = place[p] + spin[p] @ (heads[i] - heads[p])
    ends = np.array([spin[i] @ (tails[i] - heads[i]) + place[i] for i in range(n)])

    def move(v, w):
        out = np.zeros_like(v, dtype=float)
        for i in range(n):
            out += w[:, i:i + 1] * ((v - heads[i]) @ spin[i].T + place[i])
        return out
    return move, place, ends


TPOSE, WEIGHTS = DATA["verts"].astype(float), DATA["weights"].astype(float)   # arms out, as he came
settle, HEADS, TAILS = relax()
BODY = settle(TPOSE, WEIGHTS)
FLOOR = BODY[np.unique(DATA["faces"][DATA["groups"] == GROUPS.index("body")]), 1].min()
for a in (BODY, HEADS, TAILS):
    a[:, 1] -= FLOOR


def at(name, tpose=False):
    return DATA["heads"][bone(name)].astype(float) if tpose else HEADS[bone(name)]


def part(*groups):
    m = np.isin(DATA["groups"], [GROUPS.index(g) for g in groups])
    return DATA["faces"][m], DATA["uv"][DATA["face_uv"][m]]


def reach(p, a, e):
    """How far along the line from a to e each point lies: 0 at a, 1 at e."""
    d = e - a
    return (p - a) @ d / (d @ d)


# ---------- Bare skin ----------

def islands(quads, uv_index):
    """Which pieces of the UV layout the faces belong to."""
    n = uv_index.max() + 1
    e = np.concatenate([uv_index[:, [0, 1]], uv_index[:, [1, 2]], uv_index[:, [2, 3]]])
    _, label = csgraph.connected_components(sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)
    return label[uv_index[:, 0]]


def rings(quads, seed):
    """How many edges away from the seed vertices each vertex is, up to 14."""
    e = np.concatenate([quads[:, [0, 1]], quads[:, [1, 2]], quads[:, [2, 3]], quads[:, [3, 0]]])
    g = sparse.csr_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(TPOSE), len(TPOSE)))
    g.data[:] = 1
    return np.minimum(csgraph.dijkstra(g, indices=seed, min_only=True, unweighted=True, limit=14), 14)


def bare_skin(toe):
    """The parts of the body the clothes leave free, refined once, with a UV layout that gives the face half of the texture.

    Returns a dictionary: v, tri, uv, w, shapes, and per vertex the distance in edge loops from the lips and from the eyelids."""
    m = DATA["groups"] == GROUPS.index("body")
    quads, index = DATA["faces"][m], DATA["face_uv"][m]
    c, main = TPOSE[quads].mean(1), WEIGHTS[quads].mean(1).argmax(1)
    of = lambda *names: np.isin(main, [i for i, n in enumerate(NAMES) if n.startswith(names)])
    along = np.where(c[:, 0] > 0, reach(c, at("UpperArmR", True), at("LowerArmR", True)), reach(c, at("UpperArmL", True), at("LowerArmL", True)))
    arms = of("LowerArm", "Hand", *FINGERS) | (of("UpperArm") & (along > .5))
    head = (c[:, 1] > 1.40) & ((np.hypot(c[:, 0], c[:, 2] - .02) < .15) | (c[:, 1] > 1.54)) & of("Head", "Neck", "Chest", "Shoulder")
    bare = np.linalg.norm(c - toe, axis=1) < .024
    keep = arms | head | bare
    everything = quads
    quads, index, c = quads[keep], index[keep], c[keep]
    piece = islands(quads, index)
    uv = DATA["uv"][index].astype(float)
    where = {k: (uv[piece == k].reshape(-1, 2).min(0), uv[piece == k].reshape(-1, 2).max(0), c[piece == k].mean(0), (piece == k).sum()) for k in np.unique(piece)}
    face = max(where, key=lambda k: where[k][3] if where[k][2][1] > 1.55 else 0)
    slots, inner, lids, toes = {face: (.004, .504, .992, .492)}, None, [], 0
    for k, (lo, hi, mid, _) in where.items():
        if k == face:
            continue
        if mid[1] < .2:
            slots[k] = (.80 + .06 * toes, .13, .055, .055)
            toes += 1
        elif abs(mid[0]) > .2:
            right = mid[0] > 0
            slots[k] = (.004 + .30 * right, .004, .29, .29) if lo[1] < .3 else (.004 + .25 * right, .305, .24, .19)
        elif lo[0] > .7:
            slots[k], inner = (.62, .004, .17, .17), k
        elif hi[0] < .2:
            slots[k] = (.80 + .09 * len(lids), .004, .08, .10)
            lids.append(k)
        else:
            slots[k] = (.51, .305, .48, .19)
    flat = np.empty_like(uv)
    for k, (x, y, w, h) in slots.items():
        lo, hi, _, _ = where[k]
        q, span = uv[piece == k] - lo, hi - lo
        if k == face:   # lies on its side
            q, span = np.stack([q[..., 1], span[0] - q[..., 0]], -1), span[::-1]
        flat[piece == k] = np.array((x, y)) + q * min(w / span[0], h / span[1])
    outer = np.unique(quads[piece == face])
    mouth = np.intersect1d(outer, np.unique(quads[piece == inner]))
    eyes = np.concatenate([np.intersect1d(outer, np.unique(quads[piece == k])) for k in lids])
    inside = np.zeros(len(BODY))
    inside[np.setdiff1d(np.unique(quads[piece == inner]), mouth)] = 1
    matrix, fine, fine_uv = mt.subdivide(quads, len(BODY), flat)
    tri, tri_uv = mt.triangles(fine, fine_uv)
    out = mt.compact(tri, *[matrix @ a for a in (BODY, WEIGHTS, rings(everything, mouth), rings(everything, eyes), inside, *DATA["shapes"].astype(float))])
    return dict(tri=out[0], uv=tri_uv, v=out[1], w=mt.limit(out[2]), lips=out[3], lids=out[4], inside=out[5].clip(0, 1), shapes=np.array(out[6:]))
