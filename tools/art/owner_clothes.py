"""The owner's clothes: a T-shirt, joggers and socks that have seen better days, draped on his body with a cloth simulation."""
import bpy   # has to come before bmesh
import bmesh
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

import mesh_tools as mt
from characters import b
from owner_body import BODY, FLOOR, NAMES, SIDES, TPOSE, WEIGHTS, at, bone, part, reach, settle


def cloak(quads, step, grow, ease, over=None, pad=.03):
    """A smooth hull around part of the body: grown by "grow", then shrunk until only "ease" of air is left. Hollows fill up."""
    tri = mt.triangles(quads)[0]
    a, e, c = (TPOSE[tri[:, k]] for k in range(3))
    pts = np.concatenate([a * i + e * j + c * (1 - i - j) for i in np.linspace(0, 1, 9) for j in np.linspace(0, 1, 9) if i + j <= 1.001])
    if over is not None:
        pts = np.concatenate([pts, over])
    lo, hi = pts.min(0) - grow - pad, pts.max(0) + grow + pad
    shape = np.ceil((hi - lo) / step).astype(int) + 1
    solid = np.zeros(shape, bool)
    i = np.round((pts - lo) / step).astype(int)
    solid[i[:, 0], i[:, 1], i[:, 2]] = True
    solid = ndimage.binary_closing(solid, iterations=2)
    for k in range(shape[1]):   # the cut ends are open, so fill slice by slice as well
        solid[:, k] = ndimage.binary_fill_holes(solid[:, k])
    solid = ndimage.binary_fill_holes(solid)
    grown = ndimage.distance_transform_edt(~solid) * step < grow
    depth = ndimage.distance_transform_edt(grown) * step
    field = ndimage.gaussian_filter((grow - ease) - depth, 1.2)
    v, f, _, _ = marching_cubes(field.astype(np.float32), 0, spacing=(step,) * 3)
    outside = (v[f[:, 0]] * np.cross(v[f[:, 1]], v[f[:, 2]])).sum() > 0
    return v + lo, f if outside else f[:, ::-1]


def trim(v, tri, cut):
    """Removes everything where cut(points) > 0, pulls the new edge onto the cutting line and evens it out."""
    d = cut(v)
    tri = tri[(d[tri] < 0).any(1)]
    edge = rim(tri)
    edge = edge[np.abs(d[edge]) < .03]      # not the edges of earlier cuts
    for _ in range(12):
        d = cut(v)
        eps = 1e-4
        g = np.stack([(cut(v + np.eye(3)[k] * eps) - d) / eps for k in range(3)], 1)
        v[edge] -= (g * (d / np.maximum((g * g).sum(1), 1e-6))[:, None])[edge]
        v = even(v, tri, 1)
    me = bmesh.new()
    pts = [me.verts.new(p) for p in v]
    for f in tri.tolist():
        me.faces.new([pts[i] for i in f])
    bmesh.ops.remove_doubles(me, verts=me.verts[:], dist=.0028)
    bmesh.ops.triangulate(me, faces=me.faces[:])
    me.verts.index_update()
    v, tri = np.array([p.co for p in me.verts]), np.array([[q.index for q in f.verts] for f in me.faces])
    me.free()
    tri, v = mt.compact(tri, v)
    return v, tri


def rim(tri):
    """Vertices on an open edge."""
    e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1)
    u, n = np.unique(e, axis=0, return_counts=True)
    return np.unique(u[n == 1])


def loops(tri):
    """The open edges as ordered rings of vertices."""
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    known = set(map(tuple, e.tolist()))
    follow = {a: c for a, c in known if (c, a) not in known}
    rings = []
    while follow:
        start, now = follow.popitem()
        ring = [start]
        while now in follow:
            ring.append(now)
            now = follow.pop(now)
        rings.append(ring)
    return sorted(rings, key=len, reverse=True)


def even(v, tri, rounds):
    """Smooths the open edges along themselves."""
    v = v.copy()
    for ring in loops(tri):
        if len(ring) > 12:
            for _ in range(rounds):
                v[ring] = v[ring] * .5 + (v[np.roll(ring, 1)] + v[np.roll(ring, -1)]) * .25
    return v


def blender_mesh(name, v, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([b(p) for p in v], [], [tuple(reversed(f)) for f in faces.tolist()])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def drape(v, tri, pins, frames, body, stiffness=12, bend=.35, grow=0.0):
    """Hangs the cloth on the body and lets gravity do the rest."""
    ob = blender_mesh("cloth", v, tri)
    bpy.context.view_layer.objects.active = ob
    s = ob.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = .5, 10
    for m in list(ob.modifiers):
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier=m.name)
    group = ob.vertex_groups.new(name="pin")
    for i in np.nonzero(pins > 0)[0].tolist():
        group.add([i], float(pins[i]), "REPLACE")
    c = ob.modifiers.new("cloth", "CLOTH")
    q = c.settings
    q.quality, q.mass, q.air_damping = 6, .22, 1.5
    q.tension_stiffness = q.compression_stiffness = stiffness
    q.shear_stiffness, q.bending_stiffness = stiffness * .4, bend
    q.tension_damping = q.compression_damping = q.shear_damping = 6
    q.vertex_group_mass, q.pin_stiffness = "pin", 1
    q.shrink_min = -grow
    c.collision_settings.use_collision, c.collision_settings.distance_min, c.collision_settings.collision_quality = True, .0025, 3
    c.collision_settings.use_self_collision, c.collision_settings.self_distance_min = True, .003
    c.point_cache.frame_start, c.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        bpy.context.scene.frame_set(f)
    out = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    p = np.empty(len(out.vertices) * 3)
    out.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    bpy.data.objects.remove(ob)
    return np.stack([-p[:, 0], p[:, 2], -p[:, 1]], 1)


def obstacle(name, v, faces):
    """Something the cloth cannot fall through."""
    ob = blender_mesh(name, v, faces)
    ob.modifiers.new("hit", "COLLISION")
    ob.collision.thickness_outer, ob.collision.cloth_friction, ob.collision.damping = .0035, 12, .6
    return ob


def keep_off(p, gap, posed=False):
    """Pushes points out until they are at least "gap" above the skin."""
    quads = part("body")[0]
    skin = BODY if posed else TPOSE
    n = mt.normals(skin, mt.triangles(quads)[0])
    used = np.unique(quads)
    d, k = cKDTree(skin[used]).query(p, 4)
    w = 1 / np.maximum(d, 1e-4) ** 2
    w = (w / w.sum(1, keepdims=True))[..., None]
    at_, up = (skin[used][k] * w).sum(1), (n[used][k] * w).sum(1)
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    return p + up * np.maximum(gap - ((p - at_) * up).sum(1, keepdims=True), 0)


def tailor():
    """Clothes as {name: (vertices, triangles, weights)}, made with the arms away from the body and then moved into the resting pose."""
    quads, _ = part("body")
    c = TPOSE[quads].mean(1)
    main = WEIGHTS[quads].mean(1).argmax(1)
    of = lambda *names: np.isin(main, [i for i, n in enumerate(NAMES) if n.startswith(names)])
    body = obstacle("body", TPOSE, quads)
    legs = trousers(quads, c, of, body)
    made = {"Trousers": legs, "Shirt": shirt(quads, c, of, body, *legs), "Socks": socks(quads, c, of)}
    made["Trousers"], made["Shirt"] = tuck(*legs, lambda y: (y - .850) / .035, -.012, .950), tuck(*made["Shirt"], lambda y: (.960 - y) / .070, .005)
    bpy.data.objects.remove(body)
    skin = np.unique(quads)
    out = {}
    for name, (v, t) in made.items():
        w = mt.blur(mt.borrow(v, TPOSE[skin], WEIGHTS[skin]), t, 6)
        if name == "Shirt":   # the hem follows the hips a little more than the thighs
            for tag in SIDES:
                share = w[:, bone("UpperLeg" + tag)] * .20
                w[:, bone("UpperLeg" + tag)] -= share
                w[:, bone("Hips")] += share
        w = mt.limit(w)
        moved = settle(v, w)
        moved[:, 1] -= FLOOR
        out[name] = (moved, t, w)
    return out


def tuck(v, t, where, amount, top=9):
    """Makes room between two layers: moves the cloth along its normals where "where" is above 0. Hidden cloth above "top" goes."""
    v = v + mt.normals(v, t) * (np.clip(where(v[:, 1]), 0, 1) * amount)[:, None]
    t = t[(v[t][..., 1] < top).any(1)]
    return mt.compact(t, v)[::-1]


def shirt(quads, c, of, body, tv, tt):
    worn = obstacle("trousers", tv, tt)
    sleeve = {t: (at("UpperArm" + t, True), at("LowerArm" + t, True)) for t in SIDES}
    along = lambda p: np.where(p[:, 0] > 0, reach(p, *sleeve["R"]), reach(p, *sleeve["L"]))
    torso = of("Hips", "Spine", "Chest", "Shoulder", "UpperLeg", "Neck") & (c[:, 1] > .72) & (c[:, 1] < 1.52)
    arms = of("UpperArm") & (along(c) < .85)
    v, t = cloak(quads[torso | arms], .0075, .045, .014, tv[tv[:, 1] > .78])

    def below_collar(p):   # distance outside a tilted oval around the neck that rises over the shoulders
        x, y, z = p.T
        slope = (z - .03) * .911 - (y - .045 * (x / .094) ** 2 - 1.486) * .413
        return np.where((np.abs(x) < .15) & (y > np.interp(z, (-.02, .08), (1.485, 1.36))), (np.hypot(x / .090, slope / .0824) - 1) * .088, 1)

    def cut(p):
        hem = .835 + .012 * np.cos(np.arctan2(p[:, 0], p[:, 2]) * 2) - p[:, 1]
        cuff = np.where((np.abs(p[:, 0]) > .225) & (p[:, 1] > 1.12), (along(p) - .70) * .26, -1)
        return np.maximum.reduce([hem, cuff, -below_collar(p)])
    v, t = trim(v, t, cut)
    print("shirt", len(v), "vertices")
    pins = np.clip((.024 - below_collar(v)) / .016, 0, 1)
    v = drape(v, t, pins, 50, body, 14, 2.2)
    bpy.data.objects.remove(worn)
    return mt.blur(v, t, 2), t


def trousers(quads, c, of, body):
    """Joggers with elastic cuffs."""
    legs = (of("Hips", "UpperLeg", "LowerLeg") | (of("Foot") & (c[:, 1] > .07))) & (c[:, 1] < 1.06)
    v, t = cloak(quads[legs], .0075, .034, .0135)
    v, t = trim(v, t, lambda p: np.maximum(p[:, 1] - 1.015, .093 - p[:, 1]))
    print("trousers", len(v), "vertices")
    pins = np.maximum(np.clip((v[:, 1] - .985) / .02, 0, 1), np.clip((.122 - v[:, 1]) / .015, 0, 1))
    ankle = np.where((v[:, 0] > 0)[:, None], at("FootR", True), at("FootL", True)) * np.array((1, 0, 1))
    k = np.clip((.150 - v[:, 1]) / .04, 0, 1)[:, None]          # gather the ankles into the cuffs
    v = v * np.array((1, 1, 1)) * (1 - .22 * k) + ankle * .22 * k + v * np.array((0, .22, 0)) * k
    v = drape(v, t, pins, 46, body, 11, .8, .04)
    return mt.blur(v, t, 1), t


BIG = part("body")[0]
BIG = np.unique(BIG)[np.linalg.norm(BODY[np.unique(BIG)] - (-.0935, .0290, .2205), axis=1).argmin()]
TOE = TPOSE[BIG]   # his big toe looks out of the left sock


def socks(quads, c, of):
    """The toes share one soft hull, otherwise he would be wearing gloves on his feet."""
    feet = (of("Foot", "Toes") | (of("LowerLeg") & (c[:, 1] < .27)))
    toes = TPOSE[np.unique(quads[of("Toes") & (c[:, 0] > 0)])]
    rng = np.random.default_rng(1)
    mix = rng.dirichlet(np.full(4, .5), 60000)
    web = (toes[rng.integers(len(toes), size=(60000, 4))] * mix[..., None]).sum(1)
    v, t = cloak(quads[feet & (c[:, 0] > 0)], .004, .012, .0026, web)
    v, t = trim(v, t, lambda p: p[:, 1] - .235)
    v = keep_off(mt.blur(v, t, 5), .0022)
    left, lt = trim(v * np.array((-1, 1, 1)), t[:, ::-1], lambda p: .0150 - np.linalg.norm((p - TOE) * np.array((1, 1.1, 1)), axis=1))
    return np.concatenate([v, left]), np.concatenate([t, lt + len(v)])


def hem(v, t, ring, width, thick, collar=False):
    """A folded edge along an opening: a strip on top of the cloth that wraps around its rim. A collar stands off the rim instead.

    Returns vertices, triangles and UVs in metres (along the edge, across it)."""
    ring = np.array(ring)
    n = mt.normals(v, t)
    even_out = lambda a, rounds: a if rounds == 0 else even_out(a * .5 + (np.roll(a, 1, 0) + np.roll(a, -1, 0)) * .25, rounds - 1)
    p = even_out(v[ring], 6)
    along = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    out = n[ring] - along * (n[ring] * along).sum(1, keepdims=True)
    out = even_out(out, 12)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    away = np.cross(along, out)
    inside = mt.neighbours(t, len(v))[ring] @ v - v[ring]
    away *= np.where((away * inside).sum() > 0, -1, 1)
    tree = cKDTree(v)

    def onto(q, lift):   # rests on the cloth
        k = tree.query(q)[1]
        return q + n[k] * (((v[k] - q) * n[k]).sum(1, keepdims=True) + lift)
    if collar:
        rows = [onto(p - away * .005, -.0006), onto(p - away * .0045, thick)] + [
            keep_off(p + away * width * x + out * thick * h, .0012 + thick * h, True) for x, h in ((.10, 1.15), (.35, 1.35), (.65, 1.35), (.9, 1.0), (1.0, .3), (.85, 0))]
    else:
        rows = [p + away * .0012 - out * .0012, p + away * .0022 + out * thick * .5] + [onto(p - away * width * x, thick) for x in (.05, .35, .7, 1.0)] + [onto(p - away * width * 1.04, -.0006)]
    m, k = len(ring), len(rows)
    q = np.array([(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(k - 1) for j in range(m)])
    pts = np.concatenate(rows)
    step = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    start, down = np.concatenate([[0], np.cumsum(step)[:-1]]), np.arange(k) * width / (k - 2)
    j, i = np.tile(np.arange(m), k - 1), np.repeat(np.arange(k - 1), m)
    uv = np.stack([np.stack([start[j] + step[j] * a, down[i + e]], 1) for a, e in ((0, 0), (1, 0), (1, 1), (0, 1))], 1)
    face = np.cross(pts[q[:, 1]] - pts[q[:, 0]], pts[q[:, 2]] - pts[q[:, 0]])
    if (face[m:3 * m] * np.tile(out, (2, 1))).sum() < 0:
        q, uv = q[:, ::-1], uv[:, ::-1]
    return pts, *mt.triangles(q, uv)


def box_uv(v, tri):
    """UVs in metres, projected along the main direction of each triangle, so the shared fabric textures keep their real size."""
    p = v[tri]
    a = np.abs(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])).argmax(1)[:, None, None]
    return np.where(a == 0, p[..., [2, 1]], np.where(a == 1, p[..., [0, 2]], p[..., [0, 1]]))


def finish_clothes(made):
    """Adds collar, cuffs and hems. Returns {name: (vertices, triangles, UVs in metres, weights, look)}; look is 1 for the print and 2 for ribbing."""
    out = {}
    for name, (v, t, w) in made.items():
        v = even(v, t, 14)
        vs, ts, us, looks, base = [v], [t], [box_uv(v, t)], [np.zeros(len(t))], len(v)
        for ring in [r for r in loops(t) if len(r) > 30]:
            y = v[ring, 1].mean()
            if name == "Trousers" and y > .5:
                continue
            collar = name == "Shirt" and y > 1.38
            width, thick = (.018, .0022) if collar else {"Shirt": (.020, .0014), "Trousers": (.045, .002), "Socks": (.02, .002)}[name]
            pv, pt, pu = hem(v, t, ring, width, thick, collar)
            vs.append(pv), ts.append(pt + base), us.append(pu if name != "Shirt" or collar else box_uv(pv, pt)), looks.append(np.full(len(pt), 2 * collar))
            base += len(pv)
        nv, nt = np.concatenate(vs), np.concatenate(ts)
        look = np.concatenate(looks)
        if name == "Shirt":
            n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
            c = v[t].mean(1)
            look[:len(t)] = (np.abs(n).argmax(1) == 2) & (n[:, 2] > 0) & (np.abs(c[:, 0]) < .123) & (np.abs(c[:, 1] - 1.265) < .112)
        out[name] = (nv, nt, np.concatenate(us), mt.limit(np.concatenate([w, mt.borrow(nv[len(v):], v, w, 4)])), look)
    return out
