"""Prepares simple coloured copies of both characters for flipbook.py. Run it with the bpy package after rebuilding a model."""
from pathlib import Path

import bpy
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2] / "Assets/Scruffed"
OUT = Path(__file__).resolve().parent / "out"
PLAIN = {"OwnerHair": (.17, .11, .08), "OwnerShirt": (.55, .57, .59), "OwnerPrint": (.60, .62, .64), "OwnerCollar": (.45, .47, .49), "OwnerTrousers": (.14, .17, .25), "OwnerSocks": (.80, .55, .16),
         "CatEye": (.55, .62, .16), "OwnerEye": (.85, .85, .82), "CatTongue": (.85, .5, .5), "CatTooth": (.95, .92, .85), "CatClaw": (.9, .86, .8)}
for who, wanted in (("Cat", ("CatBody", "CatEyes", "CatTongue", "CatTeeth", "CatClaws")), ("Owner", ("OwnerSkin", "OwnerShirt", "OwnerTrousers", "OwnerSocks", "OwnerEyes"))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(ROOT / f"Models/{who}.fbx"))
    names = [l.split("|")[0] for l in open(OUT / ("skeleton.txt" if who == "Cat" else "skeleton_owner.txt"))]
    vs, ts, ws, cs, base = [], [], [], [], 0
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name not in wanted:
            continue
        if who == "Owner" and o.name != "OwnerEyes":   # a sketch does not need every wrinkle
            if o.data.shape_keys:
                o.shape_key_clear()
            for mod in list(o.modifiers):
                o.modifiers.remove(mod)
            d = o.modifiers.new("d", "DECIMATE")
            d.ratio = .16
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier="d")
        m = o.data
        m.transform(o.matrix_world)
        v = np.array([p.co for p in m.vertices])
        v = np.stack([-v[:, 0], v[:, 2], -v[:, 1]], 1)
        tri = np.array([tuple(p.vertices) for p in m.polygons])
        w = np.zeros((len(v), len(names)))
        index = {g.index: names.index(g.name) for g in o.vertex_groups}
        for p in m.vertices:
            for g in p.groups:
                w[p.index, index[g.group]] = g.weight
        colour = np.zeros((len(v), 3))
        texture = {"CatBody": "CatFur", "OwnerSkin": "OwnerSkin"}.get(o.name)
        if texture:
            image = cv2.imread(str(ROOT / f"Textures/{texture}.png"))[::-1, :, ::-1] / 255
            uv = np.empty(len(m.loops) * 2)
            m.uv_layers[0].data.foreach_get("uv", uv)
            px = (uv.reshape(-1, 2) % 1 * image.shape[0]).astype(int).clip(0, image.shape[0] - 1)
            for p in m.polygons:
                for i, k in zip(p.vertices, p.loop_indices):
                    colour[i] = image[px[k, 1], px[k, 0]]
        else:
            for p in m.polygons:
                colour[list(p.vertices)] = PLAIN[m.materials[p.material_index].name.split(".")[0]]
        vs.append(v), ts.append(tri[:, ::-1] + base), ws.append(w / np.maximum(w.sum(1, keepdims=True), 1e-9)), cs.append(colour)
        base += len(v)
    tri = np.concatenate(ts)
    np.savez(OUT / f"{who.lower()}_mesh.npz", v=np.concatenate(vs), tri=tri, w=np.concatenate(ws), colour=np.concatenate(cs))
    print(who, base, "vertices")
