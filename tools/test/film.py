"""Films the scenes recorded by Clips.cs: python tools/test/film.py out.mp4 [part]

Needs Blender's Python for preview.py (set BPY to it) and ffmpeg. The camera follows the character over a floor of 25 cm tiles.
Record at 20 frames per second first: EVERY=3 MOTION=gaits,sneak,... mono game.exe
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent / "out"
SIZE = (640, 360)
# scene, first and last frame, who, camera position and target relative to the subject, field of view
CUT = (("gaits", 8, 104, "Cat", (1.30, .24, .28), (0, .19, .05), 29), ("sneak", 14, 40, "Cat", (.95, .30, 1.05), (0, .15, .05), 25),
       ("jump", 6, 30, "Cat", (1.75, .45, .55), (0, .42, .10), 38), ("sit", 14, 176, "Cat", (.75, .34, 1.05), (0, .17, .02), 24),
       ("hiss", 0, 26, "Cat", (1.15, .28, .55), (0, .20, .05), 24), ("man_walk", 8, 34, "Owner", (1.70, 1.25, 2.50), (0, .92, 0), 46),
       ("man_run", 6, 36, "Owner", (3.0, 1.0, .9), (0, .92, 0), 44), ("man_slip", 0, 48, "Owner", (2.7, .85, 1.0), (0, .72, .05), 46),
       ("man_hold", 2, 22, None, (.55, 1.45, 2.0), (0, 1.18, .1), 40))
FAST = {"sit": 5}   # nobody has time to watch a cat wash itself

if __name__ == "__main__":
    lines = {l.split("|", 1)[0]: l.split("|")[1:] for l in open(OUT / "motion.txt")}
    cat = len(open(OUT / "skeleton.txt").read().split("\n"))
    shots = []
    for name, first, last, who, eye, at, fov in CUT:
        frames = [f"{name}_{i:03d}" for i in range(first, last, FAST.get(name, 1)) if f"{name}_{i:03d}" in lines]
        path = np.array([[float(x) for x in lines[f][0 if who == "Cat" else cat].split()[:3]] for f in frames]) * (1, 0, 1)
        if name == "man_slip":      # the camera did not see it coming either
            path[8:] = path[8:9]
        k = np.ones(9) / 9
        smooth = np.stack([np.convolve(np.pad(path[:, i], 4, mode="edge"), k, "valid") for i in range(3)], 1)
        rise = [.85 * max(float(lines[f][0].split()[1]) - .22, 0) if name == "jump" else 0 for f in frames]
        for f, p, up in zip(frames, smooth, rise):
            shots.append((f"film_{len(shots):04d}", f, (eye[0], eye[1] + up, eye[2]), (at[0], at[1] + up, at[2]), fov, *SIZE, 5, -.1, tuple(p.round(4)), *((who,) if who else ())))
    part = sys.argv[2] if len(sys.argv) > 2 else None
    if part:                       # "0/2" renders every other frame, so that two processes can share the work
        i, n = map(int, part.split("/"))
        todo = [s for k, s in enumerate(shots) if k % n == i and not (OUT / f"{s[0]}.jpg").exists()]
        for k in range(0, len(todo), 60):
            subprocess.run([os.environ["BPY"], str(OUT.parent / "preview.py"), repr(todo[k:k + 60])], cwd=OUT, env=dict(os.environ, STUDIO="1", TILES="1"), stdout=subprocess.DEVNULL)
        sys.exit()
    print(len(shots), "frames", json.dumps({c[0]: sum(s[1].startswith(c[0] + "_") for s in shots) for c in CUT}))
    if all((OUT / f"{s[0]}.jpg").exists() for s in shots):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "20", "-i", str(OUT / "film_%04d.jpg"), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sys.argv[1]], check=True)
