"""The floor plan. The models, the collision boxes, the drawing and the checks all read it from here.

The layout is a prewar New York "classic seven" after a modern renovation. The bones are the ones real plans share:
a gallery behind the front door, living rooms on the street, a separate bedroom hall, bathrooms back to back on
shared pipes, a closet for every bedroom and quiet rooms on the court. The renovation then did what most of them do:
it moved the kitchen into the old dining room, opened it to the living room and put steel and glass in front of the study.

Seen from above, x runs right and z runs up. Everything is in metres.

    z  5.0 +-----------+---------+---------------------+   street
           |  primary  |  study  :  living room        |
           |  bedroom  |         :                     |
       0.3 +--  ---  --+--  -----+-   -+----        ---+
           | dressing |  hall          |               |
      -1.1 +--  ------+-----  -----  --+  g            |   avenue
           | bath     | cat   | bath   |  a   kitchen  |
           |          | room  +--------+  l   and      |
      -4.4 +----------+       | laundry   l   dining   |
                court +-------+--------+- door -+      |
      -6.2                                      +------+
         x -7.9     -5.8    -2.0       0       2.2    7.6
"""
FOOT = 0.3048
HEIGHT = 3.0   # rooms
LOW = 2.6      # ducts and wiring hide above the hall, the closets and the bathrooms

# Clear floor of each room: x from, x to, z from, z to, ceiling, floor, is it a habitable room
ROOMS = {
    "Living room": (0.0, 7.6, .30, 5.0, HEIGHT, "Herringbone", True),
    "Kitchen and dining": (2.22, 7.6, -6.2, .18, HEIGHT, "Herringbone", True),
    "Study": (-3.22, -.12, .30, 5.0, HEIGHT, "Herringbone", True),
    "Primary bedroom": (-7.94, -3.34, .30, 5.0, HEIGHT, "Herringbone", True),
    "Cat room": (-5.8, -2.1, -5.2, -1.19, HEIGHT, "PlayMat", True),
    "Gallery": (0.0, 2.1, -5.0, .18, LOW, "Herringbone", False),
    "Hall": (-5.8, -.12, -1.07, .18, LOW, "Herringbone", False),
    "Dressing": (-7.94, -5.92, -1.07, .18, LOW, "Herringbone", False),
    "Primary bath": (-7.94, -5.92, -4.4, -1.19, LOW, "Terrazzo", False),
    "Hall bath": (-1.95, -.12, -3.70, -1.19, LOW, "HexFloor", False),
    "Laundry": (-1.95, -.12, -5.0, -3.82, LOW, "HexFloor", False),
}

SILL, HEAD = .72, 2.5   # every street window lines up on the facade
DOOR = 2.08

# Axis the wall runs along, its centre line, from, to, thickness, openings as (from, to, bottom, top, kind)
WALLS = [
    # Outside walls, 34 cm of masonry
    ("x", 5.17, -8.18, 7.94, .34, [(-7.35, -5.95, SILL, HEAD, "steel"), (-5.33, -3.93, SILL, HEAD, "steel"), (-2.52, -.82, SILL, HEAD, "steel"),
                                  (.2, 2.0, SILL, HEAD, "steel"), (3.7, 6.3, SILL, HEAD, "steel")]),
    ("z", 7.77, -6.54, 5.0, .34, [(-5.45, -4.25, 1.08, HEAD, "steel"), (-1.95, .05, .45, HEAD, "steel")]),
    ("x", -6.37, 2.1, 7.6, .34, []),
    ("z", -8.06, -4.74, 5.0, .24, []),
    ("x", -4.57, -8.18, -5.92, .34, [(-6.78, -6.08, 1.25, 2.3, "frosted")]),
    ("x", -5.37, -5.92, -1.95, .34, [(-4.8, -3.1, .75, 2.4, "sash")]),
    ("x", -5.10, -1.95, 2.1, .20, []),
    # Between the street rooms and the middle of the house
    ("x", .24, -7.94, 7.6, .12, [(-7.15, -6.25, 0, DOOR, "arch"), (-5.55, -4.69, 0, DOOR, "door"), (-2.95, -2.09, 0, DOOR, "door"),
                                 (.4, 1.8, 0, 2.42, "arch"), (2.55, 7.2, 0, 2.62, "beam")]),
    ("x", -1.13, -7.94, 0.0, .12, [(-6.95, -6.19, 0, DOOR, "door"), (-3.15, -2.29, 0, DOOR, "door"), (-1.18, -.42, 0, DOOR, "door")]),
    # Cross walls
    ("z", -5.86, -5.2, -1.19, .12, [(-2.42, -1.96, 0, .48, "flap")]),
    ("z", -5.86, -1.07, .18, .12, []),
    ("z", -3.28, .30, 5.0, .12, [(1.35, 1.81, 0, .48, "flap")]),
    ("z", -.06, .30, 5.0, .12, [(2.0, 4.4, 0, HEAD, "glazed")]),
    ("z", -2.025, -5.2, -1.19, .15, [(-4.96, -4.54, 0, .48, "flap")]),
    ("z", -.06, -5.0, -1.19, .12, [(-4.85, -4.09, 0, DOOR, "door")]),
    ("z", -.06, -1.07, .18, .12, [(-1.07, .18, 0, 2.42, "arch")]),
    ("z", 2.16, -6.2, .18, .12, [(-2.75, -1.45, 0, 2.42, "arch")]),
    ("x", -3.76, -1.95, -.12, .12, []),
    # Closets
    ("x", .95, -1.82, -.12, .10, [(-1.62, -.22, 0, 2.3, "closet")]),
    ("z", -1.77, .30, .90, .10, []),
    ("x", -1.85, -5.8, -4.2, .10, [(-5.7, -4.35, 0, 2.2, "closet")]),
    ("z", -4.25, -1.80, -1.19, .10, []),
]

# Steel columns wrapped in plaster, and the beams that rest on them: x from, x to, z from, z to (and how far they hang down)
COLUMNS = [(7.2, 7.6, .04, .44), (2.2, 2.55, .04, .44), (7.3, 7.6, 4.7, 5.0), (-.24, .15, 4.72, 5.0), (-3.48, -3.08, 4.72, 5.0), (-7.94, -7.64, 4.7, 5.0)]
BEAMS = [(2.55, 7.2, .04, .44, 2.62), (2.2, 2.55, .44, 5.0, 2.76), (2.22, 7.6, -6.2, -5.82, 2.44)]
CHIMNEY = (7.2, 7.6, 1.7, 3.6)

# Doors: hinge x, hinge z, width, where the leaf points when closed, where it points now (degrees, 0 is +z, 90 is +x)
DOORS = [
    ("Front door", 1.53, -5.0, .96, 270, 270),
    ("Primary bedroom", -4.69, .30, .86, 270, 18),
    ("Study", -2.95, .30, .86, 90, 0),
    ("Cat room", -2.29, -1.19, .86, 270, 180),
    ("Primary bath", -6.19, -1.19, .76, 270, 180),
    ("Hall bath", -.42, -1.19, .76, 270, 180),
    ("Laundry", -.12, -4.85, .76, 0, 270),
    ("Study, left", -.06, 2.52, .68, 0, 90),
    ("Study, right", -.06, 3.88, .68, 180, 90),
]

# Pipes, tubs and appliances that belong to the building: kind, centre x, centre z, width, depth, where the front points
FIXTURES = [
    ("counter", 5.39, -5.88, 4.34, .66, 0), ("fridge", 2.72, -5.84, .90, .72, 0), ("range", 5.43, -5.88, .76, .66, 0),
    ("sink", 4.21, -5.90, .78, .46, 0), ("island", 4.90, -3.925, 2.3, .95, 0),
    ("tub", -1.035, -3.28, 1.76, .80, 0), ("toilet", -1.59, -2.48, .40, .68, 90), ("basin", -1.72, -1.62, .82, .47, 90),
    ("shower", -7.465, -3.80, .95, 1.20, 90), ("toilet", -6.28, -2.86, .40, .68, 270), ("basin", -7.71, -2.15, .82, .47, 90),
    ("laundry", -1.63, -4.15, .66, .62, 90),
    ("rail", -7.66, -.445, 1.20, .56, 90), ("rail", -.92, .60, 1.55, .5, 0),
]


def outside(wall):
    """Outside walls are the ones thicker than a partition."""
    return wall[4] > .19


def feet(metres):
    inches = round(metres / FOOT * 12)
    return f"{inches // 12}'{inches % 12}\""


def windows(room):
    """The windows of a room as (width, height, kind)."""
    x0, x1, z0, z1 = ROOMS[room][:4]
    found = []
    for axis, at, _, _, thick, holes in WALLS:
        along, across = ((x0, x1), (z0, z1)) if axis == "x" else ((z0, z1), (x0, x1))
        if min(abs(at - thick / 2 - across[1]), abs(at + thick / 2 - across[0])) > .02:
            continue
        found += [(b - a, y1 - y0, kind) for a, b, y0, y1, kind in holes if kind in ("steel", "sash", "frosted") and along[0] <= a and b <= along[1]]
    return found
