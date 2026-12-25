"""Generates the tileable PBR textures in Assets/Scruffed/Textures.

Colour is in RGB and smoothness in alpha. Normal maps are OpenGL style (Y up), as Unity expects.
Needs numpy, opencv-python and pillow.
"""
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / "Assets/Scruffed/Textures"
RNG = np.random.default_rng(11)


def noise(n, fx, fy=None, seed=0, power=1.0):
    """Seamless noise in 0..1. fx and fy are roughly the number of features across the tile."""
    fy = fy or fx
    r = np.random.default_rng(seed)
    f = np.fft.fft2(r.standard_normal((n, n)).astype(np.float32))
    ky = np.fft.fftfreq(n)[:, None] * n / fy
    kx = np.fft.fftfreq(n)[None, :] * n / fx
    a = np.fft.ifft2(f * np.exp(-0.5 * (kx ** 2 + ky ** 2) ** power)).real
    a = (a - a.mean()) / (a.std() + 1e-9)
    return np.clip(a * 0.2 + 0.5, 0, 1).astype(np.float32)


def fractal(n, f, seed=0, octaves=5, ratio=0.5, fy=None):
    out, amp, total = 0, 1.0, 0.0
    for o in range(octaves):
        out = out + amp * noise(n, f * 2 ** o, (fy or f) * 2 ** o, seed + o * 17)
        total += amp
        amp *= ratio
    return out / total


def sample(img, x, y):
    n = img.shape[0]
    return cv2.remap(np.pad(img, ((0, 1), (0, 1)), mode="wrap"), np.mod(x, n).astype(np.float32),
                     np.mod(y, n).astype(np.float32), cv2.INTER_LINEAR)


def mix(a, b, t):
    return np.asarray(a, np.float32) * (1 - t[..., None]) + np.asarray(b, np.float32) * t[..., None]


def save(name, rgb, smooth, height=None, strength=1.0):
    h, w = rgb.shape[:2]
    smooth = np.broadcast_to(np.asarray(smooth, np.float32), (h, w))
    img = np.dstack([np.clip(rgb, 0, 1), np.clip(smooth, 0, 1)])
    Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGBA").save(OUT / f"{name}.png")
    if height is not None:
        dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength * w / 1024
        dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength * h / 1024
        v = np.dstack([-dx, dy, np.ones_like(dx)])
        v /= np.linalg.norm(v, axis=2, keepdims=True)
        Image.fromarray(((v * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8), "RGB").save(OUT / f"{name}_N.png")
    print(name)


def grain(n, seed):
    """Wood grain running along X: (tone, pores)."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    warp = (noise(n, 1.4, 3, seed) - 0.5) * n * 0.10 + (noise(n, 4, 11, seed + 1) - 0.5) * n * 0.012
    bands = sample(noise(n, 1.2, 46, seed + 2), x, y + warp)
    fine = sample(noise(n, 5, 300, seed + 3), x, y + warp * 0.8)
    pores = sample(noise(n, 26, 420, seed + 4), x, y + warp * 0.6)
    tone = np.clip(0.62 * bands + 0.38 * fine, 0, 1)
    return tone, np.clip((pores - 0.62) * 5, 0, 1)


def wood():
    n = 1024
    tone, pores = grain(n, 5)
    t = np.clip((tone - 0.25) * 2, 0, 1)
    rgb = mix((0.76, 0.65, 0.55), (0.98, 0.90, 0.80), t) * (1 - 0.35 * pores[..., None])
    save("Wood", rgb, 0.75 - 0.35 * pores - 0.12 * t, tone * 0.5 - pores * 0.9, 1.6)


def floor():
    n, rows = 2048, 15
    base = [grain(1024, 40 + i * 9) for i in range(3)]
    tone, pores, gap = (np.zeros((n, n), np.float32) for _ in range(3))
    shade = np.zeros((n, n, 3), np.float32)
    edges = np.linspace(0, n, rows + 1).astype(int)
    for r in range(rows):
        y0, y1 = edges[r], edges[r + 1]
        cuts = np.sort((RNG.uniform(0, n) + np.array([0, 0.36, 0.7]) * n + RNG.uniform(-90, 90, 3)) % n).astype(int)
        for i in range(3):
            a, b = cuts[i], cuts[(i + 1) % 3]
            xs = np.arange(a, b if b > a else b + n)
            t, p = base[RNG.integers(3)]
            ox, oy = RNG.integers(1024, size=2)
            yy = np.arange(y1 - y0)
            pick = np.ix_((oy + yy) % 1024, (ox + xs - a) % 1024)
            where = np.ix_(np.arange(y0, y1), xs % n)
            tone[where], pores[where] = t[pick], p[pick]
            tint = 1 + RNG.uniform(-0.16, 0.10)
            shade[where] = np.array([tint, tint * RNG.uniform(0.975, 1.01), tint * RNG.uniform(0.93, 1.02)])
            gap[y0:y1, a % n], gap[y0:y1, (a + 1) % n] = 1, 1
        gap[y0:y0 + 2] = 1
    soft = cv2.GaussianBlur(gap, (0, 0), 1.6)
    soft /= soft.max()
    t = np.clip((tone - 0.22) * 1.9, 0, 1)
    rgb = mix((0.47, 0.325, 0.205), (0.67, 0.50, 0.34), t) * shade * (1 - 0.2 * pores[..., None]) * (1 - 0.75 * soft[..., None])
    wear = fractal(n, 4, 91)
    save("FloorOak", rgb, 0.60 - 0.22 * pores + 0.25 * (wear - 0.5) - 0.4 * soft, tone * 0.2 - pores * 0.35 - soft * 2.0, 1.5)


def fabric():
    n, threads = 1024, 96
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n * threads
    wob = (noise(n, 24, seed=3) - 0.5) * 0.7
    u, v = np.sin((x + wob) * np.pi) ** 2, np.sin((y + wob) * np.pi) ** 2
    over = ((np.floor(x) + np.floor(y)) % 2).astype(np.float32)
    h = np.where(over > 0, u * (0.55 + 0.45 * v), v * (0.55 + 0.45 * u))
    slub = noise(n, 6, 120, 8) * over + noise(n, 120, 6, 9) * (1 - over)
    tone = 0.62 + 0.30 * h + 0.45 * (slub - 0.5) + 0.12 * (fractal(n, 5, 21) - 0.5)
    save("Fabric", np.repeat(tone[..., None], 3, 2), 0.18, h * 0.8 + 0.4 * noise(n, 200, seed=4), 1.5)


def plaster():
    n = 1024
    h = fractal(n, 40, 61, 4, 0.6)
    tone = 0.955 + 0.05 * (fractal(n, 3, 77) - 0.5) + 0.03 * (h - 0.5)
    save("Plaster", np.repeat(tone[..., None], 3, 2), 0.28, h, 2.4)


def quartz():
    n = 1024
    vein = np.abs(fractal(n, 3, 31, 6) - 0.5)
    vein = np.exp(-(vein / 0.012) ** 2) * np.clip(fractal(n, 4, 88) * 3 - 1.1, 0, 1)
    speck = np.clip((noise(n, 260, seed=33) - 0.72) * 6, 0, 1)
    rgb = mix((0.90, 0.89, 0.87), (0.60, 0.58, 0.55), np.clip(0.55 * vein + 0.4 * speck, 0, 1))
    save("Quartz", rgb * (0.96 + 0.08 * fractal(n, 6, 35)[..., None]), 0.86 - 0.1 * speck)


def tiles():
    n = 1024
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    row = np.floor(y / 128)
    col = np.floor((x + (row % 2) * 128) / 256)
    fx, fy = (x + (row % 2) * 128) % 256, y % 128
    d = np.minimum(np.minimum(fx, 255 - fx), np.minimum(fy, 127 - fy))
    body = np.clip((d - 3) / 5, 0, 1)
    lut = np.random.default_rng(4).uniform(-1, 1, (8, 5))
    vary = lut[row.astype(int) % 8, col.astype(int) % 4]
    rgb = mix((0.68, 0.66, 0.62), (0.90, 0.905, 0.88), body) * (1 + 0.035 * vary[..., None] * body[..., None])
    save("Tiles", rgb, 0.2 + 0.68 * body, body * 2.2 + 0.7 * noise(n, 9, seed=6) * body, 1.4)


def cardboard():
    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    flute = 0.5 + 0.5 * np.sin(x / n * 2 * np.pi * 42)
    tone = 0.9 + 0.18 * (fractal(n, 10, 15, fy=40) - 0.5) + 0.025 * flute
    save("Cardboard", np.array([0.70, 0.525, 0.35]) * tone[..., None], 0.12, flute * 0.35 + noise(n, 150, seed=2) * 0.4, 1.3)


def rug():
    w, h = 1024, 866
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x += (noise(1024, 40, seed=70)[:h, :w] - 0.5) * 7
    y += (noise(1024, 40, seed=71)[:h, :w] - 0.5) * 7
    red, navy, cream, gold = (0.42, 0.09, 0.07), (0.07, 0.10, 0.19), (0.74, 0.66, 0.51), (0.60, 0.38, 0.14)
    img = np.empty((h, w, 3), np.float32)
    img[:] = red

    def paint(mask, c):
        img[mask] = c

    d = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
    along = np.where(np.minimum(x, w - x) < np.minimum(y, h - y), y - h / 2, x - w / 2)
    paint(d < 118, navy)
    zig = np.abs((along % 64) - 32)
    paint((d > 26) & (d < 106) & (np.abs(d - 66) + zig * 0.95 < 34), red)
    paint((d > 26) & (d < 106) & (np.abs(d - 66) + zig * 0.95 < 19), cream)
    paint((d > 26) & (d < 106) & (np.abs(d - 66) + zig * 0.95 < 8), navy)
    paint((d > 12) & (d < 20), cream)
    paint((d > 110) & (d < 118), cream)
    paint((d > 124) & (d < 129), gold)
    cx, cy = np.abs(x - w / 2), np.abs(y - h / 2)
    step = np.round(cx / 12) * 12 * 0.62 + np.round(cy / 12) * 12
    for limit, c in ((262, cream), (250, navy), (196, gold), (188, red), (128, cream), (120, navy), (62, gold), (50, red), (20, cream)):
        paint((step < limit) & (d > 134), c)
    mx, my = np.abs(((x - w / 2) % 104) - 52), np.abs(((y - h / 2) % 104) - 52)
    paint((mx + my < 17) & (step > 285) & (d > 146), gold)
    paint((mx + my < 8) & (step > 285) & (d > 146), navy)
    pile = noise(1024, 300, 340, 72)[:h, :w]
    img = cv2.GaussianBlur(img, (0, 0), 0.9) * (0.62 + 0.75 * pile[..., None]) * (0.86 + 0.28 * fractal(1024, 5, 73, fy=26)[:h, :w, None])
    save("Rug", img, 0.06, pile, 2.6)


def font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def cat_face(d, cx, cy, s, body, eye):
    d.polygon([(cx - s, cy - 0.3 * s), (cx - 0.85 * s, cy - 1.35 * s), (cx - 0.15 * s, cy - 0.8 * s)], body)
    d.polygon([(cx + s, cy - 0.3 * s), (cx + 0.85 * s, cy - 1.35 * s), (cx + 0.15 * s, cy - 0.8 * s)], body)
    d.ellipse([cx - 1.08 * s, cy - 0.95 * s, cx + 1.08 * s, cy + 0.9 * s], body)
    for i in (-1, 1):
        d.ellipse([cx + i * 0.45 * s - 0.2 * s, cy - 0.35 * s, cx + i * 0.45 * s + 0.2 * s, cy + 0.1 * s], eye)
        d.ellipse([cx + i * 0.45 * s - 0.06 * s, cy - 0.32 * s, cx + i * 0.45 * s + 0.06 * s, cy + 0.07 * s], body)
    d.polygon([(cx - 0.1 * s, cy + 0.2 * s), (cx + 0.1 * s, cy + 0.2 * s), (cx, cy + 0.33 * s)], eye)


def prints():
    im = Image.new("RGB", (512, 768), (214, 148, 38))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 500, 512, 768], fill=(150, 48, 34))
    d.ellipse([96, 230, 416, 550], fill=(244, 232, 204))
    cat_face(d, 256, 405, 92, (40, 36, 36), (232, 186, 70))
    d.text((256, 110), "MEOWSLI", (120, 30, 24), font(92), anchor="mm")
    d.text((256, 182), "CRUNCHY  OAT  CLUSTERS", (120, 30, 24), font(26), anchor="mm")
    d.text((256, 622), "NOT FOR CATS", (246, 232, 204), font(48), anchor="mm")
    d.text((256, 680), "(they know)", (236, 190, 120), font(30), anchor="mm")
    save("CerealBox", np.asarray(im, np.float32) / 255, 0.45)

    im = Image.new("RGB", (512, 256), (238, 236, 230))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 512, 62], fill=(178, 34, 34))
    d.text((256, 32), "CAT MEDICINE", (255, 255, 255), font(40), anchor="mm")
    d.text((256, 104), "One pill daily", (40, 40, 44), font(36), anchor="mm")
    d.text((256, 154), "Good luck.", (40, 40, 44), font(36), anchor="mm")
    for i in range(46):
        d.rectangle([110 + i * 6, 192, 111 + i * 6 + int(RNG.integers(0, 4)), 236], fill=(30, 30, 34))
    save("PillLabel", np.asarray(im, np.float32) / 255, 0.55)

    w, h = 600, 800
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    paper = 0.95 + 0.05 * (fractal(1024, 60, 51)[:h, :w] - 0.5)
    a = np.empty((h, w, 3), np.float32)
    a[:] = (0.90, 0.86, 0.78)
    a[(x - 380) ** 2 + (y - 270) ** 2 < 122 ** 2] = (0.80, 0.42, 0.22)
    for base, amp, ph, c in ((430, 60, 0.4, (0.62, 0.66, 0.60)), (530, 48, 2.0, (0.32, 0.44, 0.44)), (640, 40, 4.0, (0.13, 0.22, 0.27))):
        a[y > base + amp * np.sin(x / 130 + ph) + 0.4 * amp * np.sin(x / 47 + ph * 2)] = c
    save("PrintHills", a * paper[..., None], 0.3)
    im = Image.fromarray((np.ones((h, w, 3)) * np.array([222, 214, 198])).astype(np.uint8))
    d = ImageDraw.Draw(im)
    cat_face(d, 300, 420, 175, (34, 33, 36), (216, 168, 62))
    d.text((300, 715), "WANTED", (150, 44, 32), font(66), anchor="mm")
    save("PrintWanted", np.asarray(im, np.float32) / 255 * paper[..., None], 0.3)


def house_surfaces():
    n = 1024
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)

    def grid(size, gap, seed, tile, grout):
        fx, fy = x % size, y % size
        d = np.minimum(np.minimum(fx, size - 1 - fx), np.minimum(fy, size - 1 - fy))
        body = np.clip((d - gap) / 4, 0, 1)
        k = n // size
        vary = np.random.default_rng(seed).uniform(-1, 1, (k, k))[(y // size).astype(int), (x // size).astype(int)]
        rgb = mix(grout, tile, body) * (1 + .05 * vary[..., None] * body[..., None]) * (.96 + .08 * fractal(n, 7, seed)[..., None])
        return rgb, body

    rgb, body = grid(256, 2, 21, (.80, .85, .84), (.62, .63, .62))
    save("BathTile", rgb, .25 + .62 * body, body * 2 + .5 * noise(n, 8, seed=22) * body, 1.2)
    rgb, body = grid(128, 2, 23, (.30, .33, .35), (.52, .52, .50))
    save("BathFloor", rgb, .2 + .5 * body, body * 1.6 + .3 * noise(n, 120, seed=24), 1.2)
    # Interlocking foam mat: a wavy seam around each half-metre square
    wave = 13 * np.sin(x / n * 2 * np.pi * 8), 13 * np.sin(y / n * 2 * np.pi * 8)
    seam = np.minimum(np.abs((y + wave[0] + n / 2) % n - n / 2), np.abs((x + wave[1] + n / 2) % n - n / 2))
    body = np.clip((seam - 2) / 4, 0, 1)
    save("PlayMat", mix((.30, .36, .35), (.62, .70, .66), body) * (.92 + .16 * noise(n, 260, seed=25)[..., None]), .16, body * 2 + noise(n, 230, seed=26), 1.4)
    r = RNG.random((512, 512))
    cork = .5 * cv2.GaussianBlur(r.astype(np.float32), (0, 0), 1.6) + .5 * noise(512, 60, seed=27)
    save("Cork", np.array((.66, .47, .30)) * (.55 + .9 * cork[..., None]), .1)
    land = fractal(512, 3.2, 29, 6)
    sea = np.clip((land - .53) * 60, 0, 1)
    save("GlobeMap", mix((.16, .36, .52), (.66, .62, .38), sea) * (.9 + .2 * fractal(512, 30, 30)[..., None]), .7)


def house_prints():
    dark, eye = (34, 33, 36), (216, 168, 62)

    def out(name, im, smooth=.35):
        save(name, np.asarray(im, np.float32) / 255, smooth)

    im = Image.new("RGB", (600, 800), (28, 74, 78))
    d = ImageDraw.Draw(im)
    for i in range(24):
        a = i * math.pi / 12
        d.polygon([(300, 470), (300 + 900 * math.cos(a), 470 + 900 * math.sin(a)), (300 + 900 * math.cos(a + .13), 470 + 900 * math.sin(a + .13))], (36, 92, 95))
    cat_face(d, 300, 470, 170, dark, (236, 190, 72))
    d.polygon([(215, 330), (215, 232), (258, 282), (300, 214), (342, 282), (385, 232), (385, 330)], (236, 190, 72))
    d.text((300, 118), "I PAY NO RENT", (244, 236, 214), font(60), anchor="mm")
    d.text((300, 726), "AND YET", (236, 190, 72), font(54), anchor="mm")
    out("PrintBoss", im)

    im = Image.new("RGB", (510, 660), (238, 234, 222))
    d = ImageDraw.Draw(im)
    d.rectangle([18, 18, 492, 642], outline=(150, 112, 40), width=6)
    d.text((255, 78), "EMPLOYEE", (40, 40, 44), font(56), anchor="mm")
    d.text((255, 134), "OF THE MONTH", (40, 40, 44), font(42), anchor="mm")
    d.rectangle([105, 176, 405, 496], fill=(168, 196, 204))
    cat_face(d, 255, 350, 104, dark, eye)
    d.polygon([(255, 452), (214, 430), (214, 478)], (150, 40, 34)), d.polygon([(255, 452), (296, 430), (296, 478)], (150, 40, 34))
    d.text((255, 546), "for 31 months in a row", (90, 90, 96), font(27), anchor="mm")
    d.text((255, 596), "(there are no others)", (90, 90, 96), font(23), anchor="mm")
    out("PrintEmployee", im)

    im = Image.new("RGB", (512, 128), (186, 142, 94))
    ImageDraw.Draw(im).text((256, 64), "CATSTLE", (52, 34, 22), font(94), anchor="mm")
    out("PrintCatstle", im, .12)

    im = Image.new("RGB", (1024, 576), (14, 70, 112))
    a = np.asarray(im, np.float32) / 255 * np.linspace(1.5, .55, 576)[:, None, None]
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for i in range(9):
        gx = 60 + i * 118
        for k in range(12):
            d.ellipse([gx + 14 * math.sin(k * .7 + i) - 9, 576 - k * (12 + i % 4 * 5), gx + 14 * math.sin(k * .7 + i) + 9, 600 - k * (12 + i % 4 * 5)], (22, 104, 66))
    for fx, fy, s, c, way in ((300, 220, 74, (240, 132, 40), 1), (660, 330, 96, (232, 196, 58), -1), (800, 150, 52, (222, 78, 78), 1), (170, 400, 46, (120, 206, 220), -1)):
        d.ellipse([fx - s, fy - .55 * s, fx + s, fy + .55 * s], c)
        d.polygon([(fx - way * .8 * s, fy), (fx - way * 1.6 * s, fy - .5 * s), (fx - way * 1.6 * s, fy + .5 * s)], c)
        ex = fx + way * .6 * s
        d.ellipse([ex - .13 * s, fy - .24 * s, ex + .13 * s, fy + .02 * s], (250, 250, 250)), d.ellipse([ex - .06 * s, fy - .18 * s, ex + .06 * s, fy - .05 * s], (10, 10, 14))
    d.rectangle([0, 500, 1024, 576], fill=(20, 22, 28))
    d.text((28, 538), "FISH TV", (240, 200, 70), font(38), anchor="lm")
    d.text((250, 538), "Tonight: more fish", (236, 236, 236), font(30), anchor="lm")
    out("TvScreen", im, .8)

    im = Image.new("RGB", (1024, 580), (246, 247, 248))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1024, 44], fill=(32, 98, 70))
    d.text((18, 22), "household_budget_FINAL_v7", (255, 255, 255), font(22), anchor="lm")
    rows = (("Item", "Planned", "Actual"), ("Rent", "900", "900"), ("Food", "250", "240"), ("Cat food", "40", "385"), ("Vases", "0", "610"), ("Curtains", "0", "275"), ("More curtains", "0", "275"), ("Therapy", "0", "TBD"))
    for r, row in enumerate(rows):
        yy = 74 + r * 60
        d.line([(0, yy + 30), (690, yy + 30)], (206, 210, 214), 2)
        for c, t in enumerate(row):
            bad = r > 2 and c == 2
            d.text((24 + c * 260, yy), t, (196, 44, 36) if bad else (44, 48, 54), font(27), anchor="lm")
    d.rectangle([716, 74, 1000, 330], fill=(255, 255, 255), outline=(206, 210, 214), width=2)
    for i, h in enumerate((30, 48, 76, 118, 176)):
        d.rectangle([744 + i * 50, 306 - h, 778 + i * 50, 306], fill=(196, 44, 36))
    d.text((858, 98), "Cat-related costs", (44, 48, 54), font(20), anchor="mm")
    out("WorkScreen", im, .8)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for job in (wood, floor, fabric, plaster, quartz, tiles, cardboard, rug, prints, house_surfaces, house_prints):
        job()
