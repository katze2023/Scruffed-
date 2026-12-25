"""Models the room, furniture and props with Blender and exports them to Assets/Scruffed/Models.

Run with the bpy package (pip install bpy numpy): python tools/art/make_models.py
All coordinates below are Unity's: x right, y up, z forward, in metres. Every model stands on y = 0.
"""
import math
import random
from pathlib import Path

import bpy   # has to come before bmesh and mathutils
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector, noise

OUT = Path(__file__).resolve().parents[2] / "Assets/Scruffed/Models"
# How many metres one copy of the texture covers.
TILE = {"FloorOak": 2.1, "Walnut": 0.9, "Oak": 0.9, "Sofa": 0.22, "Cushion": 0.16, "Curtain": 0.3, "Wall": 1.6,
        "Ceiling": 1.6, "Quartz": 1.4, "Tiles": 0.6, "Cardboard": 0.4}
rnd = random.Random(5)


class Model:
    def __init__(self, name):
        self.name, self.bm, self.mats = name, bmesh.new(), []
        self.bm.loops.layers.uv.new("UVMap")
        self.keep = self.bm.faces.layers.int.new("facing")   # 1: flat picture, 2: two-sided sheet, 0: solid
        self.uv = self.bm.loops.layers.uv.active

    def slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def finish(self, faces, mat, smooth=True, uv="box", grain=0, matrix=None):
        faces = [f for f in faces if f.is_valid]
        if uv == "box":
            scale = 1 / TILE.get(mat, 1.0)
            ou, ov = rnd.random(), rnd.random()
            for f in faces:
                f.normal_update()
                a = max(range(3), key=lambda i: abs(f.normal[i]))
                rest = [i for i in range(3) if i != a]
                # U runs along the grain whenever the grain lies in the plane of the face.
                u, v = (grain, rest[0] if rest[1] == grain else rest[1]) if grain in rest else rest
                for loop in f.loops:
                    p = loop.vert.co
                    loop[self.uv].uv = (p[u] * scale + ou, p[v] * scale + ov)
        i = self.slot(mat)
        for f in faces:
            f.material_index, f.smooth = i, smooth
        if matrix is not None:
            bmesh.ops.transform(self.bm, matrix=matrix, verts=list({v for f in faces for v in f.verts}))
        return faces

    def box(self, center, size, mat, bevel=0.004, segments=2, grain=0, matrix=None, uv="box"):
        """A box with rounded edges."""
        before = set(self.bm.faces)
        v = bmesh.ops.create_cube(self.bm, size=1)["verts"]
        for p in v:
            p.co = Vector(center) + Vector(p.co[i] * size[i] for i in range(3))
        if bevel > 0:
            bmesh.ops.bevel(self.bm, geom=list({e for p in v for e in p.link_edges}), offset=min(bevel, min(size) * 0.49),
                            segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True)
        return self.finish([f for f in self.bm.faces if f not in before], mat, True, uv, grain, matrix)

    def cushion(self, center, size, mat, puff=0.03, corner=0.05, wrinkle=0.004, matrix=None, cuts=14):
        """Soft, bulging upholstery."""
        before = set(self.bm.faces)
        bmesh.ops.create_cube(self.bm, size=1)
        new = [f for f in self.bm.faces if f not in before]
        bmesh.ops.subdivide_edges(self.bm, edges=list({e for f in new for e in f.edges}), cuts=cuts, use_grid_fill=True)
        new = [f for f in self.bm.faces if f not in before]
        h, seed = Vector(size) / 2, Vector((rnd.random() * 50, 0, 0))
        for v in {v for f in new for v in f.verts}:
            q = v.co * 2
            p = Vector(q[i] * h[i] for i in range(3))
            core = Vector(max(-h[i] + corner, min(h[i] - corner, p[i])) for i in range(3))
            d = p - core
            if d.length > 1e-6:
                p = core + d.normalized() * corner
            for i in range(3):
                j, k = (i + 1) % 3, (i + 2) % 3
                p[i] += q[i] * abs(q[i]) * puff * (1 - q[j] ** 2) * (1 - q[k] ** 2) * (1.0 if h[i] == min(h) else 0.35)
            n = noise.noise_vector(p * 9 + seed) * wrinkle + noise.noise_vector(p * 28 + seed) * wrinkle * 0.4
            v.co = Vector(center) + p + n
        return self.finish(new, mat, matrix=matrix)

    def lathe(self, profile, mat, center=(0, 0, 0), steps=48, matrix=None, uv=(1.0, 1.0)):
        """Spins a closed (radius, height) outline around the Y axis."""
        rings, faces = [], []
        for r, y in profile:
            if r < 1e-6:
                rings.append([self.bm.verts.new((center[0], center[1] + y, center[2]))])
            else:
                rings.append([self.bm.verts.new((center[0] + r * math.sin(a), center[1] + y, center[2] + r * math.cos(a)))
                              for a in (2 * math.pi * i / steps for i in range(steps))])
        lengths = np.cumsum([0] + [math.dist(profile[i], profile[i + 1]) for i in range(len(profile) - 1)])
        lengths = lengths / max(lengths[-1], 1e-6)
        for k in range(len(rings) - 1):
            a, b = rings[k], rings[k + 1]
            for i in range(steps):
                j = (i + 1) % steps
                loop = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
                loop = [v for n, v in enumerate(loop) if v not in loop[:n]]
                if len(loop) < 3:
                    continue
                f = self.bm.faces.new(loop)
                for l in f.loops:
                    u = (i + (1 if l.vert in (a[j % len(a)], b[j % len(b)]) and l.vert not in (a[i % len(a)], b[i % len(b)]) else 0)) / steps
                    l[self.uv].uv = (u * uv[0], (lengths[k] if l.vert in a else lengths[k + 1]) * uv[1])
                faces.append(f)
        return self.finish(faces, mat, uv=None, matrix=matrix)

    def tube(self, points, radius, mat, steps=12, matrix=None):
        """A round bar that follows a list of points. The radius can be a number or a list."""
        pts = [Vector(p) for p in points]
        rad = radius if isinstance(radius, (list, tuple)) else [radius] * len(pts)
        rings, faces, side = [], [], None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = (Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))) if side is None else side
            side = (side - t * side.dot(t)).normalized()
            other = t.cross(side)
            rings.append([self.bm.verts.new(p + (side * math.cos(a) + other * math.sin(a)) * rad[i])
                          for a in (2 * math.pi * s / steps for s in range(steps))])
        for a, b in zip(rings, rings[1:]):
            faces += [self.bm.faces.new((a[s], a[(s + 1) % steps], b[(s + 1) % steps], b[s])) for s in range(steps)]
        faces += [self.bm.faces.new(rings[0]), self.bm.faces.new(rings[-1])]
        return self.finish(faces, mat, matrix=matrix)

    def picture(self, center, w, h, mat, normal="-z", offset=0.0):
        """A flat rectangle showing a whole texture the right way up, seen from the given side."""
        x, y, z = center
        if normal == "-z":
            c = [(x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z)]
        else:
            c = [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)]
        f = self.bm.faces.new([self.bm.verts.new(p) for p in c])
        for l, t in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            l[self.uv].uv = t
        f[self.keep] = 1
        return self.finish([f], mat, False, None)

    def two_sided(self, faces):
        """Adds a mirrored copy of a thin sheet so that it shows from both sides."""
        back = [self.bm.faces.new([self.bm.verts.new(v.co) for v in reversed(f.verts)]) for f in faces]
        for f in faces + back:
            f[self.keep] = 2
        bmesh.ops.remove_doubles(self.bm, verts=list({v for f in back for v in f.verts}), dist=1e-6)
        return faces + [f for f in back if f.is_valid]

    def export(self):
        bm, keep = self.bm, self.keep
        solid = [f for f in bm.faces if not f[keep]]
        bmesh.ops.recalc_face_normals(bm, faces=solid)
        # Unity mirrors X on import, so Unity (x, y, z) is Blender (-x, -z, y). That mirrors the mesh: flip the winding to match.
        for v in bm.verts:
            v.co = Vector((-v.co.x, -v.co.z, v.co.y))
        bmesh.ops.reverse_faces(bm, faces=solid)
        flat = [f for f in bm.faces if f[keep] == 1]
        for f in flat:
            f.normal_update()
            want = Vector((0, 1, 0)) if abs(f.normal.y) > 0.5 else Vector((0, 0, 1))   # -z and +y in Unity
            if f.normal.dot(want) < 0:
                bmesh.ops.reverse_faces(bm, faces=[f])
        mesh = bpy.data.meshes.new(self.name)
        bm.to_mesh(mesh)
        for m in self.mats:
            mesh.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        mesh.set_sharp_from_angle(angle=math.radians(38))
        ob = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        for o in bpy.context.scene.objects:
            o.select_set(o == ob)
        bpy.ops.export_scene.fbx(filepath=str(OUT / f"{self.name}.fbx"), use_selection=True, object_types={"MESH"},
                                 apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
                                 mesh_smooth_type="FACE", use_mesh_modifiers=False, bake_anim=False, use_tspace=False)
        print(f"{self.name}: {len(mesh.polygons)} faces")
        bpy.data.objects.remove(ob)
        bm.free()


def rot(x=0, y=0, z=0, at=(0, 0, 0)):
    m = Euler([math.radians(a) for a in (x, y, z)]).to_matrix().to_4x4()
    return Matrix.Translation(at) @ m


# ---------- Room ----------

def room():
    m, panes = Model("Room"), Model("WindowPanes")   # the glass is separate so that it does not block sunlight
    m.box((0, -0.05, 0), (9.2, 0.1, 7.2), "FloorOak", 0)
    m.box((0, 2.85, 0), (9.4, 0.1, 7.4), "Ceiling", 0)

    def wall(center, size):
        m.box(center, size, "Wall", 0)

    # Back wall with a window between the bookshelf and the kitchen: x -1.55..0.05, y 0.95..2.25
    wall((-3.025, 1.4, 3.6), (2.95, 2.8, 0.2))
    wall((2.275, 1.4, 3.6), (4.45, 2.8, 0.2))
    wall((-0.75, 0.475, 3.6), (1.6, 0.95, 0.2))
    wall((-0.75, 2.525, 3.6), (1.6, 0.55, 0.2))
    # Right wall with a balcony door: z -1.3..1.1, y 0..2.3
    wall((4.6, 1.4, -2.4), (0.2, 2.8, 2.2))
    wall((4.6, 1.4, 2.3), (0.2, 2.8, 2.4))
    wall((4.6, 2.55, -0.1), (0.2, 0.5, 2.4))
    wall((-4.6, 1.4, 0), (0.2, 2.8, 7.0))
    wall((0, 1.4, -3.6), (9.0, 2.8, 0.2))

    def frame(at, w, h, turn, count):
        """A white wooden frame with glass, centred on the bottom of the opening."""
        t = rot(y=turn, at=at)
        for x in (-w / 2 + 0.035, w / 2 - 0.035):
            m.box((x, h / 2, 0), (0.07, h, 0.09), "WhitePaint", 0.006, matrix=t)
        for y in (0.035, h - 0.035):
            m.box((0, y, 0), (w - 0.14, 0.07, 0.09), "WhitePaint", 0.006, matrix=t)
        inner = (w - 0.14) / count
        for i in range(count):
            x = -w / 2 + 0.07 + inner * (i + 0.5)
            for sx in (-1, 1):
                m.box((x + sx * (inner / 2 - 0.03), h / 2, 0.01), (0.06, h - 0.14, 0.06), "WhitePaint", 0.006, matrix=t)
            for y in (0.1, h - 0.1):
                m.box((x, y, 0.01), (inner - 0.12, 0.06, 0.06), "WhitePaint", 0.006, matrix=t)
            panes.box((x, h / 2, 0.01), (inner - 0.12, h - 0.26, 0.012), "WindowGlass", 0, matrix=t)
        m.box((0.035, h * 0.47, -0.05), (0.022, 0.12, 0.02), "Steel", 0.005, matrix=t)

    frame((-0.75, 0.95, 3.58), 1.6, 1.3, 0, 2)
    frame((4.58, 0, -0.1), 2.4, 2.3, 90, 2)
    m.box((-0.75, 0.935, 3.44), (1.76, 0.03, 0.2), "WhitePaint", 0.008)

    # Skirting boards and ceiling trim, skipping the balcony door
    for y, s, d in ((0.055, 0.11, 0.018), (2.765, 0.07, 0.05)):
        m.box((0, y, 3.5 - d / 2), (9, s, d), "WhitePaint", 0.005)
        m.box((0, y, -3.5 + d / 2), (9, s, d), "WhitePaint", 0.005)
        m.box((-4.5 + d / 2, y, 0), (d, s, 7), "WhitePaint", 0.005)
        for z0, z1 in ((-3.5, -1.3), (1.1, 3.5)) if y < 1 else ((-3.5, 3.5),):
            m.box((4.5 - d / 2, y, (z0 + z1) / 2), (d, s, z1 - z0), "WhitePaint", 0.005)

    # Front door on the wall behind the starting camera
    m.box((-1.6, 1.03, -3.485), (0.9, 2.06, 0.04), "WhitePaint", 0.004)
    for y, h in ((0.52, 0.72), (1.48, 0.9)):
        m.box((-1.6, y, -3.462), (0.62, h, 0.02), "WhitePaint", 0.009, 3)
    for x in (-2.1, -1.1):
        m.box((x, 1.06, -3.48), (0.1, 2.12, 0.05), "WhitePaint", 0.006)
    m.box((-1.6, 2.13, -3.48), (1.1, 0.1, 0.05), "WhitePaint", 0.006)
    m.tube([(-1.98, 1.02, -3.465), (-1.98, 1.02, -3.41), (-1.96, 1.02, -3.4), (-1.86, 1.02, -3.4)], 0.009, "Steel")

    # Splashback tiles and power sockets
    m.box((2.4, 1.24, 3.494), (3.7, 0.68, 0.014), "Tiles", 0.002)
    for x in (0.95, 3.85):
        m.box((x, 1.12, 3.484), (0.08, 0.08, 0.012), "WhitePlastic", 0.004)
    m.box((-4.495, 0.3, -1.6), (0.012, 0.08, 0.08), "WhitePlastic", 0.004)
    m.export()
    panes.export()


def curtain():
    """One drawn curtain, 0.5 m wide and 2.4 m tall, hanging in folds."""
    m = Model("Curtain")
    nx, ny = 90, 26
    rows = []
    for j in range(ny + 1):
        t = j / ny
        row = []
        for i in range(nx + 1):
            s = i / nx
            x = (s - 0.5) * (0.42 + 0.10 * (1 - t)) + 0.012 * noise.noise(Vector((s * 5, t * 2, 3)))
            z = (0.022 + 0.026 * (1 - t)) * math.sin(s * 2 * math.pi * 6.5 + 1.1 * noise.noise(Vector((s * 3, t * 1.3, 0))) * (1 - t))
            row.append(m.bm.verts.new((x, 2.4 * t, z)))
        rows.append(row)
    faces = []
    for a, b in zip(rows, rows[1:]):
        for i in range(nx):
            f = m.bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
            faces.append(f)
    faces = m.two_sided(faces)
    m.finish(faces, "Curtain", True, None)
    for f in faces:
        for l in f.loops:
            l[m.uv].uv = (l.vert.co.x * 2.6 / TILE["Curtain"], l.vert.co.y / TILE["Curtain"])
    m.export()


def rail():
    m = Model("CurtainRail")
    m.tube([(-1.3, 0, 0), (1.3, 0, 0)], 0.012, "BlackMetal")
    for s in (-1, 1):
        m.lathe([(0, -0.03), (0.018, -0.024), (0.026, 0), (0.018, 0.024), (0, 0.03)], "BlackMetal", (s * 1.31, 0, 0), 20)
        m.box((s * 1.05, 0, 0.05), (0.014, 0.014, 0.1), "BlackMetal", 0.003)
    m.export()


def rug():
    m = Model("Rug")
    m.box((0, 0.006, 0), (2.6, 0.012, 2.2), "RugEdge", 0.004)
    m.picture((0, 0.0125, 0), 2.59, 2.19, "Rug", "+y")
    for s in (-1, 1):
        for i in range(150):
            z = -1.09 + 2.18 * i / 149
            x = s * 1.3
            m.tube([(x, 0.006, z), (x + s * 0.03, 0.005, z + rnd.uniform(-0.004, 0.004)), (x + s * rnd.uniform(0.05, 0.065), 0.003, z + rnd.uniform(-0.01, 0.01))],
                   [0.0028, 0.0024, 0.0015], "Fringe", 4)
    m.export()


# ---------- Furniture ----------

def sofa():
    """Faces +z. The seat, back and arms match the box colliders in RoomBuilder."""
    m = Model("Sofa")
    m.box((0, 0.2, 0), (2.1, 0.17, 0.85), "Sofa", 0.03, 4)
    for s in (-1, 1):
        m.cushion((s * 0.44, 0.35, 0.05), (0.875, 0.16, 0.73), "Sofa", 0.018, 0.045)
        m.cushion((s * 0.44, 0.62, -0.25), (0.86, 0.44, 0.19), "Sofa", 0.045, 0.07, 0.006, matrix=rot(x=0))
        m.cushion((s * 0.97, 0.38, 0.0), (0.17, 0.42, 0.85), "Sofa", 0.008, 0.05, 0.003)
        for z in (-0.34, 0.34):
            m.lathe([(0, 0), (0.013, 0), (0.024, 0.12), (0, 0.12)], "Walnut", (s * 0.93, 0, z), 20)
    m.cushion((0, 0.5, -0.36), (2.06, 0.62, 0.13), "Sofa", 0.01, 0.05, 0.003)
    m.cushion((0, 0, 0), (0.42, 0.42, 0.14), "Cushion", 0.045, 0.03, 0.006, matrix=rot(-18, -14, 6, (-0.66, 0.63, -0.05)))
    m.cushion((0, 0, 0), (0.40, 0.40, 0.13), "CushionDark", 0.045, 0.03, 0.006, matrix=rot(-20, 16, -8, (0.68, 0.62, -0.05)))
    m.export()


def dining_table():
    m = Model("DiningTable")
    for i in range(5):
        m.box((0, 0.7, -0.38 + 0.19 * i), (1.7, 0.05, 0.1895), "Walnut", 0.004, 2)
    for z in (-0.37, 0.37):
        m.box((0, 0.63, z), (1.46, 0.085, 0.022), "Walnut", 0.003)
    for x in (-0.75, 0.75):
        m.box((x, 0.63, 0), (0.022, 0.085, 0.72), "Walnut", 0.003, grain=2)
    for x in (-0.77, 0.77):
        for z in (-0.4, 0.4):
            m.lathe([(0, 0), (0.021, 0), (0.023, 0.01), (0.036, 0.55), (0.036, 0.675), (0, 0.675)], "Walnut", (x, 0, z), 28, uv=(0.3, 0.8))
    m.export()


def chair():
    """The backrest is on the +z side."""
    m = Model("Chair")
    m.box((0, 0.453, 0), (0.42, 0.026, 0.42), "Oak", 0.012, 4)
    m.cushion((0, 0.473, 0), (0.39, 0.03, 0.39), "Cushion", 0.008, 0.014, 0.0015)
    for x in (-0.18, 0.18):
        m.tube([(x * 1.02, 0, -0.185), (x, 0.44, -0.17)], [0.012, 0.018], "Oak", 16)
        m.tube([(x * 1.02, 0, 0.21), (x, 0.44, 0.18), (x, 0.7, 0.19), (x * 0.98, 0.95, 0.215)], [0.012, 0.018, 0.016, 0.012], "Oak", 16)
        m.tube([(x, 0.2, -0.178), (x, 0.2, 0.196)], 0.009, "Oak", 12)
    m.tube([(-0.18, 0.24, 0.0), (0.18, 0.24, 0.0)], 0.009, "Oak", 12)
    for y, h, z in ((0.9, 0.085, 0.208), (0.76, 0.05, 0.194), (0.64, 0.05, 0.187)):
        faces = m.box((0, y, z), (0.36, h, 0.014), "Oak", 0.005, 2)
        bmesh.ops.subdivide_edges(m.bm, edges=[e for e in {e for f in faces if f.is_valid for e in f.edges} if abs(e.verts[0].co.x - e.verts[1].co.x) > 0.3], cuts=10)
        near = [v for v in m.bm.verts if abs(v.co.y - y) <= h / 2 + 1e-4 and abs(v.co.z - z) < 0.0075 and abs(v.co.x) < 0.181]
        for v in near:
            v.co.z += 0.022 * (1 - (v.co.x / 0.18) ** 2)
    m.export()


def coffee_table():
    m = Model("CoffeeTable")
    m.box((0, 0.45, 0), (0.6, 0.04, 1.1), "Oak", 0.014, 4, grain=2)
    m.box((0, 0.17, 0), (0.46, 0.018, 0.92), "Oak", 0.005, 2, grain=2)
    for x in (-0.24, 0.24):
        for z in (-0.47, 0.47):
            m.tube([(x * 1.08, 0, z * 1.03), (x, 0.43, z)], [0.012, 0.02], "Oak", 20)
    # Magazines on the lower shelf
    for i, (c, a) in enumerate((("BookNavy", 6), ("Paper", -9), ("BookRed", 14))):
        m.box((0, 0, 0), (0.21, 0.006, 0.28), c, 0.001, 1, matrix=rot(y=a, at=(0.02 * i, 0.183 + 0.0062 * i, 0.1)))
    m.export()


def kitchen():
    """Origin on the floor at the middle of the cabinet. The front faces -z."""
    m = Model("Kitchen")
    m.box((0, 0.485, 0.01), (3.58, 0.75, 0.56), "Cabinet", 0.002)
    m.box((0, 0.055, 0.03), (3.5, 0.11, 0.5), "BlackPlastic", 0.002)
    m.box((0, 0.88, -0.02), (3.7, 0.04, 0.64), "Quartz", 0.005, 3)
    w = 3.56 / 6
    for i in range(6):
        x = -1.78 + w * (i + 0.5)
        drawers = i in (1, 4)
        for y, h in (((0.745, 0.21), (0.505, 0.25), (0.245, 0.25)) if drawers else ((0.485, 0.73),)):
            # Shaker fronts: a flat panel inside a raised frame
            m.box((x, y, -0.279), (w - 0.006, h, 0.012), "Cabinet", 0.002)
            r = 0.055
            for sx in (-1, 1):
                m.box((x + sx * (w / 2 - 0.003 - r / 2), y, -0.291), (r, h, 0.014), "Cabinet", 0.0025)
            for sy in (-1, 1):
                m.box((x, y + sy * (h / 2 - r / 2), -0.291), (w - 0.006 - 2 * r, r, 0.014), "Cabinet", 0.0025)
            if drawers:
                hx, hy = x, y + h / 2 - 0.028
                m.tube([(hx - 0.065, hy, -0.297), (hx - 0.065, hy, -0.325), (hx + 0.065, hy, -0.325), (hx + 0.065, hy, -0.297)], 0.0055, "Brass", 12)
            else:
                hx = x + (w / 2 - 0.03) * (1 if i % 2 == 0 else -1)
                m.tube([(hx, 0.65, -0.297), (hx, 0.65, -0.325), (hx, 0.78, -0.325), (hx, 0.78, -0.297)], 0.0055, "Brass", 12)
    # Induction hob and tap
    m.box((-1.05, 0.9035, 0.0), (0.56, 0.007, 0.48), "BlackGlass", 0.003)
    m.lathe([(0, 0), (0.026, 0), (0.026, 0.012), (0.014, 0.02), (0.014, 0.05), (0, 0.05)], "Steel", (0.62, 0.9, 0.2), 28)
    arc = [(0.62, 0.94, 0.2), (0.62, 1.12, 0.2)] + [(0.62, 1.12 + 0.075 * math.sin(a), 0.125 + 0.075 * math.cos(a)) for a in np.linspace(0.2, math.pi, 12)] + [(0.62, 1.07, 0.05)]
    m.tube(arc, 0.0105, "Steel", 16)
    m.tube([(0.634, 0.965, 0.2), (0.69, 0.985, 0.2)], [0.007, 0.005], "Steel", 12)
    # Undermounted sink, shown as a dark inset with a steel rim
    m.box((0.62, 0.9012, -0.06), (0.52, 0.0035, 0.36), "Steel", 0.0015)
    m.box((0.62, 0.9022, -0.06), (0.49, 0.0035, 0.33), "SinkShadow", 0.0015)
    m.export()


def wall_shelf():
    m = Model("WallShelf")
    m.box((0, 0, 0), (2.4, 0.04, 0.3), "Walnut", 0.005, 3)
    for x in (-0.95, 0, 0.95):
        m.tube([(x, -0.03, -0.1), (x, -0.03, 0.14), (x, -0.16, 0.145)], 0.0075, "BlackMetal", 12)
    m.export()


def bookshelf():
    m = Model("Bookshelf")
    for s in (-1, 1):
        m.box((s * 0.78, 0.8, 0), (0.04, 1.6, 0.34), "Walnut", 0.004, 2, grain=1)
    for y in (0.1, 0.84, 1.58):
        m.box((0, y, 0), (1.52, 0.04, 0.34), "Walnut", 0.003, 2)
    m.box((0, 0.84, 0.164), (1.52, 1.48, 0.008), "Walnut", 0.001, 1)
    m.box((0, 0.04, -0.13), (1.52, 0.08, 0.02), "Walnut", 0.002)
    # Books and a basket that belong to the shelf and stay put
    x = -0.74
    while x < -0.05:
        w, h = rnd.uniform(0.02, 0.045), rnd.uniform(0.2, 0.31)
        book(m, (x + w / 2, 0.12, 0.03 + rnd.uniform(-0.008, 0.012)), w, h, rnd.uniform(0.15, 0.19), rnd.choice(("BookRed", "BookNavy", "BookGreen", "BookMustard", "Paper", "CushionDark")))
        x += w + 0.0015
    m.box((0.45, 0.225, 0.01), (0.46, 0.21, 0.27), "Cushion", 0.03, 4)
    m.box((0.45, 0.332, 0.01), (0.42, 0.006, 0.23), "SinkShadow", 0.002)
    m.export()


def book(m, base, w, h, d, mat):
    x, y, z = base
    m.box((x, y + h / 2, z + 0.002), (w - 0.006, h - 0.008, d - 0.006), "Paper", 0)
    for s in (-1, 1):
        m.box((x + s * (w / 2 - 0.0015), y + h / 2, z), (0.003, h, d), mat, 0.0008, 1)
    m.box((x, y + h / 2, z - d / 2 + 0.0015), (w, h, 0.003), mat, 0.0012, 2)
    for t in (0.14, 0.8):
        m.box((x, y + h * t, z - d / 2 - 0.0002), (w * 0.8, 0.004, 0.001), "Brass", 0)


def wall_art():
    for name, art in (("FrameHills", "PrintHills"), ("FrameWanted", "PrintWanted")):
        m = Model(name)
        w, h = 0.48, 0.64
        for s in (-1, 1):
            m.box((s * (w / 2 + 0.01), 0, 0), (0.02, h + 0.04, 0.028), "Oak", 0.002, grain=1)
            m.box((0, s * (h / 2 + 0.01), 0), (w, 0.02, 0.028), "Oak", 0.002)
        m.picture((0, 0, -0.002), w, h, art)
        m.export()


def lamp():
    """Pendant lamp. The origin is the ceiling fixing."""
    m = Model("PendantLamp")
    m.lathe([(0, 0), (0.05, 0), (0.05, -0.02), (0, -0.026)], "BlackMetal", steps=32)
    m.tube([(0, -0.02, 0), (0, -0.78, 0)], 0.0028, "BlackPlastic", 8)
    dome = [(0.02 + 0.2 * math.sin(a), -1.0 + 0.2 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 16)]
    m.lathe([(0, -0.78)] + dome + [(r - 0.004, y + (0 if i == 0 else -0.004)) for i, (r, y) in enumerate(reversed(dome))] + [(0, -0.806)], "LampShade", steps=56)
    m.lathe([(0, -0.88), (0.02, -0.885), (0.036, -0.92), (0.036, -0.945), (0.02, -0.972), (0, -0.98)], "Bulb", steps=28)
    m.export()


# ---------- Props ----------

def curve(points, n=6):
    """Smooth outline through (radius, height) points."""
    p = np.array([points[0]] + list(points) + [points[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a = 0.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2
                       + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3)
            out.append((max(a[0], 0), a[1]))
    return out + [tuple(points[-1])]


def vessel(m, outer, wall, mat, base=0.004, steps=48):
    """A container: the outside outline, a rounded lip and the inside."""
    top = outer[-1]
    inner = [(max(r - wall, 0.001), max(y, base)) for r, y in outer]
    m.lathe([(0, outer[0][1])] + list(outer) + [(top[0] - wall / 2, top[1] + wall / 2)] + inner[::-1] + [(0, base)], mat, steps=steps)


def props():
    m = Model("Glass")
    vessel(m, [(0.028, 0), (0.031, 0.002), (0.034, 0.04), (0.038, 0.127)], 0.002, "Glass", 0.009)
    m.export()

    m = Model("WaterJug")
    out = curve([(0.044, 0), (0.05, 0.004), (0.06, 0.05), (0.06, 0.11), (0.046, 0.18), (0.041, 0.21), (0.049, 0.257)])
    vessel(m, out, 0.003, "Glass", 0.01)
    m.lathe([(0, 0.012), (0.045, 0.012)] + [(r - 0.0042, y) for r, y in out if 0.02 < y < 0.14] + [(0, 0.14)], "Water")
    m.tube([(0, 0.215, -0.043), (0, 0.222, -0.075), (0, 0.19, -0.094), (0, 0.12, -0.09), (0, 0.075, -0.06)], 0.006, "Glass", 14)
    m.export()

    m = Model("SaltShaker")
    m.lathe([(0, 0), (0.022, 0), (0.024, 0.003), (0.021, 0.05), (0.017, 0.07), (0, 0.07)], "CeramicWhite")
    m.lathe([(0, 0.07), (0.018, 0.07), (0.019, 0.086), (0.012, 0.098), (0, 0.1)], "Steel")
    m.export()

    m = Model("Mug")
    vessel(m, [(0.034, 0), (0.038, 0.004), (0.041, 0.02), (0.042, 0.098)], 0.0035, "CeramicRed", 0.007)
    m.lathe([(0, 0.078), (0.0383, 0.078), (0, 0.0785)], "Coffee")
    m.tube([(0.039, 0.082, 0), (0.06, 0.083, 0), (0.073, 0.066, 0), (0.071, 0.042, 0), (0.056, 0.026, 0), (0.039, 0.024, 0)], [0.0065, 0.006, 0.0055, 0.0055, 0.006, 0.0065], "CeramicRed", 14)
    m.export()

    m = Model("CookieJar")
    vessel(m, curve([(0.05, 0), (0.057, 0.006), (0.06, 0.05), (0.059, 0.12), (0.048, 0.15), (0.048, 0.162)]), 0.003, "Glass", 0.008)
    m.lathe([(0, 0.162), (0.053, 0.162), (0.053, 0.178), (0.02, 0.182), (0.008, 0.185), (0.014, 0.195), (0, 0.2)], "Oak", uv=(0.3, 0.3))
    for i in range(17):
        layer = i // 4
        a = i * 2.4
        r = 0.026 if layer < 4 else 0
        m.lathe([(0, 0), (0.024, 0), (0.0255, 0.004), (0.02, 0.009), (0, 0.0105)], "Cookie", steps=18,
                matrix=rot(rnd.uniform(-14, 14), 0, rnd.uniform(-14, 14), (r * math.cos(a), 0.012 + 0.026 * layer, r * math.sin(a))))
    m.export()

    m = Model("CerealBox")
    m.box((0, 0.15, 0), (0.2, 0.3, 0.07), "CerealSide", 0.0015, 1)
    m.picture((0, 0.15, -0.0353), 0.197, 0.297, "CerealBox")
    m.export()

    m = Model("PillBottle")
    m.lathe([(0, 0), (0.026, 0), (0.0285, 0.003), (0.0285, 0.078), (0.02, 0.088), (0, 0.088)], "AmberPlastic")
    m.lathe([(0.0288, 0.018), (0.0291, 0.018), (0.0291, 0.068), (0.0288, 0.068)], "PillLabel", uv=(2, 1))
    m.lathe([(0, 0.088), (0.0265, 0.088), (0.0275, 0.09), (0.0275, 0.114), (0.025, 0.118), (0, 0.12)], "WhitePlastic")
    for i in range(36):
        a = i * math.pi / 18
        m.box((0.0275 * math.sin(a), 0.102, 0.0275 * math.cos(a)), (0.0016, 0.022, 0.0016), "WhitePlastic", 0)
    m.export()

    m = Model("Toaster")
    m.box((0, 0.103, 0), (0.262, 0.17, 0.158), "Steel", 0.036, 7)
    m.box((0, 0.012, 0), (0.27, 0.024, 0.164), "BlackPlastic", 0.01, 3)
    for s in (-1, 1):
        m.box((s * 0.131, 0.1, 0), (0.018, 0.158, 0.146), "BlackPlastic", 0.02, 4)
        m.box((0, 0.1865, s * 0.032), (0.19, 0.005, 0.026), "SinkShadow", 0.002)
    m.box((0.146, 0.13, 0), (0.016, 0.014, 0.034), "BlackPlastic", 0.005, 3)
    m.lathe([(0, 0), (0.013, 0), (0.012, 0.012), (0, 0.012)], "Steel", steps=24, matrix=rot(z=-90, at=(0.14, 0.05, 0)))
    m.export()

    m = Model("Vase")
    vessel(m, curve([(0.036, 0), (0.04, 0.006), (0.056, 0.06), (0.069, 0.14), (0.058, 0.22), (0.03, 0.27), (0.027, 0.29), (0.041, 0.317)], 8), 0.004, "CeramicBlue", 0.01, 64)
    for y, r in ((0.05, 0.0538), (0.235, 0.0525)):
        m.lathe([(r - 0.002, y - 0.003), (r + 0.0016, y - 0.002), (r + 0.0016, y + 0.002), (r - 0.002, y + 0.003)], "Brass", steps=64)
    m.export()

    m = Model("PlateStack")
    for i in range(8):
        y = 0.0165 * i
        m.lathe([(0, y), (0.052, y), (0.056, y + 0.003), (0.074, y + 0.008), (0.098, y + 0.018), (0.099, y + 0.0205), (0.096, y + 0.0205), (0.072, y + 0.0115), (0.054, y + 0.0065), (0, y + 0.006)],
                "CeramicWhite" if i % 3 else "CeramicBlue", steps=56, matrix=rot(at=(rnd.uniform(-0.002, 0.002), 0, rnd.uniform(-0.002, 0.002))))
    m.export()

    m = Model("Remote")
    m.box((0, 0.0115, 0), (0.048, 0.019, 0.168), "BlackPlastic", 0.007, 4)
    for r in range(8):
        for c in (-1, 0, 1):
            m.box((c * 0.0125, 0.0215, 0.055 - r * 0.0145), (0.0085, 0.004, 0.0085), "RedPlastic" if (r, c) == (0, -1) else "Rubber", 0.0015)
    m.export()

    # A Turkish tea glass on its saucer
    m = Model("TeaGlass")
    out = curve([(0.018, 0.012), (0.022, 0.016), (0.0245, 0.032), (0.0185, 0.064), (0.0205, 0.088), (0.0265, 0.108)])
    vessel(m, out, 0.0016, "Glass", 0.017, 40)
    m.lathe([(0, 0.018), (0.019, 0.018)] + [(r - 0.0025, y) for r, y in out if 0.021 < y < 0.09] + [(0, 0.09)], "Tea", steps=40)
    m.lathe([(0, 0), (0.022, 0), (0.026, 0.003), (0.041, 0.0105), (0.0415, 0.0125), (0.026, 0.0065), (0.02, 0.0095), (0, 0.0095)], "CeramicWhite", steps=48)
    m.lathe([(0.0385, 0.0112), (0.0405, 0.0125), (0.0385, 0.0122)], "CeramicRed", steps=48)
    m.export()

    for c in ("Red", "Green", "Mustard", "Navy"):
        m = Model(f"Book{c}")
        book(m, (0, 0, 0), 0.045, 0.26, 0.18, f"Book{c}")
        m.export()

    m = Model("PottedPlant")
    vessel(m, [(0.052, 0), (0.056, 0.004), (0.073, 0.135), (0.08, 0.137), (0.08, 0.162)], 0.006, "Terracotta", 0.01)
    m.lathe([(0, 0.145), (0.07, 0.145), (0, 0.153)], "Soil", steps=32)
    for i in range(26):
        yaw, lean = i * 137.5, 14 + 54 * (i / 26) + rnd.uniform(-7, 7)
        size = rnd.uniform(0.8, 1.15)
        leaf(m, 0.21 * size, 0.030 * size, rot(0, yaw, 0, (0, 0.148, 0)), lean)
    m.export()

    m = Model("Trophy")
    m.box((0, 0.03, 0), (0.1, 0.06, 0.1), "Walnut", 0.005, 3)
    m.box((0, 0.031, -0.0503), (0.066, 0.026, 0.002), "Gold", 0.0008, 1)
    m.lathe(curve([(0.032, 0.06), (0.03, 0.066), (0.011, 0.082), (0.01, 0.105), (0.017, 0.118), (0.043, 0.16), (0.052, 0.215), (0.0555, 0.276)]) +
            [(0.054, 0.28), (0.052, 0.276), (0.047, 0.215), (0.036, 0.162), (0, 0.14)], "Gold", steps=56)
    for s in (-1, 1):
        m.tube([(s * 0.052, 0.255, 0), (s * 0.075, 0.26, 0), (s * 0.084, 0.235, 0), (s * 0.072, 0.195, 0), (s * 0.044, 0.17, 0)], 0.0042, "Gold", 12)
    m.export()

    for name, (w, h, d) in {"BoxLarge": (0.5, 0.4, 0.5), "BoxMedium": (0.38, 0.3, 0.38), "BoxSmall": (0.25, 0.22, 0.25)}.items():
        m = Model(name)
        m.box((0, h / 2, 0), (w, h, d), "Cardboard", 0.004, 2, grain=2)
        for s in (-1, 1):
            m.box((s * w / 4, h - 0.0005, 0), (w / 2 - 0.003, 0.004, d - 0.004), "Cardboard", 0.0012, 1, grain=2)
        m.box((0, h + 0.0018, 0), (0.055, 0.0006, d + 0.001), "Tape", 0)
        for s in (-1, 1):
            m.box((0, h - 0.045, s * (d / 2 + 0.0004)), (0.055, 0.09, 0.0006), "Tape", 0)
        m.box((w * 0.2, h + 0.0022, -d * 0.18), (w * 0.3, 0.0005, d * 0.24), "Paper", 0)
        m.export()


def leaf(m, length, width, base, lean):
    """A pointed, arching leaf with a crease down the middle."""
    n, rows = 9, []
    a = math.radians(lean)
    p = Vector((0, 0, 0))
    for i in range(n + 1):
        t = i / n
        ang = a + t * math.radians(58)
        half = width * math.sin(math.pi * min(1, 0.08 + 0.92 * t) ** 0.8) if t < 1 else 0.0006
        up = Vector((0, math.sin(ang), -math.cos(ang)))
        rows.append([m.bm.verts.new(base @ (p + Vector((s * half, 0, 0)) + up * (abs(s) * half * 0.35))) for s in (-1, 0, 1)])
        p = p + Vector((0, math.cos(ang), math.sin(ang))) * (length / n)
    faces = []
    for r, q in zip(rows, rows[1:]):
        faces += [m.bm.faces.new((r[k], r[k + 1], q[k + 1], q[k])) for k in (0, 1)]
    m.finish(m.two_sided(faces), "Leaf")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for job in (room, curtain, rail, rug, sofa, dining_table, chair, coffee_table, kitchen, wall_shelf, bookshelf, wall_art, lamp, props):
        job()
