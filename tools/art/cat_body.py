"""The cat's body: joints, the sculpt and the mesh.

The torso is a loft through real measurements (24 cm at the shoulder, 11 cm deep, 9 cm wide below the fur), limbs and head are
blends of simple volumes placed like bones and muscles. Coordinates are Unity's: x right, y up, z forward, in metres.
"""
import math

import bpy
import numpy as np
from skimage.measure import marching_cubes

import mesh_tools as mt
from characters import ball, cone, smin

# Joints of the right side. The left side mirrors them.
WITHERS, SHOULDER, ELBOW, WRIST, KNUCKLE = (.017, .232, .084), (.031, .184, .122), (.037, .124, .073), (.037, .040, .089), (.037, .0145, .104)
HIP, KNEE, HOCK, BALL = (.026, .204, -.126), (.042, .134, -.080), (.040, .066, -.158), (.040, .0135, -.134)
HEAD, TILT, BIG = np.array((0, .3040, .2030)), math.radians(10), 1.12   # middle of the skull, how far the nose points down, and size
EYE, EYE_SIZE = np.array((.0165, .0040, .0182)), .0110        # in the head's own space
EAR, EAR_TALL, EAR_LEAN, EAR_TURN = np.array((.0195, .0200, -.0095), np.float32), .0470, -.27, .50
HINGE = np.array((0, -.0085, -.0110))                         # of the jaw
GAPE = math.radians(24)                                       # the mouth is sculpted open and then closed
TAIL = [np.array((0, .2175 - .0085 * i, -.1760 - .0350 * i)) for i in range(9)]

#         z     top   belly  half width
TORSO = ((-.190, .216, .200, .006), (-.178, .222, .184, .018), (-.160, .2265, .168, .030), (-.135, .231, .156, .0375), (-.100, .2340, .148, .0400),
         (-.060, .234, .142, .0400), (-.020, .231, .137, .0420), (.020, .2285, .130, .0440), (.055, .230, .1250, .0445), (.085, .2320, .1235, .0420),
         (.110, .230, .1300, .0375), (.130, .221, .1440, .0300), (.146, .207, .1630, .0190), (.155, .196, .1780, .0080))


def head_space(p):
    """World to head coordinates."""
    q = (p - HEAD.astype(np.float32)) / BIG
    c, s = math.cos(TILT), math.sin(TILT)
    return np.stack([q[..., 0], q[..., 1] * c + q[..., 2] * s, q[..., 2] * c - q[..., 1] * s], -1)


def from_head(q):
    q = np.asarray(q, float) * BIG
    c, s = math.cos(TILT), math.sin(TILT)
    return np.stack([q[..., 0], q[..., 1] * c - q[..., 2] * s, q[..., 2] * c + q[..., 1] * s], -1) + HEAD


BONES = {
    "Hips": (None, (0, .214, -.128), (0, .218, -.075)),
    "Spine": ("Hips", (0, .218, -.075), (0, .214, -.010)),
    "Spine2": ("Spine", (0, .214, -.010), (0, .208, .052)),
    "Chest": ("Spine2", (0, .208, .052), (0, .214, .112)),
    "Neck": ("Chest", (0, .214, .112), (0, .252, .145)),
    "Neck2": ("Neck", (0, .252, .145), tuple(from_head((0, -.004, -.026)))),
    "Head": ("Neck2", tuple(from_head((0, -.004, -.026))), tuple(from_head((0, 0, .04)))),
    "Jaw": ("Head", tuple(from_head(HINGE)), tuple(from_head((0, -.020, .030)))),
}
SIDE = {
    "Ear": ("Head", from_head((.0205, .0215, -.0100)), from_head((.0300, .0620, -.0130))),
    "Eye": ("Head", from_head(EYE), from_head(EYE + (0, 0, .012))),
    "Whiskers": ("Head", from_head((.0090, -.0120, .0330)), from_head((.0300, -.0120, .0380))),
    "Scapula": ("Chest", WITHERS, SHOULDER),
    "FrontUpper": ("Scapula", SHOULDER, ELBOW),
    "FrontLower": ("FrontUpper", ELBOW, WRIST),
    "FrontPaw": ("FrontLower", WRIST, KNUCKLE),
    "FrontToes": ("FrontPaw", KNUCKLE, (.037, .008, .124)),
    "BackUpper": ("Hips", HIP, KNEE),
    "BackLower": ("BackUpper", KNEE, HOCK),
    "BackPaw": ("BackLower", HOCK, BALL),
    "BackToes": ("BackPaw", BALL, (.040, .008, -.110)),
}
for name, (parent, a, e) in SIDE.items():
    for s, tag in ((1, "R"), (-1, "L")):
        BONES[name + tag] = (parent + tag if parent in SIDE else parent, (a[0] * s, a[1], a[2]), (e[0] * s, e[1], e[2]))
for i in range(8):
    BONES[f"Tail{i + 1}"] = (f"Tail{i}" if i else "Hips", tuple(TAIL[i]), tuple(TAIL[i + 1]))
NAMES = list(BONES)


# ---------- Sculpting ----------

def paw(p, x, knuckle, tip, spread):
    """Four toes with the middle two in front, and the pads below them."""
    d = ball(p, (x, .0135, knuckle - .001), (.0125, .0105, .0125))
    for dx, back in ((-1, .0050), (-.36, 0), (.36, 0), (1, .0050)):
        toe = cone(p, (x + dx * spread * .75, .0165, knuckle + .001), (x + dx * spread, .0088, tip - .0068 - back), .0074, .0070)
        d = smin(d, toe, .0028)
        d = smin(d, ball(p, (x + dx * spread, .0036, tip - .0075 - back), (.0042, .0034, .0052)), .0016)
    return smin(d, ball(p, (x, .0046, knuckle - .0005), (.0088, .0044, .0072)), .0016)


def limbs(p):
    """Front leg and back leg of the right side."""
    # Shoulder blade, upper arm with its triceps, forearm, wrist
    d = cone(p, (.016, .222, .086), SHOULDER, .014, .0215, (1.3, 1, 1))
    d = smin(d, cone(p, SHOULDER, ELBOW, .0205, .0145), .020)
    d = smin(d, ball(p, (.0335, .160, .083), (.0120, .0300, .0215)), .022)
    d = smin(d, cone(p, ELBOW, WRIST, .0138, .0088), .012)
    d = smin(d, ball(p, (.0375, .104, .080), (.0122, .0240, .0135)), .010)
    d = smin(d, cone(p, WRIST, KNUCKLE, .0096, .0104, (1.0, 1, 1.05)), .008)
    d = smin(d, ball(p, (.0365, .0440, .0800), (.0040, .0045, .0040)), .004)          # the pad on the wrist
    d = smin(d, ball(p, (.0280, .0285, .0935), (.0040, .0062, .0045)), .004)          # dew claw
    d = smin(d, paw(p, .0370, .1050, .1265, .0112), .006)
    # Thigh, calf, heel tendon, foot
    h = cone(p, (.024, .198, -.126), KNEE, .0320, .0200, (1.5, 1, 1))
    h = smin(h, ball(p, (.0260, .184, -.150), (.0190, .0320, .0230)), .022)
    h = smin(h, cone(p, (.0330, .172, -.062), KNEE, .0100, .0165, (1.3, 1, 1)), .022)   # skin fold of the flank
    h = smin(h, cone(p, (.0410, .128, -.094), (.0402, .086, -.142), .0188, .0088, (1.2, 1, 1)), .016)
    h = smin(h, cone(p, KNEE, HOCK, .0152, .0080), .012)
    h = smin(h, cone(p, (.0400, .100, -.140), (.0400, .070, -.1655), .0055, .0058), .008)
    h = smin(h, cone(p, HOCK, BALL, .0084, .0094), .008)
    h = smin(h, paw(p, .0400, -.1330, -.1105, .0105), .006)
    return d, h


def torso(p):
    z = p[..., 2]
    t = np.array(TORSO)
    fine = np.linspace(t[0, 0], t[-1, 0], 300)
    from scipy.interpolate import PchipInterpolator
    top, low, wide = (np.interp(z, fine, PchipInterpolator(t[:, 0], t[:, k])(fine)).astype(np.float32) for k in (1, 2, 3))
    mid, high = (top + low) / 2, (top - low) / 2
    y = (p[..., 1] - mid) / high
    # Wider below the middle, narrower along the spine
    w = wide * (1 - .10 * np.clip(y, -1, 1) - .05 * np.clip(y, 0, 1) ** 2)
    r = (np.abs(p[..., 0] / w) ** 2.25 + np.abs(y) ** 2.25) ** (1 / 2.25)
    d = (r - 1) * np.minimum(w, high)
    ends = np.maximum(t[0, 0] - z, z - t[-1, 0])
    return np.where(ends > 0, np.hypot(np.maximum(d, 0), ends), d)


def jaw_space(h, angle=GAPE):
    """Undoes the opening of the mouth."""
    y, z = h[..., 1] - HINGE[1], h[..., 2] - HINGE[2]
    c, s = math.cos(angle), math.sin(angle)
    return np.stack([h[..., 0], y * c + z * s + HINGE[1], z * c - y * s + HINGE[2]], -1).astype(np.float32)


def lids(h):
    """A thin shell around the eyeball with an almond shaped opening that slants up towards the ear."""
    q = h - EYE.astype(np.float32)
    r = np.linalg.norm(q, axis=-1)
    out, side, up = eye_axes()
    u, v, w = (q @ a.astype(np.float32) for a in (side, up, out))
    v = v - .24 * u                       # slant
    # Two arcs that meet in the corners; the inner corner reaches down towards the nose
    gap = np.maximum(np.hypot(u + .0003, v + .0056) - .0126, np.hypot(u + .0003, v - .0062) - .0130)
    gap = np.minimum(gap, cone(np.stack([u, v, 0 * u], -1), (-.0085, -.0006, 0), (-.0128, -.0036, 0), .0016, .0005))
    shell = np.abs(r - (EYE_SIZE + .0010)) - .0010
    return np.where(w > -.0030, -smin(-shell, gap, .0012), .01), r, w


def eye_axes():
    """Forward, sideways and up for the right eye. Cats look slightly outwards."""
    out = np.array((.30, .10, .95))
    out /= np.linalg.norm(out)
    side = np.cross((0, 1, 0), out)
    side /= np.linalg.norm(side)
    return out, side, np.cross(out, side)


def skull(h):
    """The upper half of the head without eyelids and ears."""
    d = ball(h, (0, .0060, -.0080), (.0290, .0255, .0335))
    d = smin(d, ball(h, (.0105, .0150, .0050), (.0170, .0120, .0190)), .014)                    # brow
    d = smin(d, cone(h, (0, .0135, .0130), (0, .0020, .0385), .0165, .0070), .012)               # bridge of the nose
    d = smin(d, ball(h, (.0200, -.0080, .0055), (.0158, .0130, .0205)), .014)                    # cheekbone
    d = smin(d, ball(h, (.0190, -.0165, -.0045), (.0140, .0135, .0170)), .014)                   # jowl
    d = smin(d, ball(h, (.0072, -.0098, .0330), (.0106, .0080, .0118)), .0060)                   # whisker pads
    nose = cone(h, (.0026, -.0004, .0440), (0, -.0042, .0440), .0026, .0018)
    d = smin(d, nose, .0018)
    d = -smin(-d, cone(h, (0, -.0062, .0466), (0, -.0160, .0450), .0008, .0008), .0016)          # split of the lip
    d = -smin(-d, cone(h, (.0026, -.0020, .0478), (.0050, -.0032, .0445), .0008, .0005), .0010)  # nostril
    roof = ball(h, (0, -.0165, .0140), (.0100, .0048, .0200))
    return -smin(-d, roof, .0020)


def mandible(j):
    """The lower jaw, in the space where the mouth is closed. It is shorter and narrower than the upper lip that hangs over it."""
    x, z = np.abs(j[..., 0]), j[..., 2]
    m = cone(j, (.0140, -.0180, -.0060), (.0052, -.0212, .0250), .0070, .0052)
    m = smin(m, ball(j, (0, -.0203, .0272), (.0080, .0064, .0080)), .006)
    m = smin(m, ball(j, (0, -.0225, .0110), (.0105, .0050, .0180)), .008)
    lip = np.interp(z, (.0, .012, .022, .032), (-.0132, -.0136, -.0152, -.0148)) - .30 * x * np.clip((z - .014) / .010, 0, 1)
    m = np.maximum(m, j[..., 1] - lip)
    return -smin(-m, ball(j, (0, -.0168, .0130), (.0078, .0036, .0165)), .0015)


def head(p):
    h = head_space(p)
    d = smin(skull(h), mandible(jaw_space(h)), .0030)
    lid, r, w = lids(h)
    d = -smin(-d, np.where(w > -.004, r - EYE_SIZE - .0005, .01), .0030)
    d = smin(d, lid, .0024)
    return smin(d, ears(h), .0065) * BIG


def ear_space(h):
    """Head space to the space of the right ear: x from its inner to its outer edge, y up, z out of the opening."""
    e = h - EAR
    c, s = math.cos(EAR_LEAN), math.sin(EAR_LEAN)
    x, y = e[..., 0] * c + e[..., 1] * s, -e[..., 0] * s + e[..., 1] * c
    c, s = math.cos(EAR_TURN), math.sin(EAR_TURN)
    return np.stack([x * c - e[..., 2] * s, y, x * s + e[..., 2] * c], -1)


def from_ear(q):
    """And back to head space."""
    c, s = math.cos(EAR_TURN), math.sin(EAR_TURN)
    x, z = q[..., 0] * c + q[..., 2] * s, -q[..., 0] * s + q[..., 2] * c
    c, s = math.cos(EAR_LEAN), math.sin(EAR_LEAN)
    return np.stack([x * c - q[..., 1] * s, x * s + q[..., 1] * c, z], -1) + EAR


def ear_width(t):
    """Half the width of the ear, t from the root (0) to the tip (1)."""
    return .0212 * (1 - t ** 1.8) ** .85 + .0010


def ear_sheet(x, t):
    """How far out the middle of the curved sheet lies."""
    return -.0095 * (1 - .35 * t) + 21 * x ** 2 * (1 - .45 * t) - .0035 * t


def ears(h):
    """Curved sheets, open to the front and outwards, with the little fold on the outer edge that nobody can explain."""
    q = ear_space(h)
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    t = np.clip(y / EAR_TALL, 0, 1)
    d = np.maximum.reduce([np.abs(z - ear_sheet(x, t)) - (.0021 - .0010 * t), (np.abs(x) - ear_width(t)) * .9, y - EAR_TALL, -.012 - y])
    fold = cone(q, (.0170, .0060, .0010), (.0168, .0150, .0005), .0016, .0010)
    return smin(d, fold, .0015)


def sculpt(p):
    """Signed distance to the skin for points with x >= 0."""
    d = torso(p)
    front, back = limbs(p)
    d = smin(d, front, .026)
    d = smin(d, back, .028)
    d = smin(d, cone(p, (0, .205, .105), (0, .252, .150), .0395, .0325, (1.05, 1, 1)), .030)
    d = smin(d, cone(p, (0, .252, .150), tuple(from_head((0, .001, -.018))), .0320, .0250), .016)
    d = smin(d, head(p), .012)
    for i in range(8):
        d = smin(d, cone(p, TAIL[i], TAIL[i + 1], .0095 - .00062 * i, .0089 - .00062 * i), .012 if i == 0 else .003)
    return d


def raw_mesh(step, lo=(0, -.006, -.480), hi=(.075, .410, .285)):
    """Marching cubes over the sculpt. Only half is computed, then mirrored."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    n = np.ceil((hi - lo) / step).astype(int)
    ys, zs = lo[1] + step * np.arange(n[1]), lo[2] + step * np.arange(n[2])
    yz = np.stack(np.meshgrid(ys, zs, indexing="ij"), -1).astype(np.float32)
    half = np.stack([sculpt(np.concatenate([np.full(yz.shape[:2] + (1,), i * step, np.float32), yz], -1)).astype(np.float32) for i in range(n[0])])
    v, f, _, _ = marching_cubes(np.concatenate([half[:0:-1], half], 0), 0.0, spacing=(step,) * 3)
    outside = (v[f[:, 0]] * np.cross(v[f[:, 1]], v[f[:, 2]])).sum() > 0
    return v + (-(n[0] - 1) * step, lo[1], lo[2]), f if outside else f[:, ::-1]


# ---------- Mesh ----------

def close_mouth(v, f):
    """Turns the lower jaw up around its hinge. Returns the new points and how much each one belongs to the jaw."""
    h = head_space(v.astype(np.float32))
    near = (np.linalg.norm(h, axis=1) < .075) & (h[:, 1] < .004)
    upper, lower = np.full(len(v), 1.0), np.full(len(v), 1.0)
    q = h[near].copy()
    q[:, 0] = np.abs(q[:, 0])
    upper[near], lower[near] = skull(q), mandible(jaw_space(q))
    # The throat stays with the neck, otherwise closing the mouth would push it forward
    w = np.where(near, np.clip(.5 + (upper - lower) / .0050, 0, 1) * np.clip((h[:, 2] + .016) / .016, 0, 1) * np.clip((.0050 - lower) / .0035, 0, 1), 0)
    w = mt.blur(w[:, None], f, 14)[:, 0]
    closed = v + (from_head(jaw_space(h)) - v) * w[:, None]
    return closed, w


def eyelid_shape(v, side):
    """Offsets that close one eye. The lids slide over the eyeball until they meet a little below the middle."""
    h = head_space(v.astype(np.float32)).astype(float)
    out, across, up = eye_axes()
    mirror = np.array((side, 1, 1))
    q = h * mirror - EYE
    u, y, w = q @ across, q @ up, q @ out
    r = np.linalg.norm(q, axis=1)
    lift, turn = np.arctan2(y - .24 * u, np.maximum(w, 1e-5)), u / EYE_SIZE
    # Edges of the opening as angles, for this distance from the middle of the eye
    x = u + .0003
    top = np.arctan2(np.sqrt(np.maximum(.0126 ** 2 - x ** 2, 0)) - .0056, .0095)
    low = np.arctan2(.0062 - np.sqrt(np.maximum(.0130 ** 2 - x ** 2, 0)), .0095)
    meet = low + (top - low) * .24
    above = np.clip((1.25 - lift) / np.maximum(1.25 - top, .05), 0, 1)
    below = np.clip((lift + 1.25) / np.maximum(low + 1.25, .05), 0, 1)
    to = np.where(lift > meet, lift + (meet - .05 - top) * above, lift + (meet + .05 - low) * below)
    near = np.clip((EYE_SIZE * 1.75 - r) / (EYE_SIZE * .45), 0, 1) * np.clip((w + .001) / .004, 0, 1) * (np.abs(u) < .0128) * np.clip((.0128 - np.abs(u)) / .0025, 0, 1)
    turned = (to - lift) * near
    c, s = np.cos(turned), np.sin(turned)
    lid = r < EYE_SIZE + .0065
    grow = np.where(lid, np.maximum(EYE_SIZE + .0006 - r, 0), 0)[:, None] * q / np.maximum(r, 1e-6)[:, None]
    new = across * u[:, None] + up * (y * c + w * s)[:, None] + out * (w * c - y * s)[:, None] + grow * near[:, None]
    return (from_head((new + EYE) * mirror) - v) * (np.abs(turned) > 1e-5)[:, None]


def build(step=.0012, faces=19000):
    """The finished surface: (vertices, triangles, UVs per corner, how much each vertex belongs to the jaw)."""
    v, f = raw_mesh(step)
    v = mt.blur(v, f, 2)
    v, jaw = close_mouth(v, f)
    me = bpy.data.meshes.new("raw")
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new("raw", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)

    def group(name, values, steps=40):
        g = ob.vertex_groups.new(name=name)
        k = np.round(np.clip(values, 0, 1) * steps).astype(int)
        for i in np.unique(k):
            if i:
                g.add(np.nonzero(k == i)[0].tolist(), i / steps, "REPLACE")
    # More triangles for face, ears and paws than for the back. The vertex group protects them from being merged.
    h = head_space(v.astype(np.float32))
    eye = np.linalg.norm(np.stack([np.abs(h[:, 0]), h[:, 1], h[:, 2]], 1) - EYE, axis=1)
    keep = np.where((np.linalg.norm(h, axis=1) < .080) & (v[:, 2] > .16), .26 + .64 * np.clip((.021 - eye) / .006, 0, 1) * (h[:, 2] > .008), .05)
    keep = np.maximum(keep, np.where(v[:, 1] < .032, .22, 0))
    keep = np.maximum(keep, .60 * (np.abs(h[:, 1] + .016) < .008) * (h[:, 2] > .005) * (np.linalg.norm(h, axis=1) < .06))
    group("open", 1 - keep)
    group("jaw", jaw)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio, m.vertex_group, m.vertex_group_factor = faces / len(f), "open", 1.0
    bpy.ops.object.modifier_apply(modifier="d")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.003)
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data
    out = np.array([p.co for p in me.vertices])
    tri = np.array([tuple(p.vertices) for p in me.polygons])
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    index = ob.vertex_groups["jaw"].index
    jaw = np.array([next((g.weight for g in p.groups if g.group == index), 0.0) for p in me.vertices])
    bpy.data.objects.remove(ob)
    return out, tri, uv.reshape(-1, 3, 2), jaw
