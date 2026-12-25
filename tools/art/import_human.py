"""Builds the owner's body from the MakeHuman base mesh and stores it in human.npz, which make_owner.py dresses and rigs.

Only needed to change his build or his face: python tools/art/import_human.py path/to/makehuman
The base mesh, the targets and the weights come from https://github.com/makehumancommunity/makehuman, whose authors released
them under CC0 (see LICENSE.ASSETS.md there). The program itself is AGPL, so none of its code is used here.

MakeHuman works in decimetres with his left at +x. We want metres with his right at +x, as Unity does.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
HEIGHT = 1.79

# How he differs from the neutral mesh. He is about 36, average build, soft around the middle and short on sleep.
MACRO = {
    "macrodetails/caucasian-male-young": .86, "macrodetails/caucasian-male-old": .14,
    "macrodetails/universal-male-young-averagemuscle-averageweight": .66, "macrodetails/universal-male-young-averagemuscle-maxweight": .10,
    "macrodetails/universal-male-young-maxmuscle-averageweight": .10, "macrodetails/universal-male-old-averagemuscle-averageweight": .14,
    "macrodetails/proportions/male-young-averagemuscle-averageweight-idealproportions": .35,
}
FACE = {
    "head/head-oval": .35, "head/head-rectangular": .30, "head/head-scale-depth-incr": .15,
    "chin/chin-width-incr": .25, "chin/chin-prominent-incr": .30, "chin/chin-bones-incr": .25, "chin/chin-cleft-incr": .15,
    "nose/nose-hump-incr": .35, "nose/nose-width1-decr": .10, "nose/nose-scale-vert-decr": .15, "nose/nose-point-up": .15, "nose/nose-width3-incr": .15, "nose/nose-volume-incr": .15,
    "cheek/l-cheek-bones-incr": .30, "cheek/r-cheek-bones-incr": .30, "cheek/l-cheek-inner-decr": .25, "cheek/r-cheek-inner-decr": .25,
    "eyes/l-eye-bag-incr": .55, "eyes/r-eye-bag-incr": .55, "eyes/l-eye-eyefold-down": .30, "eyes/r-eye-eyefold-down": .35, "eyes/l-eye-height2-incr": .30, "eyes/r-eye-height2-incr": .30, "eyes/l-eye-height1-incr": .15, "eyes/r-eye-height1-incr": .15,
    "eyebrows/eyebrows-trans-down": .10, "head/head-scale-vert-decr": .18, "forehead/forehead-scale-vert-decr": .12, "forehead/forehead-temple-decr": .10,
    "mouth/mouth-scale-horiz-incr": .12, "mouth/mouth-lowerlip-volume-incr": .35, "mouth/mouth-upperlip-volume-incr": .45, "mouth/mouth-upperlip-height-incr": .35, "mouth/mouth-lowerlip-height-incr": .25, "mouth/mouth-cupidsbow-incr": .35, "mouth/mouth-laugh-lines-in": .35, "mouth/mouth-angles-down": .10,
    "ears/l-ear-wing-incr": .20, "ears/r-ear-wing-incr": .26, "neck/neck-scale-horiz-incr": .15,
    "stomach/stomach-tone-decr": .40,
    # Nobody is symmetrical
    "asym/asym-nose-1-l": .30, "asym/asym-mouth-1-r": .22, "asym/asym-brown-1-l": .35, "asym/asym-jaw-1-r": .20, "asym/asym-eye-4-l": .20, "asym/asym-cheek-1-l": .2,
}
# Face shapes for the game: name -> expression units
UNITS = "expression/units/caucasian/"
SHAPES = {
    "BlinkL": {"eye-left-closure": 1}, "BlinkR": {"eye-right-closure": 1},
    "Wide": {"eye-left-opened-up": 1, "eye-right-opened-up": 1},
    "Squint": {"eye-left-slit": 1, "eye-right-slit": 1},
    "BrowsDown": {"eyebrows-left-down": 1, "eyebrows-right-down": 1},
    "BrowsUp": {"eyebrows-left-up": 1, "eyebrows-right-up": 1},
    "BrowsSad": {"eyebrows-left-inner-up": 1, "eyebrows-right-inner-up": 1},
    "Open": {"mouth-open": 1}, "Pucker": {"mouth-pursing": .7, "mouth-protusion": .6},
    "Smile": {"mouth-corner-puller": 1, "mouth-part-later": .15},
    "Frown": {"mouth-depression": 1}, "Snarl": {"nose-compression": 1, "nose-left-elevation": .7, "nose-right-elevation": .7, "mouth-elevation": .6},
    "Press": {"mouth-compression": 1}, "Stretch": {"mouth-retraction": 1},
}
# Our bones and the MakeHuman bones they replace. The head of the first one is where ours starts.
BONES = {
    "Hips": (None, ["root", "pelvis.L", "pelvis.R", "spine05"]), "Spine": ("Hips", ["spine04", "spine03"]), "Chest": ("Spine", ["spine02", "spine01", "breast.L", "breast.R"]),
    "Neck": ("Chest", ["neck01", "neck02", "neck03"]), "Head": ("Neck", ["head"]),
}
SIDE = {
    "Shoulder": ("Chest", ["clavicle", "shoulder01"]), "UpperArm": ("Shoulder", ["upperarm01", "upperarm02"]), "LowerArm": ("UpperArm", ["lowerarm01", "lowerarm02"]),
    "Hand": ("LowerArm", ["wrist", "metacarpal1", "metacarpal2", "metacarpal3", "metacarpal4"]),
    "UpperLeg": ("Hips", ["upperleg01", "upperleg02"]), "LowerLeg": ("UpperLeg", ["lowerleg01", "lowerleg02"]), "Foot": ("LowerLeg", ["foot"]),
    "Toes": ("Foot", ["toe2-1", "toe1-1", "toe1-2"] + [f"toe{t}-{k}" for t in (2, 3, 4, 5) for k in (1, 2, 3)]),
}
for i, finger in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky")):
    for k in (1, 2, 3):
        SIDE[f"{finger}{k}"] = (f"{finger}{k - 1}" if k > 1 else "Hand", [f"finger{i + 1}-{k}"])
for name, (parent, sources) in SIDE.items():
    for tag in "RL":
        BONES[name + tag] = (parent + tag if parent in SIDE else parent, [f"{s}.{tag}" for s in sources])


def read_obj(path):
    v, vt, faces, uvs, groups, names, group = [], [], [], [], [], [], ""
    for line in path.read_text().splitlines():
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            v.append([float(x) for x in p[1:4]])
        elif p[0] == "vt":
            vt.append([float(x) for x in p[1:3]])
        elif p[0] == "g":
            group = p[1]
            if group not in names:
                names.append(group)
        elif p[0] == "f":
            c = [q.split("/") for q in p[1:]]
            c += c[:1] * (4 - len(c))   # triangles repeat a corner
            faces.append([int(q[0]) - 1 for q in c])
            uvs.append([int(q[1]) - 1 for q in c])
            groups.append(names.index(group))
    return np.array(v), np.array(vt), np.array(faces), np.array(uvs), np.array(groups), names


def main(checkout):
    data = Path(checkout) / "makehuman/data"
    assert "CC0" in (Path(checkout) / "LICENSE.ASSETS.md").read_text()[:200]
    v, vt, faces, face_uv, groups, names = read_obj(data / "3dobjs/base.obj")

    def target(name):
        d = np.zeros_like(v)
        for line in (data / "targets" / f"{name}.target").read_text().splitlines():
            if line.strip() and line[0] != "#":
                i, x, y, z = line.split()
                d[int(i)] = float(x), float(y), float(z)
        return d
    for name, amount in {**MACRO, **FACE}.items():
        v = v + target(name) * amount
    body = np.unique(faces[groups == names.index("body")])
    feet, top = v[body, 1].min(), v[body, 1].max()
    scale = HEIGHT / (top - feet)
    flip = np.array((-1, 1, 1))
    ours = (v - (0, feet, 0)) * scale * flip

    skeleton = json.loads((data / "rigs/default.mhskel").read_text())
    where = lambda bone, end: ours[skeleton["joints"][skeleton["bones"][bone][end]]].mean(0)
    table = json.loads((data / "rigs/default_weights.mhw").read_text())["weights"]
    # The face and tongue bones all belong to the head
    known = {s for _, sources in BONES.values() for s in sources}

    def owner_of(bone):
        while bone not in known:
            bone = skeleton["bones"][bone]["parent"]
        return next(n for n, (_, sources) in BONES.items() if bone in sources)
    order = list(BONES)
    weights = np.zeros((len(v), len(order)))
    for bone, pairs in table.items():
        k = order.index(owner_of(bone))
        for i, w in pairs:
            weights[int(i), k] += w
    weights /= np.maximum(weights.sum(1, keepdims=True), 1e-9)
    heads = np.array([where(BONES[n][1][0], "head") for n in order])
    tails = np.array([where(BONES[n][1][-1] if n[:-1] in ("UpperArm", "LowerArm", "UpperLeg", "LowerLeg", "Shoulder") else BONES[n][1][0], "tail") for n in order])
    parents = np.array([order.index(BONES[n][0]) if BONES[n][0] else -1 for n in order])

    shapes = []
    for name, units in SHAPES.items():
        d = sum(target(UNITS + u) * a for u, a in units.items()) * scale * flip
        shapes.append(d)
    keep = ~np.char.startswith(np.array(names)[groups], "joint")
    np.savez_compressed(HERE / "human.npz", verts=ours.astype(np.float32), uv=vt.astype(np.float32), faces=faces[keep][:, ::-1].astype(np.int32),
                        face_uv=face_uv[keep][:, ::-1].astype(np.int32), groups=groups[keep].astype(np.int16), names=np.array(names), bones=np.array(order), parents=parents,
                        heads=heads.astype(np.float32), tails=tails.astype(np.float32), weights=weights.astype(np.float32),
                        shape_names=np.array(list(SHAPES)), shapes=np.array(shapes).astype(np.float32))
    print("height", round((top - feet) * scale, 3), "vertices", len(v), "faces", keep.sum())
    for n, h in zip(order, heads):
        print(f"{n:12}", h.round(3))


if __name__ == "__main__":
    main(sys.argv[1])
