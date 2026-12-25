"""Sculpts, paints, rigs and exports the cat: Models/Cat.fbx, Textures/CatFur.png and Textures/CatEye.png.

Run with the bpy package: python tools/art/make_cat.py [skeleton.txt] [nopaint]
Coordinates are Unity's: x right, y up, z forward, in metres. cat_body.py has the anatomy, cat_coat.py the fur and
cat_face.py the eyes, teeth and claws.
"""
import sys

import bpy
import numpy as np

import cat_body
import cat_coat
import cat_face
import mesh_tools as mt
from cat_body import BONES, NAMES
from characters import add, export, flip, skeleton


def weights(v, tri, jaw):
    """Lets Blender spread heat from the bones through the body, then handles jaw and ears by hand."""
    soft = {n: k for n, k in BONES.items() if not n.startswith(("Ear", "Eye", "Whiskers", "Jaw"))}
    rig = skeleton("Heat", soft)
    me = bpy.data.meshes.new("heat")
    me.from_pydata(flip(v).tolist(), [], tri[:, ::-1].tolist())
    ob = bpy.data.objects.new("heat", me)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.scene.objects:
        o.select_set(o in (ob, rig))
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    w = np.zeros((len(v), len(NAMES)))
    index = {g.index: NAMES.index(g.name) for g in ob.vertex_groups}
    for p in me.vertices:
        for g in p.groups:
            w[p.index, index[g.group]] = g.weight
    bpy.data.objects.remove(ob)
    bpy.data.objects.remove(rig)
    lost = w.sum(1) < .2
    print("heat reached", (~lost).sum(), "of", len(v), "vertices")
    if lost.any():
        w[lost] = mt.borrow(v[lost], v[~lost], w[~lost], 4)
    w /= w.sum(1, keepdims=True)
    h = cat_body.head_space(v.astype(np.float32))
    # The whole face moves with the head
    face = np.clip((h[:, 2] + .012) / .014, 0, 1) * (np.linalg.norm(h, axis=1) < .085)
    w = w * (1 - face[:, None])
    w[:, NAMES.index("Head")] += face
    w[:, NAMES.index("Jaw")] = jaw
    w[:, :NAMES.index("Jaw")] *= (1 - jaw)[:, None]
    w[:, NAMES.index("Jaw") + 1:] *= (1 - jaw)[:, None]
    ear = np.clip((h[:, 1] - .0205 - .10 * np.maximum(.016 - np.abs(h[:, 0]), 0)) / .010, 0, 1) * (np.linalg.norm(h, axis=1) < .10) * (h[:, 1] > .0205)
    for tag, s in (("R", 1), ("L", -1)):
        k = ear * (h[:, 0] * s > 0)
        w *= (1 - k)[:, None]
        w[:, NAMES.index("Ear" + tag)] = k
    return mt.limit(mt.blur(w, tri, 2))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    paint = "nopaint" not in sys.argv
    v, tri, uv, jaw = cat_body.build()
    print("sculpted", len(v), "vertices")
    if paint:
        cat_coat.paint(v, tri, uv)
        cat_face.paint_eye()
    w = weights(v, tri, jaw)
    shapes = {"BlinkR": cat_body.eyelid_shape(v, 1), "BlinkL": cat_body.eyelid_shape(v, -1)}
    rig = skeleton("CatRig", BONES)
    add(rig, BONES, "CatBody", "CatSkin", v, tri, uv, w, shapes)

    fur, *lie = cat_coat.shells(v, tri, uv, w, shapes)
    add(rig, BONES, "CatFur", " ".join(f"CatFur{i:02d}" for i in range(1, cat_coat.SHELLS + 1)), fur["v"], fur["tri"], fur["uv"], fur["w"], fur["shapes"], fur["n"], fur["look"])
    hair, tufts = cat_coat.guard_hairs(v, tri, uv, w, shapes, *lie), cat_coat.ear_hairs(v, tri, uv, w, fur["shapes"])
    tufts["tri"] = tufts["tri"] + len(hair["v"])
    hair = {k: np.concatenate([hair[k], tufts[k]]) for k in ("v", "tri", "uv", "w", "n")} | {"shapes": {k: np.concatenate([d, tufts["shapes"][k]]) for k, d in hair["shapes"].items()}}
    add(rig, BONES, "CatHair", "CatHair", hair["v"], hair["tri"], hair["uv"], hair["w"], hair["shapes"], hair["n"])
    wv, wt, ww = cat_coat.whiskers()
    blank = lambda t: np.zeros((len(t), 3, 2))
    add(rig, BONES, "CatWhiskers", "CatWhisker", wv, wt, blank(wt), ww)

    for name, material, make in (("CatEyes", "CatEye", cat_face.eye), ("CatCornea", "CatCornea", cat_face.cornea)):
        both = [make(s) for s in (1, -1)]
        count = len(both[0][0])
        ew = np.zeros((count * 2, len(NAMES)))
        ew[:count, NAMES.index("EyeR")] = ew[count:, NAMES.index("EyeL")] = 1
        add(rig, BONES, name, material, np.concatenate([p[0] for p in both]), np.concatenate([both[0][1], both[1][1] + count]),
            np.concatenate([p[2] for p in both]), ew, {k: np.concatenate([p[3][k] for p in both]) for k in both[0][3]})
    tv, tt, tw, _ = cat_face.teeth()
    add(rig, BONES, "CatTeeth", "CatTooth", tv, tt, blank(tt), tw)
    tv, tt, tw, move = cat_face.tongue()
    add(rig, BONES, "CatTongue", "CatTongue", tv, tt, blank(tt), tw, {"Tongue": move})
    cv, ct, cw, move = cat_face.claws()
    add(rig, BONES, "CatClaws", "CatClaw", cv, ct, blank(ct), cw, {"Claws": move})
    export("Cat", BONES, [a for a in sys.argv[1:] if a.endswith(".txt")])


if __name__ == "__main__":
    main()
