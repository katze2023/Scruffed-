"""Dresses, paints, rigs and exports the owner: Models/Owner.fbx and the Owner textures.

Run with the bpy package: python tools/art/make_owner.py [skeleton.txt] [quick] [nopaint]
"quick" reuses the clothes from the last run, because draping them takes two minutes, and "nopaint" keeps the textures.

His body is the public domain (CC0) MakeHuman base mesh, shaped into a particular man by import_human.py. Everything he wears
and everything that grows on him is made here. Coordinates are Unity's: x right, y up, z forward, in metres.
He is 1.79 m tall and has not slept well since adopting the cat.
"""
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np

import mesh_tools as mt
import owner_clothes
import owner_face
import owner_hair
import owner_skin
from make_cat import ART, b
from owner_body import HEADS, NAMES, PARENT, SHAPES, TAILS, bare_skin, bone

CACHE = Path(tempfile.gettempdir()) / "scruffed_clothes.npz"
BONES = {n: (NAMES[p] if p >= 0 else None, HEADS[i], TAILS[i]) for i, (n, p) in enumerate(zip(NAMES, PARENT))}
for side, centre in owner_face.EYES.items():
    BONES["Eye" + side] = ("Head", centre, centre + np.array((0, 0, .02)))


def dress():
    if "quick" in sys.argv and CACHE.exists():
        d = np.load(CACHE)
        made = {k: tuple(d[f"{k}_{n}"] for n in "vtw") for k in ("Trousers", "Shirt", "Socks")}
    else:
        made = owner_clothes.tailor()
        np.savez(CACHE, **{f"{k}_{n}": a for k, c in made.items() for n, a in zip("vtw", c)})
    return owner_clothes.finish_clothes(made)


def skeleton():
    arm = bpy.data.armatures.new("OwnerRig")
    rig = bpy.data.objects.new("OwnerRig", arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (parent, a, e) in BONES.items():
        k = arm.edit_bones.new(n)
        k.head, k.tail = b(a), b(e)
        k.parent = arm.edit_bones[parent] if parent else None
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def add(rig, name, materials, v, tri, uv, w, shapes=None, n=None, look=None):
    """Creates one skinned mesh. Shapes are offsets, one array for every name in SHAPES. "look" picks a material for every triangle."""
    me = bpy.data.meshes.new(name)
    flip = lambda a: np.stack([-a[..., 0], -a[..., 2], a[..., 1]], -1)   # Unity to Blender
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
    if w.shape[1] < len(BONES):
        w = np.pad(w, ((0, 0), (0, len(BONES) - w.shape[1])))
    for i, bone_name in enumerate(BONES):
        used = np.nonzero(w[:, i] > 1e-3)[0]
        if len(used):
            g = ob.vertex_groups.new(name=bone_name)
            for k, x in zip(used.tolist(), w[used, i].tolist()):
                g.add([k], x, "REPLACE")
    if shapes is not None:
        ob.shape_key_add(name="Basis")
        for shape_name, d in zip(SHAPES, shapes):
            if np.abs(d).max() < 1e-5:
                continue
            ob.shape_key_add(name=shape_name).data.foreach_set("co", (co + flip(d)).reshape(-1).astype(np.float32))
    ob.parent = rig
    ob.modifiers.new("Rig", "ARMATURE").object = rig
    print(f"{name}: {len(v)} vertices, {len(tri)} triangles")


def solid(bone_name, count):
    w = np.zeros((count, len(BONES)))
    w[:, list(BONES).index(bone_name)] = 1
    return w


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = np.random.default_rng(4)
    skin = bare_skin(owner_clothes.TOE)
    if "nopaint" not in sys.argv:
        owner_face.paint_eye()
        owner_face.paint_mouth()
        owner_hair.paint_locks()
        owner_skin.paint(skin)
    clothes = dress()
    rig = skeleton()
    add(rig, "OwnerSkin", "OwnerSkin", *[skin[k] for k in ("v", "tri", "uv", "w", "shapes")])

    pieces = [(tag, owner_face.eyeball(c, clear)) for clear in (False, True) for tag, c in owner_face.EYES.items()]
    for name, material, two in (("OwnerEyes", "OwnerEye", pieces[:2]), ("OwnerCornea", "OwnerCornea", pieces[2:])):
        v = np.concatenate([p[1][0] for p in two])
        tri = np.concatenate([p[1][1] + i * len(two[0][1][0]) for i, p in enumerate(two)])
        add(rig, name, material, v, tri, np.concatenate([p[1][2] for p in two]), np.concatenate([solid("Eye" + tag, len(p[0])) for tag, p in two]))
    teeth = owner_face.mouth()
    add(rig, "OwnerMouth", "OwnerMouth", *[teeth[k] for k in ("v", "tri", "uv", "w", "shapes")])

    locks = owner_hair.cards(skin, rng)
    add(rig, "OwnerHair", "OwnerHair", *[locks[k] for k in ("v", "tri", "uv", "w", "shapes", "n")])
    for name, material, made in (("OwnerBrows", "OwnerStrand", owner_hair.brows(skin, rng)), ("OwnerLashes", "OwnerStrand", owner_hair.lashes(rng)),
                                 ("OwnerStubble", "OwnerStrand", owner_hair.stubble(skin, rng)), ("OwnerArmHair", "OwnerArmHair", owner_hair.arm_hair(skin, rng))):
        add(rig, name, material, *[made[k] for k in ("v", "tri", "uv", "w", "shapes", "n")])

    for name, materials, tile in (("Shirt", "OwnerShirt OwnerPrint OwnerCollar", (.25, .25, .09)), ("Trousers", "OwnerTrousers", (.25,)), ("Socks", "OwnerSocks", (.09,))):
        v, tri, uv, w, look = clothes[name]
        add(rig, "Owner" + name, materials, v, tri, uv / np.array(tile)[look.astype(int)][:, None, None], w, look=look)

    for o in bpy.context.scene.objects:
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(ART / "Models/Owner.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=False,
                             add_leaf_bones=False, mesh_smooth_type="FACE", use_mesh_modifiers=False, bake_anim=False)
    paths = [a for a in sys.argv[1:] if a.endswith(".txt")]
    if paths:   # skeleton in Unity space, for testing the animation code outside Unity
        Path(paths[0]).write_text("\n".join(f"{n}|{p or ''}|{a[0]:.6f} {a[1]:.6f} {a[2]:.6f}" for n, (p, a, _) in BONES.items()))


if __name__ == "__main__":
    main()
