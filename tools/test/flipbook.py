"""Draws the scenes recorded by Clips.cs as quick clay sketches, many frames per second and without Blender.

python tools/test/flipbook.py scene[,scene] [side|front|top|quarter] [step] [columns] writes out/flipbook.jpg. The cat stays in the middle of
every picture; a chequered floor of 10 cm tiles moves below it, so sliding paws are easy to spot.
"""
import math
import sys
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parent / "out"
scenes, view = sys.argv[1].split(","), sys.argv[2] if len(sys.argv) > 2 else "side"
step, columns = int(sys.argv[3]) if len(sys.argv) > 3 else 1, int(sys.argv[4]) if len(sys.argv) > 4 else 6
who = "owner" if "owner" in sys.argv else "cat"
mesh = np.load(OUT / f"{who}_mesh.npz")
V, T, W, COLOUR = mesh["v"], mesh["tri"], mesh["w"], mesh["colour"]
bones = [l.split("|") for l in open(OUT / ("skeleton.txt" if who == "cat" else "skeleton_owner.txt"))]
rest = np.array([[float(x) for x in b[2].split()] for b in bones])
skip = 0 if who == "cat" else len(open(OUT / "skeleton.txt").read().split("\n"))
size, reach = ((320, 240), .46) if who == "cat" else ((230, 300), .80)


def draw(frame):
    a = np.array([[float(x) for x in s.split()] for s in frame[skip:skip + len(bones)]])
    p = np.zeros_like(V)
    for i in range(len(bones)):
        used = W[:, i] > 0
        if used.any():
            r = np.stack([a[i, 3:6], a[i, 6:9], a[i, 9:12]], 1)
            p[used] += W[used, i:i + 1] * ((V[used] - rest[i]) @ r.T + a[i, :3])
    root = a[0, :3].copy()
    f = a[[b[0] for b in bones].index("Chest" if who == "cat" else "Hips"), 9:12] * (1, 0, 1)
    if who == "owner":   # look at him from where his feet point, also when he is lying down
        f = a[[b[0] for b in bones].index("ToesR"), 9:12] * (1, 0, 1) + a[[b[0] for b in bones].index("ToesL"), 9:12] * (1, 0, 1)
    f = f / max(np.linalg.norm(f), 1e-6)
    s = np.array((f[2], 0, -f[0]))
    look = {"side": -s, "front": -f, "top": np.array((0, -1., 0)), "quarter": (-s * .7 - f * .5 + np.array((0, -.55, 0))), "back": f + np.array((0, -.35, 0))}[view]
    look = look / np.linalg.norm(look)
    right = np.cross((0, 1, 0) if view != "top" else f, look)
    right /= np.linalg.norm(right)
    up = np.cross(look, right)
    centre = np.array((root[0], .19 + max(0, root[1] - .24) if who == "cat" else .88, root[2])) + (f * .05 if who == "cat" else 0)
    scale = size[0] / 2 / reach
    to = lambda q: np.stack([size[0] / 2 + (q - centre) @ right * scale, size[1] / 2 - (q - centre) @ up * scale], -1)
    img = np.full((size[1], size[0], 3), 236, np.uint8)
    # Floor tiles of 10 cm
    n = 14 if who == "cat" else 30
    gx, gz = np.meshgrid(np.arange(-n, n), np.arange(-n, n))
    base = np.floor(root[[0, 2]] / .1)
    cells = np.stack([gx.ravel(), gz.ravel()], 1) + base
    for cx, cz in cells[(cells.sum(1) % 2) == 0]:
        q = to(np.array([(cx, 0, cz), (cx + 1, 0, cz), (cx + 1, 0, cz + 1), (cx, 0, cz + 1)]) * .1)
        cv2.fillConvexPoly(img, np.round(q * 8).astype(np.int32), (205, 210, 214), cv2.LINE_AA, 3)
    tri = p[T]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    see = n @ look < .05
    light = .42 + .58 * np.clip(n @ (np.array((.3, .8, .2)) - look * .5), 0, 1)
    order = np.argsort(-(tri.mean(1) @ look)[see])
    q = np.round(to(tri[see][order]) * 8).astype(np.int32)
    c = (COLOUR[T[see][order]].mean(1) * light[see][order][:, None] * 255).clip(0, 255)[:, ::-1]
    for poly, col in zip(q, c.tolist()):
        cv2.fillConvexPoly(img, poly, col, cv2.LINE_8, 3)
    low = p[:, 1].min()
    cv2.putText(img, f"{low * 100:+.1f}cm", (size[0] - 62, 14), cv2.FONT_HERSHEY_SIMPLEX, .38, (90, 90, 90), 1, cv2.LINE_AA)
    return img


lines = {l.split("|", 1)[0]: l.rstrip("\n").split("|")[1:] for l in open(OUT / "motion.txt") if l.rsplit("_", 1)[0] in scenes}
names = list(lines)[::step]
tiles = []
for name in names:
    t = draw(lines[name])
    cv2.putText(t, name, (6, 14), cv2.FONT_HERSHEY_SIMPLEX, .4, (30, 30, 30), 1, cv2.LINE_AA)
    tiles.append(t)
while len(tiles) % columns:
    tiles.append(np.full_like(tiles[0], 255))
rows = [np.hstack(tiles[i:i + columns]) for i in range(0, len(tiles), columns)]
cv2.imwrite(str(OUT / "flipbook.jpg"), np.vstack(rows), [1, 88])
print(len(names), "frames")
