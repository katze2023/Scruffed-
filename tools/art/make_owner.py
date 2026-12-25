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
from characters import add, export, skeleton, solid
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
    rig = skeleton("OwnerRig", BONES)

    def put(name, materials, made, **more):
        shapes = made.get("shapes")
        add(rig, BONES, name, materials, made["v"], made["tri"], made["uv"], made["w"], None if shapes is None else dict(zip(SHAPES, shapes)), made.get("n"), **more)

    put("OwnerSkin", "OwnerSkin", skin)
    for name, material, clear in (("OwnerEyes", "OwnerEye", False), ("OwnerCornea", "OwnerCornea", True)):
        both = [(tag, *owner_face.eyeball(c, clear)) for tag, c in owner_face.EYES.items()]
        put(name, material, dict(v=np.concatenate([p[1] for p in both]), tri=np.concatenate([p[2] + i * len(p[1]) for i, p in enumerate(both)]),
                                 uv=np.concatenate([p[3] for p in both]), w=np.concatenate([solid(BONES, "Eye" + p[0], len(p[1])) for p in both])))
    put("OwnerMouth", "OwnerMouth", owner_face.mouth())
    put("OwnerHair", "OwnerHair", owner_hair.cards(skin, rng))
    put("OwnerBrows", "OwnerStrand", owner_hair.brows(skin, rng))
    put("OwnerLashes", "OwnerStrand", owner_hair.lashes(rng))
    put("OwnerStubble", "OwnerStrand", owner_hair.stubble(skin, rng))
    put("OwnerArmHair", "OwnerArmHair", owner_hair.arm_hair(skin, rng))
    for name, materials, tile in (("Shirt", "OwnerShirt OwnerPrint OwnerCollar", (.25, .25, .09)), ("Trousers", "OwnerTrousers", (.25,)), ("Socks", "OwnerSocks", (.09,))):
        v, tri, uv, w, look = clothes[name]
        put("Owner" + name, materials, dict(v=v, tri=tri, uv=uv / np.array(tile)[look.astype(int)][:, None, None], w=w), look=look)
    export("Owner", BONES, [a for a in sys.argv[1:] if a.endswith(".txt")])


if __name__ == "__main__":
    main()
