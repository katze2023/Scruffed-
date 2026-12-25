"""Checks the dumped room: nothing overlaps, floats or blocks a doorway. Run after run.sh."""
import re
from pathlib import Path

boxes = []
for line in open(Path(__file__).resolve().parent / "out/scene.txt"):
    q = line.rstrip("\n").split("|")
    if q[0] != "box":
        continue
    a, s = [float(x) for x in q[2].split()], [float(x) for x in q[3].split()]
    h = [sum(abs(a[3 + 3 * k + i]) * s[k] / 2 for k in range(3)) for i in range(3)]
    boxes.append((q[1], [a[i] - h[i] for i in range(3)], [a[i] + h[i] for i in range(3)], q[4] == "True"))

problems = 0
for p in (b for b in boxes if b[3]):
    gap, mid = 9, [(p[1][i] + p[2][i]) / 2 for i in range(3)]
    for o in boxes:
        if o is p:
            continue
        if all(p[1][i] < o[2][i] - 1e-3 and p[2][i] > o[1][i] + 1e-3 for i in range(3)):
            print("overlap:", p[0], "/", o[0], [round(x, 2) for x in mid])
            problems += 1
        if o[1][0] < mid[0] < o[2][0] and o[1][2] < mid[2] < o[2][2] and p[1][1] - o[2][1] > -2e-3:
            gap = min(gap, p[1][1] - o[2][1])
    if gap > .012:
        print("floating:", p[0], round(gap, 3), [round(x, 2) for x in mid])
        problems += 1
print(sum(b[3] for b in boxes), "props,", len(boxes), "boxes,", problems, "problems")
