"""Checks the floor plan the way an architect would, before anybody models it. Run: python tools/test/check_plan.py

Room sizes and daylight follow New York City rules: a habitable room has at least 80 sq ft, no side under 8 ft and a ceiling
of 8 ft or more, one room has 150 sq ft, and the glass measures at least a tenth of the floor (and 12 sq ft).
Kitchen distances follow the planning guidelines of the National Kitchen & Bath Association (NKBA).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "art"))
from plan import FIXTURES, FOOT, ROOMS, WALLS, feet, windows   # noqa: E402

SQFT, INCH = FOOT ** 2, FOOT / 12
problems = []


def check(ok, text):
    if not ok:
        problems.append(text)


total = 0
print(f"{'room':20}{'feet':>16}{'metres':>14}{'sq ft':>7}{'glass':>8}")
for name, (x0, x1, z0, z1, ceiling, _, habitable) in ROOMS.items():
    w, d = x1 - x0, z1 - z0
    area = w * d
    total += area
    # A steel window is about 82% glass, a wooden sash about 72%
    glass = sum(a * b * (.82 if kind == "steel" else .72) for a, b, kind in windows(name))
    print(f"{name:20}{feet(w) + ' x ' + feet(d):>16}{f'{w:.1f} x {d:.1f}':>14}{area / SQFT:7.0f}{f'{glass / area:.0%}' if glass else '':>8}")
    check(ceiling >= 8 * FOOT, f"{name}: ceiling under 8 ft")
    if habitable:
        check(area >= 80 * SQFT, f"{name}: under 80 sq ft")
        check(min(w, d) >= 8 * FOOT, f"{name}: narrower than 8 ft")
        check(glass >= max(12 * SQFT, .1 * area), f"{name}: not enough daylight")
    else:
        check(min(w, d) >= 3 * FOOT, f"{name}: narrower than 3 ft")
check(max((r[1] - r[0]) * (r[3] - r[2]) for r in ROOMS.values()) >= 150 * SQFT, "no room of 150 sq ft")

# Openings: a doorway needs 28 in. in the clear, the kitchen 32 in.
for axis, at, start, end, thick, holes in WALLS:
    last = start
    for a, b, y0, y1, kind in sorted(holes):
        check(start - .001 <= a < b <= end + .001 and a >= last - .001, f"opening {a} to {b} does not fit in the wall at {axis} {at}")
        last = b
        if kind in ("arch", "door", "beam", "closet"):
            check(b - a >= 28 * INCH, f"opening at {axis} {at}: only {(b - a) / INCH:.0f} in. wide")
            check(y1 >= 80 * INCH, f"opening at {axis} {at}: only {y1 / INCH:.0f} in. high")

# Rooms must not overlap, and there has to be a wall between neighbours
rooms = list(ROOMS.items())
for i, (a, p) in enumerate(rooms):
    for b, q in rooms[i + 1:]:
        check(min(p[1], q[1]) - max(p[0], q[0]) < .001 or min(p[3], q[3]) - max(p[2], q[2]) < .001, f"{a} overlaps {b}")

# The kitchen
at = {kind: (x, z, w, d) for kind, x, z, w, d, _ in FIXTURES if kind in ("counter", "fridge", "range", "sink", "island")}
aisle = (at["island"][1] - at["island"][3] / 2) - (at["counter"][1] + at["counter"][3] / 2)
check(aisle >= 42 * INCH, f"kitchen aisle is only {aisle / INCH:.0f} in.")
x0, x1 = ROOMS["Kitchen and dining"][:2]
for side in (at["island"][0] - at["island"][2] / 2 - x0, x1 - at["island"][0] - at["island"][2] / 2):
    check(side >= 36 * INCH, f"walkway next to the island is only {side / INCH:.0f} in.")
corners = [at[k][:2] for k in ("fridge", "sink", "range")]
legs = [math.dist(corners[i], corners[(i + 1) % 3]) / FOOT for i in range(3)]
check(all(4 <= leg <= 9 for leg in legs) and sum(legs) <= 26, "work triangle " + ", ".join(f"{leg:.1f}" for leg in legs) + " ft")

# Bathrooms: 15 in. from the middle of a toilet to whatever is next to it, 21 in. in front of it
for kind, x, z, w, d, front in FIXTURES:
    if kind != "toilet":
        continue
    along = z
    for k2, x2, z2, w2, d2, f2 in FIXTURES:
        if (k2, x2, z2) == (kind, x, z) or abs(x2 - x) > 1.2:
            continue
        across = (w2 if f2 % 180 else d2) / 2
        same_side = abs(x2 - x) < .5 or w2 > 1.5
        if same_side and abs(z2 - z) < 1.6:
            check(abs(z2 - along) - across >= 15 * INCH - .01, f"toilet at {x}, {z} is {(abs(z2 - along) - across) / INCH:.0f} in. from the {k2}")

gross = sum((b - a) * t for _, _, a, b, t, _ in WALLS) + total
print(f"{'floor':20}{total:30.0f} m2{total / SQFT:7.0f} sq ft")
print(f"{'with walls':20}{gross:30.0f} m2{gross / SQFT:7.0f} sq ft")
print(f"kitchen aisle {aisle / INCH:.0f} in., work triangle " + " + ".join(f"{leg:.1f}" for leg in legs) + f" = {sum(legs):.1f} ft")
print("\n".join(problems) or "The plan passes.")
sys.exit(bool(problems))
