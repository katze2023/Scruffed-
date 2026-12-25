"""The owner's eyes, teeth and tongue."""
import math

import cv2
import numpy as np
from PIL import Image

import mesh_tools as mt
from characters import ART
from owner_body import BODY, DATA, WEIGHTS, part
from mesh_tools import tidy

EYE_SIZE, IRIS = .0165, .0060   # radii in metres. The base mesh has large eyeballs behind normal eyelids.
EYES = {tag: BODY[np.unique(part(f"helper-{tag.lower()}-eye")[0])] for tag in "RL"}
EYES = {tag: (p.min(0) + p.max(0)) / 2 for tag, p in EYES.items()}


def eyeball(centre, clear, steps=40):
    """A front half of an eye, seen along +z. "clear" gives the glossy cornea that lies over it. UVs grow with the angle from the pupil."""
    edge = math.asin(IRIS / EYE_SIZE)
    angles = np.concatenate([np.linspace(0, edge, 9)[1:], np.linspace(edge, 1.62, 13)[1:]])
    pts, tex = [], []
    for a in [0, *angles]:
        t = min(a / edge, 1)
        if clear:
            r = EYE_SIZE * 1.004 + .0011 * max(0, 1 - (a / (edge * 1.12)) ** 2)
        else:
            r = EYE_SIZE - .0012 * (1 - t * t) ** .8   # the iris is a shallow bowl
        for q in ([0] if a == 0 else np.arange(steps) * 2 * math.pi / steps):
            d = np.array((math.sin(a) * math.cos(q), math.sin(a) * math.sin(q), math.cos(a)))
            pts.append(centre + d * r)
            u = min(a / 1.15, 1) * .5
            tex.append((.5 + u * math.cos(q), .5 + u * math.sin(q)))
    tri = [(0, 1 + j, 1 + (j + 1) % steps) for j in range(steps)]
    for i in range(len(angles) - 1):
        for j in range(steps):
            a0, a1 = 1 + i * steps + j, 1 + i * steps + (j + 1) % steps
            tri += [(a0, a0 + steps, a1 + steps), (a0, a1 + steps, a1)]
    tri = np.array(tri)
    return np.array(pts), tri, np.array(tex)[tri]


def paint_eye(n=1024):
    rng = np.random.default_rng(3)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n * 2 - 1
    yy = -yy
    r, a = np.hypot(xx, yy), np.arctan2(yy, xx)
    edge = math.asin(IRIS / EYE_SIZE) / 1.15
    white = np.array((.87, .845, .815)) - np.array((.05, .17, .17)) * np.clip((r - edge * 1.35) / .45, 0, 1)[..., None] ** 1.3
    veins = np.zeros((n, n), np.float32)   # he was up late
    for _ in range(46):
        ang, rad = rng.uniform(0, 2 * math.pi), .92
        head = ang + math.pi
        pos = np.array((math.cos(ang), math.sin(ang))) * rad
        for _ in range(rng.integers(20, 60)):
            head += rng.normal(0, .32)
            new = pos + np.array((math.cos(head), math.sin(head))) * .0085
            if np.hypot(*new) < edge * 1.22:
                break
            to = lambda p: (int((p[0] + 1) * n / 2 * 16), int((1 - p[1]) * n / 2 * 16))
            cv2.line(veins, to(pos), to(new), float(rng.uniform(.25, .6)), 1, cv2.LINE_AA, 4)
            pos = new
    veins = cv2.GaussianBlur(veins, (0, 0), .8)[..., None]
    white = white * (1 - veins * np.array((.12, .52, .50)))
    t = r / edge
    ring = lambda count, seed: np.interp(a, np.linspace(-np.pi, np.pi, count + 1), np.r_[(k := np.random.default_rng(seed).random(count)), k[:1]])
    fibre = .55 * ring(240, 1) + .30 * ring(90, 2) + .15 * ring(28, 4)
    amber, green, rim = np.array((.40, .245, .11)), np.array((.235, .275, .190)), np.array((.055, .060, .060))
    k = np.clip((t - .42 - .22 * (ring(60, 5) - .5)) / .28, 0, 1)[..., None]
    iris = (amber * (1 - k) + green * k) * (.45 + 1.05 * fibre)[..., None]
    k = np.clip((t - .80) / .17, 0, 1)[..., None]
    iris = iris * (1 - k) + rim * k
    iris *= (1.0 - .22 * np.clip(yy / edge, 0, 1))[..., None]    # shadow of the upper lid
    iris *= np.clip((t - .335) / .035, 0, 1)[..., None]          # pupil
    k = np.clip((1.02 - t) / .07, 0, 1)[..., None]
    e = white * (1 - k) + iris * k
    lid = np.clip((yy - edge * .55) / (edge * 1.0), 0, 1)[..., None]
    e *= 1 - lid * np.array((.42, .50, .50)) * np.clip(1.4 - r[..., None], 0, 1)
    Image.fromarray((np.clip(np.dstack([e, np.full((n, n), .92)]), 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(ART / "Textures/OwnerEye.png")


# ---------- Mouth ----------

TOOTH = np.cumsum((0, 8.7, 6.6, 7.6, 7.0, 6.9, 10.2, 10.0))   # widths from the middle to the back, in millimetres


def mouth():
    """Teeth and tongue as one mesh: upper teeth in the top strip of the texture, lower teeth below, tongue in the bottom half."""
    vs, ts, us, ws, ss, base = [], [], [], [], [], 0
    for group in ("helper-upper-teeth", "helper-lower-teeth", "helper-tongue"):
        quads, uv = part(group)
        whole, quads, uv = mt.subdivide(quads, len(BODY), uv)
        if "teeth" in group:
            finer, quads, uv = mt.subdivide(quads, whole.shape[0], uv)
            whole = finer @ whole
        tri = mt.triangles(quads)[0]
        tri, v, w, *shapes = mt.compact(tri, *[whole @ a for a in (BODY, WEIGHTS, *DATA["shapes"].astype(float))])
        lo, hi = v.min(0), v.max(0)
        if "teeth" in group:
            turn = np.degrees(np.arctan2(v[:, 0], v[:, 2] - lo[2] + .004)) / 82
            across, up = .5 + .5 * turn.clip(-1, 1), (v[:, 1] - lo[1]) / (hi[1] - lo[1])
            coord = np.stack([across, (.755 if "upper" in group else .505) + .24 * up], 1)
        else:
            coord = np.stack([(v[:, 0] - lo[0]) / (hi[0] - lo[0]), .01 + .48 * (v[:, 2] - lo[2]) / (hi[2] - lo[2])], 1)
        vs.append(v), ts.append(tri + base), us.append(coord[tri]), ws.append(w), ss.append(np.array(shapes))
        base += len(v)
    return dict(v=np.concatenate(vs), tri=np.concatenate(ts), uv=np.concatenate(us), w=mt.limit(np.concatenate(ws)), shapes=np.concatenate(ss, 1))


def paint_mouth(n=1024):
    rng = np.random.default_rng(5)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    yy = 1 - yy
    soft = cv2.GaussianBlur(rng.standard_normal((n, n)).astype(np.float32), (0, 0), 5) * 5 * 3.5
    gum, ivory = np.array((.60, .29, .27)), np.array((.86, .81, .70))
    img = np.zeros((n, n, 4), np.float32)
    degrees = np.abs(xx - .5) * 2 * 82
    edges = np.interp(TOOTH / 1000, np.sin(np.radians(np.linspace(0, 90, 91))) * .030 + np.linspace(0, 1, 91) ** 2 * .024, np.linspace(0, 90, 91))
    index = np.clip(np.searchsorted(edges, degrees, side="right") - 1, 0, len(edges) - 2)
    place = (degrees - edges[index]) / (edges[index + 1] - edges[index])
    side = np.abs(place - .5) * 2
    for lo, upper in ((.755, True), (.505, False)):
        h = (yy - lo) / .24
        h = h if upper else 1 - h           # 0 at the biting edge, 1 deep in the gum
        line = .66 + .10 * (1 - side ** 2) - .02 * index
        tooth = np.clip((line - h) / .03, 0, 1) * np.clip((1.0 - side) / .10, .12, 1)
        c = ivory * (1 - .10 * np.clip(h / line, 0, 1)[..., None] * np.array((.4, 1, 2.2))) * (1 + .03 * soft)[..., None]
        c = c * (1 - .06 * index)[..., None]
        c = c * tooth[..., None] + gum * (1 + .10 * soft)[..., None] * (1 - tooth)[..., None] * np.clip(.35 + (h > line - .05) * .65, 0, 1)[..., None]
        m = (yy >= lo - .004) & (yy < lo + .245)
        img[m] = np.dstack([c, np.full((n, n), .82)])[m]
    bumps = cv2.GaussianBlur(rng.standard_normal((n, n)).astype(np.float32), (0, 0), 1.6) * 1.6 * 3.5
    tongue = np.array((.66, .33, .32)) * (1 + .07 * bumps + .05 * soft)[..., None] * (1 - .20 * np.exp(-((xx - .5) / .03) ** 2))[..., None]
    m = yy < .5
    img[m] = np.dstack([tongue, np.full((n, n), .62)])[m]
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(ART / "Textures/OwnerMouth.png")
