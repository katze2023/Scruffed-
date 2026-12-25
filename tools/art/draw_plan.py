"""Draws the floor plan as an architect would, straight from plan.py: python tools/art/draw_plan.py

Needs cairocffi. With --furnished it also draws the furniture, read from RoomBuilder.House.cs.
"""
import math
import re
import sys
from pathlib import Path

import cairocffi as cairo

from plan import BEAMS, CHIMNEY, COLUMNS, DOORS, FIXTURES, FOOT, ROOMS, WALLS, feet, outside

ROOT = Path(__file__).resolve().parents[2]
PPM = 118                                   # pixels per metre
LEFT, TOP = 210, 330                        # margins
X0, X1, Z0, Z1 = -8.18, 7.94, -6.54, 5.34   # outside faces of the building
W, H = int((X1 - X0) * PPM + LEFT + 190), int((Z1 - Z0) * PPM + TOP + 330)
INK, SOFT, FAINT, PAPER, ACCENT = (.11, .13, .16), (.42, .45, .49), (.74, .76, .78), (.985, .98, .965), (.80, .33, .16)
TINT = {"Herringbone": (.955, .925, .87), "PlayMat": (.87, .93, .905), "HexFloor": (.905, .93, .95), "Terrazzo": (.905, .93, .95)}

sheet = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
c = cairo.Context(sheet)
c.set_source_rgb(*PAPER)
c.paint()


def X(x):
    return LEFT + (x - X0) * PPM


def Y(z):
    return TOP + (Z1 - z) * PPM


def ink(color=INK, width=1.6, dash=()):
    c.set_source_rgb(*color)
    c.set_line_width(width)
    c.set_dash(dash)


def rect(x0, x1, z0, z1, fill=None, stroke=True):
    c.rectangle(X(x0), Y(z1), (x1 - x0) * PPM, (z1 - z0) * PPM)
    if fill:
        c.save()
        c.set_source_rgb(*fill)
        c.fill_preserve() if stroke else c.fill()
        c.restore()
    if stroke:
        c.stroke()


def line(*points):
    c.move_to(X(points[0][0]), Y(points[0][1]))
    for x, z in points[1:]:
        c.line_to(X(x), Y(z))
    c.stroke()


def text(s, px, py, size=20, color=INK, bold=False, align=.5, spacing=0, turn=0, face="Inter"):
    c.save()
    c.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    c.set_source_rgb(*color)
    width = sum(c.text_extents(ch)[4] + spacing for ch in s) - spacing if spacing else c.text_extents(s)[4]
    c.translate(px, py)
    c.rotate(turn)
    x = -width * align
    for part in (s if spacing else [s]):
        c.move_to(x, 0)
        c.show_text(part)
        x += c.text_extents(part)[4] + spacing
    c.restore()


class at:
    """Draw in the local frame of a piece: +x to its right, +z behind it, the front towards -z."""

    def __init__(self, x, z, angle):
        self.x, self.z, self.angle = x, z, angle

    def __enter__(self):
        c.save()
        c.translate(X(self.x), Y(self.z))
        c.rotate(math.radians(self.angle))
        c.scale(PPM, -PPM)
        return self

    def __exit__(self, *_):
        c.restore()


def shape(x0, x1, z0, z1, r=0.0, fill=(1, 1, 1), width=1.5, color=SOFT):
    """A rounded rectangle in the local frame."""
    r = min(r, (x1 - x0) / 2 - 1e-4, (z1 - z0) / 2 - 1e-4)
    c.new_path()
    if r > 0:
        for cx, cz, a in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 1), (x0 + r, z0 + r, 2), (x1 - r, z0 + r, 3)):
            c.arc(cx, cz, r, a * math.pi / 2, (a + 1) * math.pi / 2)
        c.close_path()
    else:
        c.rectangle(x0, z0, x1 - x0, z1 - z0)
    paint(fill, width, color)


def paint(fill, width=1.5, color=SOFT):
    if fill:
        c.set_source_rgb(*fill)
        c.fill_preserve()
    c.set_source_rgb(*color)
    c.set_line_width(width / PPM)
    c.stroke()


def ring(x, z, rx, rz=None, fill=(1, 1, 1), width=1.5, color=SOFT):
    c.save()
    c.translate(x, z)
    c.scale(rx, rz or rx)
    c.new_path()
    c.arc(0, 0, 1, 0, 2 * math.pi)
    c.restore()
    paint(fill, width, color)


def stroke(points, width=1.5, color=SOFT):
    c.move_to(*points[0])
    for p in points[1:]:
        c.line_to(*p)
    paint(None, width, color)


# ---------- Floors ----------

for name, (x0, x1, z0, z1, _, floor, _) in ROOMS.items():
    rect(x0, x1, z0, z1, TINT[floor], False)
    ink(tuple(v * .955 for v in TINT[floor]), 1)
    c.save()
    c.rectangle(X(x0), Y(z1), (x1 - x0) * PPM, (z1 - z0) * PPM)
    c.clip()
    if floor == "Herringbone":
        s = .34
        for i in range(int((x0 - 9) / s) - 1, int((x1 + 9) / s) + 1):
            for j in range(int(z0 / s) - 1, int(z1 / s) + 2):
                x, z = i * s * 2, j * s
                line((x, z), (x + s, z + s), (x + 2 * s, z))
    else:
        s = .6 if floor == "PlayMat" else .3
        for i in range(int(x0 / s) - 1, int(x1 / s) + 2):
            line((i * s, z0), (i * s, z1))
        for j in range(int(z0 / s) - 1, int(z1 / s) + 2):
            line((x0, j * s), (x1, j * s))
    c.restore()
for axis, at_, start, end, thick, holes in WALLS:   # thresholds
    for a, b, y0, _, kind in holes:
        if y0 == 0:
            r = (a, b, at_ - thick / 2, at_ + thick / 2) if axis == "x" else (at_ - thick / 2, at_ + thick / 2, a, b)
            rect(*r, TINT["Herringbone"], False)

# ---------- What stands outside ----------

ink(FAINT, 1.2)
c.save()
c.rectangle(X(-1.95), Y(-5.2), (2.1 + 1.95) * PPM, 1.34 * PPM)
c.clip()
for i in range(40):
    line((-4 + i * .22, -6.6), (-2.5 + i * .22, -5.1))
c.restore()


# ---------- Furniture ----------

def furniture():
    """Reads the layout out of the C# scene builder, so the drawing cannot drift away from the game."""
    source = (ROOT / "Assets/Scruffed/Editor/RoomBuilder.House.cs").read_text()
    boxes = {}
    for row in (ROOT / "Assets/Scruffed/Data/Colliders.txt").read_text().split("\n"):
        if row:
            name, at_, size = row.split("|")
            p, s = [float(v) for v in at_.split()], [float(v) for v in size.split()]
            b = boxes.setdefault(name, [9, -9, 9, -9])
            b[:] = min(b[0], p[0] - s[0] / 2), max(b[1], p[0] + s[0] / 2), min(b[2], p[2] - s[2] / 2), max(b[3], p[2] + s[2] / 2)
    number = r"(-?[\d.]+)f?"
    items = []
    for m in re.finditer(rf'Furnish\("(\w+)", \w+, {number}, {number}, {number}(?:, {number})?\)', source):
        items.append((m[1], float(m[2]), float(m[4]), float(m[5] or 0)))
    for m in re.finditer(rf'Build(Bookshelf|Chair)\(new Vector3\({number}, {number}, {number}\), {number}\)', source):
        items.append((m[1], float(m[2]), float(m[4]), float(m[5])))
    vector = rf"new Vector3\({number}, {number}, {number}\)"
    for m in re.finditer(rf'Model\("(Rug\w*)", \w+, {vector}(?:, {number})?\)(?:\.transform\.localScale = {vector})?', source):
        w, d = {"Rug": (2.6, 2.2), "RugBerber": (3.0, 2.145), "RugAbstract": (2.7, 1.93), "RugRunner": (3.2, .8)}[m[1]]
        items.insert(0, ("Rug", float(m[2]), float(m[4]), float(m[5] or 0), w / 2 * float(m[6] or 1), d / 2 * float(m[8] or 1)))
    table = re.search(rf'Group\("Dining Table", {vector}, {number}\)', source)
    items.append(("DiningTable", float(table[1]), float(table[3]), float(table[4])))
    for name, x, z, angle, *scale in items:
        with at(x, z, angle):
            if name == "Rug":
                w, d = scale
                shape(-w, w, -d, d, .01, (.97, .95, .92))
                shape(-w + .12, w - .12, -d + .12, d - .12, .01, None, 1)
            elif name == "Sectional":
                shape(-1.36, 1.36, -.51, .45, .06)
                shape(-1.36, -.52, -.51, 1.04, .06)
                for q in ((-1.18, -.5), (-.5, .33), (.33, 1.18)):
                    shape(q[0], q[1], -.27, .95 if q[0] < -1 else .43, .05, None)
            elif name == "DiningTable":
                shape(-.85, .85, -.475, .475, .03)
            elif name == "Bookshelf":
                shape(-.8, .8, -.17, .17, 0)
            elif name == "Recliner":
                shape(-.46, .46, -.44, .44, .12)
                shape(-.28, .28, -.2, .46, .07, None)
            elif name == "Bed":
                shape(-.84, .84, -1.02, 1.06, .05)
                shape(-.84, .84, -1.02, .42, .05, None)
                for q in (-.42, .42):
                    shape(q - .34, q + .34, .52, .94, .1, None)
            elif name == "Chair":
                shape(-.21, .21, -.21, .19, .05)
                shape(-.2, .2, .17, .23, .02)
            elif name in ("Stool", "SideTable", "ScratchPost", "UmbrellaStand"):
                ring(0, 0, (boxes[name][1] - boxes[name][0]) / 2)
            elif name == "CatTree":
                shape(-.4, .4, -.35, .35, .04)
                for q in ((-.2, -.14), (.2, .14), (-.24, .16)):
                    ring(*q, .2, None, None)
            elif name in boxes and name not in ("AmericanKitchen", "Kitchen", "Refrigerator", "Island", "Bathtub", "Toilet", "Vanity", "LaundryStack", "DoorLeaf", "DoorLeafSmall", "MedicineCabinet", "Shower", "Wardrobe", "CoatCloset", "ChimneyBreast", "AlcoveNorth", "AlcoveSouth", "WindowUnit"):
                x0, x1, z0, z1 = boxes[name]
                shape(x0, x1, z0, z1, .02)


if "--furnished" in sys.argv:
    furniture()

# ---------- Fixtures ----------

for kind, x, z, w, d, front in FIXTURES:
    with at(x, z, front + 180):
        hw, hd = w / 2, d / 2
        if kind in ("counter", "island"):
            shape(-hw, hw, -hd, hd, .015, (1, 1, 1), 2, INK)
            if kind == "counter":
                shape(-hw, hw, 0, hd, 0, None, 1.2, SOFT)   # wall cabinets
        elif kind == "fridge":
            shape(-hw, hw, -hd, hd, .02, (1, 1, 1), 2, INK)
            stroke([(-hw, -hd), (hw, hd)], 1)
            stroke([(hw, -hd), (-hw, hd)], 1)
        elif kind == "range":
            shape(-hw, hw, -hd, hd, 0, (1, 1, 1), 2, INK)
            for a in (-.19, .19):
                for b in (-.14, .15):
                    ring(a, b, .1, None, None, 1.5, INK)
                    ring(a, b, .04, None, None, 1, INK)
        elif kind == "sink":
            shape(-hw + .03, hw - .03, -hd + .02, hd - .06, .05, (1, 1, 1), 1.6, INK)
            ring(0, 0, .03, None, None, 1, INK)
        elif kind == "tub":
            shape(-hw, hw, -hd, hd, .02, (1, 1, 1), 2, INK)
            shape(-hw + .07, hw - .1, -hd + .07, hd - .07, .28, None, 1.4, INK)
            ring(-hw + .24, 0, .025, None, None, 1.2, INK)
        elif kind == "toilet":
            shape(-hw, hw, hd - .2, hd, .03, (1, 1, 1), 2, INK)
            ring(0, -.07, .18, .25, (1, 1, 1), 2, INK)
            ring(0, -.09, .12, .17, None, 1.2, INK)
        elif kind == "basin":
            shape(-hw, hw, -hd, hd, .02, (1, 1, 1), 2, INK)
            ring(0, -.02, .22, .15, None, 1.5, INK)
            ring(0, .17, .02, None, None, 1.2, INK)
        elif kind == "shower":
            shape(-hw, hw, -hd, hd, 0, (1, 1, 1), 1.4, INK) if front % 180 == 0 else shape(-hd, hd, -hw, hw, 0, (1, 1, 1), 1.4, INK)
            a, b = (hw, hd) if front % 180 == 0 else (hd, hw)
            stroke([(-a, -b), (a, b)], 1, FAINT)
            stroke([(a, -b), (-a, b)], 1, FAINT)
            ring(0, 0, .04, None, (1, 1, 1), 1.4, INK)
            stroke([(-a + .02, -b), (a - .45, -b)], 5, (.45, .62, .72))
        elif kind == "laundry":
            shape(-hw, hw, -hd, hd, .02, (1, 1, 1), 2, INK)
            ring(0, -.03, .21, None, None, 1.5, INK)
        elif kind == "rail":
            stroke([(-hw, .05), (hw, .05)], 2, INK)
            for i in range(int(w / .09)):
                a = -hw + .06 + .09 * i
                stroke([(a, -.16), (a + .02, .24)], 1.2)
for x0, x1, z0, z1 in (CHIMNEY,):
    ink(INK, 2)
    rect(x0, x1, z0, z1, (.86, .66, .56))
    ink(INK, 1.4)
    rect(x0, x0 + .26, 2.12, 3.18, (.25, .22, .21))
    rect(x0 - .3, x0, 1.95, 3.35, (.90, .89, .87))
for z0, z1 in ((.44, 1.7), (3.6, 4.7)):   # shelves in the alcoves
    ink(SOFT, 1.5)
    rect(7.25, 7.6, z0, z1, (1, 1, 1))
    line((7.32, z0), (7.32, z1))

# ---------- Walls ----------

SOLID, LIGHT = (.13, .15, .18), (.13, .15, .18)
for axis, at_, start, end, thick, holes in WALLS:
    cuts, x = [], start
    for a, b, *_ in sorted(holes):
        cuts.append((x, a))
        x = b
    for a, b in cuts + [(x, end)]:
        if b - a > .001:
            rect(*((a, b, at_ - thick / 2, at_ + thick / 2) if axis == "x" else (at_ - thick / 2, at_ + thick / 2, a, b)), SOLID, False)
for x0, x1, z0, z1 in COLUMNS:
    rect(x0, x1, z0, z1, SOLID, False)
rect(-8.18, -7.94, 5.0, 5.34, SOLID, False)

for axis, at_, start, end, thick, holes in WALLS:
    def along(a, b, lo, hi):
        return (a, b, at_ + lo, at_ + hi) if axis == "x" else (at_ + lo, at_ + hi, a, b)
    t = thick / 2
    for a, b, y0, y1, kind in holes:
        if kind in ("steel", "sash", "frosted"):
            ink(INK, 1.6)
            rect(*along(a, b, -t, t), (1, 1, 1))
            for off in (-.035, .035):
                rect(*along(a, b, off - .001, off + .001))
            for i in range(1, max(2, round((b - a) / .62))):
                q = a + (b - a) * i / max(2, round((b - a) / .62))
                rect(*along(q - .012, q + .012, -.035, .035), INK, False)
        elif kind == "glazed":
            ink(INK, 1.6)
            for p, q in ((a, 2.52), (3.88, b)):
                rect(*along(p, q, -.025, .025), (.70, .82, .88))
        elif kind == "flap":
            ink(ACCENT, 3)
            rect(*along(a, b, -.012, .012), ACCENT, False)
        elif kind == "closet" and at_ > 0:   # the cat has taken the doors off the other one
            ink(INK, 1.8)
            m = (a + b) / 2
            rect(*along(a, m + .04, .005, .035), (1, 1, 1))
            rect(*along(m - .04, b, -.035, -.005), (1, 1, 1))
        elif kind in ("arch", "beam"):
            ink(SOFT, 1.6, (9, 6))
            for off in (-t, t):
                line(*(((a, at_ + off), (b, at_ + off)) if axis == "x" else ((at_ + off, a), (at_ + off, b))))
ink(SOFT, 1.6, (9, 6))
for x0, x1, z0, z1, _ in BEAMS[1:]:
    line((x0, z0), (x0, z1))
    line((x1, z0), (x1, z1))
    line((x0, z1), (x1, z1))
    line((x0, z0), (x1, z0))
c.set_dash([])

for name, x, z, width, closed, now in DOORS:
    if name == "Front door":
        ink(INK, 1.6)
        rect(x - width, x, -5.2, -5.0, (1, 1, 1))
        rect(x - width, x, -5.05, -5.0, (.32, .42, .38))
        ink(SOFT, 1.4)
        c.arc(X(x), Y(z), width * PPM, math.pi, 1.5 * math.pi)
        c.stroke()
        ink(INK, 3)
        line((x, z), (x, z + width))
        continue
    swing = now if abs(now % 90) < 1 else round(now / 90) * 90
    a, b = math.radians(closed), math.radians(swing)
    ink(SOFT, 1.4)
    p, q = sorted((a - math.pi / 2, b - math.pi / 2))
    if q - p > math.pi:
        p, q = q, p + 2 * math.pi
    c.new_path()
    c.arc(X(x), Y(z), width * PPM, p, q)
    c.stroke()
    ink(INK, 4.5 if "Study," not in name else 3)
    line((x, z), (x + width * math.sin(b), z + width * math.cos(b)))

# ---------- Words ----------

LABELS = {   # where the label goes, if not in the middle
    "Living room": (5.1, 2.75), "Kitchen and dining": (4.9, -2.35), "Study": (-1.62, 2.75), "Primary bedroom": (-5.2, 2.75), "Cat room": (-3.8, -3.35),
    "Gallery": (1.05, -2.1), "Hall": (-3.65, -.42), "Primary bath": (-6.55, -3.62), "Hall bath": (-.72, -2.4), "Laundry": (-.72, -4.3), "Dressing": (-6.62, -.36)}
if "--furnished" in sys.argv:   # find a quiet spot between the furniture
    LABELS.update({"Living room": (1.5, 1.98), "Kitchen and dining": (3.62, -2.3), "Study": (-1.3, 1.52), "Primary bedroom": (-5.55, 4.6), "Cat room": (-4.72, -3.25)})
for name, (x0, x1, z0, z1, *_) in ROOMS.items():
    lx, lz = LABELS.get(name, ((x0 + x1) / 2, (z0 + z1) / 2))
    small = (x1 - x0) * (z1 - z0) < 8
    size = 15 if small else 23
    px, py = X(lx), Y(lz)
    words = {"Kitchen and dining": "KITCHEN & DINING", "Laundry": "LAUNDRY", "Primary bath": "BATH", "Hall bath": "BATH"}.get(name, name.upper())
    text(words, px, py, size, INK, True, spacing=1.2)
    if name in ("Laundry", "Dressing"):
        continue
    text(f"{feet(x1 - x0)} × {feet(z1 - z0)}", px, py + size * 1.15, size * .82, INK)
    if not small:
        text(f"{x1 - x0:.1f} × {z1 - z0:.1f} m", px, py + size * 2.15, size * .74, SOFT)
for s, x, z in (("LIGHT COURT", -4.0, -6.25), ("ELEVATOR LANDING", .1, -5.95), ("FIRE", 8.42, -.72), ("ESCAPE", 8.42, -.92)):
    text(s, X(x), Y(z), 16 if x < 8 else 13, SOFT, True, spacing=2.5 if x < 8 else 1)
text("S T R E E T", X(-.1), Y(5.34) - 28, 16, SOFT, True, spacing=5)
text("A V E N U E", X(7.94) + 128, Y(2.7), 16, SOFT, True, spacing=5, turn=math.pi / 2)
ink(SOFT, 1.3, (5, 4))
rect(7.96, 8.86, -2.25, .55)
for i in range(1, 7):
    line((7.96, -2.25 + .4 * i), (8.86, -2.25 + .4 * i)) if i > 4 or i < 2 else None
c.set_dash([])


def dimension(points, at_, axis):
    """A string of dimensions with a tick at every point."""
    ink(SOFT, 1.3)
    if axis == "x":
        line((points[0], at_), (points[-1], at_))
    else:
        line((at_, points[0]), (at_, points[-1]))
    for p in points:
        x, y = (X(p), Y(at_)) if axis == "x" else (X(at_), Y(p))
        c.move_to(x - 7, y + 7)
        c.line_to(x + 7, y - 7)
        c.stroke()
    for p, q in zip(points, points[1:]):
        if q - p < .5:
            continue
        label = f"{feet(q - p)}"
        if axis == "x":
            text(label, X((p + q) / 2), Y(at_) - 9, 16, SOFT)
        else:
            text(label, X(at_) - 9, Y((p + q) / 2), 16, SOFT, turn=-math.pi / 2)


dimension([-8.18, -3.28, -.06, 7.94], 6.05, "x")
dimension([-8.18, 7.94], 6.42, "x")
dimension([-4.74, -1.13, .24, 5.34], -8.62, "z")
dimension([-6.54, 5.34], -9.0, "z")

total = sum((r[1] - r[0]) * (r[3] - r[2]) for r in ROOMS.values())
text("SCRUFFED", LEFT, 88, 46, INK, True, 0, spacing=5)
text("Apartment 7C, New York. A prewar classic seven, opened up for modern living.", LEFT, 126, 22, SOFT, False, 0)
text("Daire 7C, New York. Savaş öncesi bir “classic seven”, modern yaşam için açılmış hali.", LEFT, 156, 18, SOFT, False, 0)
base = H - 96
for i, (color, word) in enumerate(((SOLID, "Wall / Duvar"), ((.70, .82, .88), "Glass / Cam"), (ACCENT, "Cat flap / Kedi kapısı"))):
    x = LEFT + 235 * i
    c.set_source_rgb(*color)
    c.rectangle(x, base - 13, 28, 14)
    c.fill()
    text(word, x + 38, base, 17, SOFT, False, 0)
ink(SOFT, 1.5, (9, 6))
c.move_to(LEFT + 735, base - 6)
c.line_to(LEFT + 775, base - 6)
c.stroke()
c.set_dash([])
text("Beam above / Üstte kiriş", LEFT + 787, base, 17, SOFT, False, 0)
text(f"{total:.0f} m²  ·  {total / FOOT ** 2:,.0f} sq ft inside the walls", LEFT, base + 40, 17, SOFT, False, 0)
# Scale bars
x = X(X1) - 5 * PPM
for i in range(5):
    c.set_source_rgb(*(INK if i % 2 == 0 else (1, 1, 1)))
    c.rectangle(x + i * PPM, base - 10, PPM, 8)
    c.fill()
ink(INK, 1.2)
c.rectangle(x, base - 10, 5 * PPM, 8)
c.stroke()
for i in range(0, 6):
    text(f"{i}" + (" m" if i == 5 else ""), x + i * PPM, base - 18, 14, SOFT)
for i in range(4):
    c.set_source_rgb(*(INK if i % 2 == 0 else (1, 1, 1)))
    c.rectangle(x + i * 4 * FOOT * PPM, base + 6, 4 * FOOT * PPM, 8)
    c.fill()
ink(INK, 1.2)
c.rectangle(x, base + 6, 16 * FOOT * PPM, 8)
c.stroke()
for i in range(5):
    text(f"{i * 4}" + (" ft" if i == 4 else ""), x + i * 4 * FOOT * PPM, base + 32, 14, SOFT)

out = ROOT / "docs/floor-plan-drawing.png"
sheet.write_to_png(str(out))
print(out.relative_to(ROOT), W, "x", H)
