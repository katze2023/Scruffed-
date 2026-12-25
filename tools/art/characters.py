"""What both characters need: shapes to sculpt with, noise, texture baking, skeletons, skinned meshes and the FBX export."""
from pathlib import Path

import bpy
import cv2
import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[2] / "Assets/Scruffed"


# ---------- Shapes, as signed distances ----------

def smin(a, b, k):
    """Joins two shapes with a soft seam of about k metres."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def cone(p, a, b, ra, rb, squash=(1, 1, 1)):
    """A limb that goes from a to b and changes thickness on the way."""
    s = np.array(squash, np.float32)
    q, a, b = p * s, np.array(a, np.float32) * s, np.array(b, np.float32) * s
    d = b - a
    t = np.clip(((q - a) @ d) / (d @ d + 1e-12), 0, 1)
    return np.linalg.norm(q - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)


def ball(p, c, r):
    r = np.array(r if np.ndim(r) else (r, r, r), np.float32)
    q = (p - np.array(c, np.float32)) / r
    return (np.linalg.norm(q, axis=-1) - 1) * r.min()


# ---------- Textures ----------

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


def save_atlas(name, hit, values):
    """Bleeds colours past the UV islands, so distant mip levels stay clean, and writes the texture."""
    img = np.zeros((*hit.shape, 4), np.uint8)
    img[hit] = (np.clip(values, 0, 1) * 255 + .5).astype(np.uint8)
    _, lab = cv2.distanceTransformWithLabels((~hit).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros((lab.max() + 1, 4), np.uint8)
    lut[lab[hit]] = img[hit]
    Image.fromarray(lut[lab][::-1], "RGBA").save(ART / f"Textures/{name}.png")


# ---------- Blender ----------

def b(p):
    """Unity to Blender. Unity mirrors X when it imports."""
    return -p[0], -p[2], p[1]


def flip(a):
    """The same for whole arrays."""
    return np.stack([-a[..., 0], -a[..., 2], a[..., 1]], -1)


def skeleton(name, bones):
    """Bones as {name: (parent, start, end)}."""
    arm = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (parent, a, e) in bones.items():
        k = arm.edit_bones.new(n)
        k.head, k.tail = b(a), b(e)
        k.parent = arm.edit_bones[parent] if parent else None
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def solid(bones, bone, count):
    """Weights for something that follows a single bone."""
    w = np.zeros((count, len(bones)))
    w[:, list(bones).index(bone)] = 1
    return w


def add(rig, bones, name, materials, v, tri, uv, w, shapes=None, n=None, look=None):
    """Creates one skinned mesh. "shapes" is {name: offsets} and "look" picks one of the materials for every triangle."""
    me = bpy.data.meshes.new(name)
    co = flip(np.asarray(v, float))
    me.from_pydata(co.tolist(), [], tri[:, ::-1].tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[:, ::-1].reshape(-1).astype(np.float32))
    for m in materials.split():
        me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set("use_smooth", np.ones(len(tri), bool))
    if look is not None:
        me.polygons.foreach_set("material_index", look.astype(np.int32))
    if n is not None:
        me.normals_split_custom_set_from_vertices(flip(n).tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if w.shape[1] < len(bones):
        w = np.pad(w, ((0, 0), (0, len(bones) - w.shape[1])))
    for i, bone in enumerate(bones):
        used = np.nonzero(w[:, i] > 1e-3)[0]
        if len(used):
            g = ob.vertex_groups.new(name=bone)
            for k, x in zip(used.tolist(), w[used, i].tolist()):
                g.add([k], x, "REPLACE")
    keep = {k: d for k, d in (shapes or {}).items() if np.abs(d).max() > 1e-5}
    if keep:
        ob.shape_key_add(name="Basis")
        for k, d in keep.items():
            ob.shape_key_add(name=k).data.foreach_set("co", (co + flip(d)).reshape(-1).astype(np.float32))
    ob.parent = rig
    ob.modifiers.new("Rig", "ARMATURE").object = rig
    print(f"{name}: {len(v)} vertices, {len(tri)} triangles")


def export(name, bones, paths=()):
    """Writes Models/<name>.fbx, and the skeleton in Unity space to a text file for testing the animation outside Unity."""
    for o in bpy.context.scene.objects:
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(ART / f"Models/{name}.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=False,
                             add_leaf_bones=False, mesh_smooth_type="FACE", use_mesh_modifiers=False, bake_anim=False)
    for path in paths:
        Path(path).write_text("\n".join(f"{n}|{p or ''}|{a[0]:.6f} {a[1]:.6f} {a[2]:.6f}" for n, (p, a, _) in bones.items()))
