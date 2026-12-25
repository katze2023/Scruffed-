"""Generates the tileable PBR textures in Assets/Scruffed/Textures.

Colour is in RGB and smoothness in alpha. Normal maps are OpenGL style (Y up), as Unity expects.
Needs numpy, opencv-python and pillow.
"""
import math
import sys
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


def grain(n, seed, swirl=1.0):
    """Wood grain running along X: (tone, pores). Less swirl gives quarter-sawn timber."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    warp = ((noise(n, 1.4, 3, seed) - 0.5) * n * 0.10 + (noise(n, 4, 11, seed + 1) - 0.5) * n * 0.012) * swirl
    bands = sample(noise(n, 1.2, 46, seed + 2), x, y + warp)
    fine = sample(noise(n, 5, 300, seed + 3), x, y + warp * 0.8)
    pores = sample(noise(n, 26, 420, seed + 4), x, y + warp * 0.6)
    tone = np.clip(0.62 * bands + 0.38 * fine, 0, 1)
    return tone, np.clip((pores - 0.62) * 5, 0, 1)


def wood():
    n = 1024
    tone, pores = grain(n, 5, 0.3)
    t = np.clip((tone - 0.25) * 2, 0, 1)
    rgb = mix((0.82, 0.73, 0.64), (0.97, 0.90, 0.81), t) * (1 - 0.24 * pores[..., None])
    save("Wood", rgb, 0.75 - 0.35 * pores - 0.12 * t, tone * 0.5 - pores * 0.9, 1.6)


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
    tone = 0.965 + 0.022 * (fractal(n, 3, 77) - 0.5) + 0.014 * (h - 0.5)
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
    rows = (("Item", "Planned", "Actual"), ("Rent", "$4,800", "$4,800"), ("Bagels", "$60", "$140"), ("Cat food", "$40", "$385"), ("Vases", "$0", "$610"), ("Curtains", "$0", "$275"), ("More curtains", "$0", "$275"), ("Therapy", "$0", "TBD"))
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


def new_york_surfaces():
    n = 1024
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)

    # Old brick wall: 4 bricks by 12 courses in 0.9 m
    course = np.floor(y / (n / 12))
    shift = (course % 2) * n / 8
    wx, wy = (noise(n, 26, seed=101) - .5) * 9, (noise(n, 26, seed=102) - .5) * 9
    fx, fy = (x + shift + wx) % (n / 4), (y + wy) % (n / 12)
    d = np.minimum(np.minimum(fx, n / 4 - fx), np.minimum(fy, n / 12 - fy)) + (noise(n, 90, seed=103) - .5) * 7
    body = np.clip((d - 4) / 5, 0, 1)
    lut = np.random.default_rng(104).random((12, 4, 2))
    col = (np.floor((x + shift + wx) / (n / 4)) % 4).astype(int)
    k = lut[course.astype(int) % 12, col]
    brick = mix((.44, .245, .185), (.60, .375, .285), k[..., 0]) * (.78 + .34 * k[..., 1:2]) * (.78 + .44 * fractal(n, 24, 105)[..., None])
    soot = np.clip(fractal(n, 5, 106) * 2.4 - 1.25, 0, 1)[..., None]
    rgb = mix((.61, .58, .53), (0, 0, 0), np.zeros_like(body)) * (1 - body[..., None]) * (.85 + .3 * noise(n, 120, seed=107)[..., None]) + brick * body[..., None]
    save("Brick", rgb * (1 - .28 * soot), .12 + .1 * body, body * 2.6 + fractal(n, 40, 108) * 1.3, 1.5)

    # Facades across the street: three windows by three floors in 9 m
    def facade(name, wall, trim, seed, glassy):
        r = np.random.default_rng(seed)
        c = n / 3
        fx, fy = (x % c) / c, 1 - (y % c) / c
        ix, iy = (x // c).astype(int) % 3, (y // c).astype(int) % 3
        lit, blind, tone = r.random((3, 3)) < .34, r.random((3, 3)) * .6, r.random((3, 3))
        w = (np.abs(fx - .5) < (.42 if glassy else .21)) & (fy > (.12 if glassy else .24)) & (fy < (.94 if glassy else .80))
        frame = w & ((np.abs(np.abs(fx - .5) - (.42 if glassy else .21)) < .014) | (np.abs(fy - .52) < .012) | (glassy & (np.abs(fx - .5) < .008)))
        img = np.empty((n, n, 3), np.float32)
        img[:] = np.array(wall)
        img *= (.86 + .28 * fractal(n, 30, seed + 1))[..., None]
        if not glassy:
            img *= (1 - .10 * ((y % 14) < 2))[..., None]
            img[(np.abs(fx - .5) < .245) & (fy > .205) & (fy < .245)] = trim
            img[(np.abs(fx - .5) < .235) & (fy > .80) & (fy < .85)] = trim
            img[(fy > .965)] = np.array(trim) * .85
        sky = np.array((.30, .37, .45)) * (.55 + .7 * fy[..., None])
        warm = np.array((.96, .74, .42)) * (.7 + .35 * fy[..., None])
        pane = np.where(lit[iy, ix][..., None], warm, sky * (.7 + .5 * tone[iy, ix][..., None]))
        pane = np.where((fy > .80 - blind[iy, ix] * .5)[..., None] & (not glassy), np.array((.72, .69, .62)) * .8, pane)
        img[w] = pane[w]
        img[frame] = (.09, .09, .10) if glassy else (.80, .78, .73)
        save(name, img, .15 + .7 * (w & ~frame))
    facade("FacadeRed", (.46, .24, .18), (.62, .58, .52), 111, False)
    facade("FacadeTan", (.60, .50, .38), (.70, .66, .58), 121, False)
    facade("FacadeGlass", (.22, .25, .28), (.3, .3, .3), 131, True)

    # Bathroom floor: small white hexagons with black flowers
    cols, rows = 16, 14
    best, second, owner = np.full((n, n), 1e9, np.float32), np.full((n, n), 1e9, np.float32), np.zeros((n, n), int)
    for r in range(-1, rows + 1):
        for c in range(-1, cols + 1):
            cx, cy = (c + (r % 2) * .5) * n / cols, r * n / rows
            dist = np.hypot(x - cx, (y - cy) * (n / cols) / (n / rows) * .866)
            near = dist < best
            second = np.where(near, best, np.minimum(second, dist))
            owner = np.where(near, (r % rows) * cols + c % cols, owner)
            best = np.minimum(best, dist)
    body = np.clip((second - best - 3) / 5, 0, 1)
    r, c = owner // cols, owner % cols
    dark = ((r % 7 == 3) & (c % 8 == 4))
    tile = np.where(dark[..., None], np.array((.06, .06, .07)), np.array((.90, .90, .87)) * (.95 + .1 * np.random.default_rng(141).random(rows * cols)[owner][..., None]))
    save("HexFloor", np.array((.52, .51, .49)) * (1 - body[..., None]) + tile * body[..., None], .25 + .55 * body, body * 1.8, 1.2)

    crease = np.abs(fractal(n, 9, 151, 5) - .5)
    crease = np.exp(-(crease / .012) ** 2)
    pebble = noise(n, 150, seed=152)
    save("Leather", np.repeat((.80 + .28 * (fractal(n, 5, 153) - .5) + .16 * (pebble - .5) - .22 * crease)[..., None], 3, 2), .52 + .2 * pebble - .2 * crease, pebble * 1.1 - crease * 1.8, 1.3)

    # Red buffalo plaid throw
    a, b = ((x // 128) % 2), ((y // 128) % 2)
    twill = .85 + .3 * (((x + y) % 8) < 4)
    plaid = np.where((a + b)[..., None] == 2, np.array((.56, .07, .06)), np.where((a + b)[..., None] == 1, np.array((.25, .04, .04)), np.array((.05, .04, .045))))
    save("Plaid", plaid * twill[..., None] * (.8 + .4 * noise(n, 220, seed=161)[..., None]), .08, noise(n, 200, seed=162), 1.6)


def new_york_prints():
    dark, eye = (34, 33, 36), (216, 168, 62)

    def out(name, im, smooth=.35):
        save(name, np.asarray(im, np.float32) / 255, smooth)

    # A transit map for cats
    w, h = 900, 1200
    im = Image.new("RGB", (w * 2, h * 2), (236, 233, 222))
    d = ImageDraw.Draw(im)
    s = lambda *p: [(x * 2, y * 2) for x, y in p]
    d.polygon(s((0, 150), (150, 150), (210, 520), (170, 900), (250, 1200), (0, 1200)), (178, 208, 224))
    d.polygon(s((720, 150), (900, 150), (900, 1200), (610, 1200), (690, 860), (640, 560)), (178, 208, 224))
    d.rounded_rectangle([370 * 2, 330 * 2, 470 * 2, 620 * 2], 16, fill=(196, 218, 178))
    d.text((420 * 2, 475 * 2), "BIG PARK\n(birds)", (92, 122, 78), font(34), anchor="mm", align="center")
    lines = (((214, 62, 48), ((290, 190), (290, 640), (360, 760), (360, 1130))), ((38, 120, 190), ((540, 190), (540, 640), (440, 800), (440, 1130))),
             ((240, 170, 40), ((230, 300), (560, 300), (800, 420))), ((60, 150, 84), ((250, 700), (600, 700), (800, 820))), ((130, 80, 160), ((280, 1010), (460, 1010), (820, 1080))))
    for c, pts in lines:
        d.line(s(*pts), c, 26, joint="curve")
    stops = ((290, 230, "Nap St"), (290, 420, "Tuna Sq"), (290, 560, "Sunbeam Av"), (360, 870, "Couch Island"), (360, 1090, "Under the Bed"), (540, 230, "Windowsill Hts"), (540, 420, "Red Dot Plaza"),
             (540, 560, "Yarn Terminal"), (440, 900, "Litter Blvd"), (700, 366, "Pigeon Pt"), (700, 760, "Fishmarket"), (690, 1055, "Vet (skips)"))
    for x, y, t in stops:
        d.ellipse([x * 2 - 17, y * 2 - 17, x * 2 + 17, y * 2 + 17], (255, 255, 255), (20, 20, 24), 7)
        d.text((x * 2 + 30, y * 2 - 4), t, (30, 30, 34), font(31), anchor="lm")
    d.rectangle([0, 0, w * 2, 150 * 2], fill=(24, 26, 32))
    d.text((60, 105), "CATROPOLITAN TRANSIT", (250, 250, 250), font(86), anchor="lm")
    d.text((62, 215), "Service resumes when we feel like it", (240, 200, 70), font(44), anchor="lm")
    out("PrintTransit", im.resize((w, h), Image.LANCZOS))

    im = Image.new("RGB", (900, 600), (244, 186, 120))
    a = np.asarray(im, np.float32) * np.linspace(.92, 1.06, 600)[:, None, None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.ellipse([560, 120, 760, 320], (250, 226, 170))
    r = np.random.default_rng(7)
    for base, c, lo, hi in ((600, (206, 130, 104), 230, 400), (600, (132, 76, 84), 130, 320), (600, (46, 38, 56), 60, 210)):
        x = -10
        while x < 900:
            bw, bh = int(r.integers(34, 88)), int(r.integers(lo, hi))
            d.rectangle([x, base - bh, x + bw, base], fill=c)
            if r.random() < .3:
                d.rectangle([x + bw * .3, base - bh - 26, x + bw * .7, base - bh], fill=c), d.line([x + bw / 2, base - bh - 70, x + bw / 2, base - bh], c, 4)
            x += bw + 2
    cat_face(d, 214, 420, 62, (24, 20, 30), (244, 186, 120))
    d.text((40, 60), "THE CITY THAT NAPS", (90, 40, 52), font(58), anchor="lm")
    out("PrintSkyline", im)

    im = Image.new("RGB", (640, 640), (232, 222, 200))
    d = ImageDraw.Draw(im)
    d.ellipse([70, 70, 570, 570], outline=(176, 36, 30), width=16)
    d.polygon([(320, 470), (206, 236), (434, 236)], (240, 190, 86)), d.rounded_rectangle([194, 206, 446, 250], 20, fill=(196, 122, 60))
    for px, py in ((292, 296), (352, 290), (322, 356), (318, 420)):
        d.ellipse([px - 20, py - 20, px + 20, py + 20], (186, 44, 34))
    d.rectangle([150, 96, 490, 188], fill=(232, 222, 200)), d.rectangle([126, 490, 514, 552], fill=(232, 222, 200))
    d.text((320, 142), "TONY'S", (176, 36, 30), font(74), anchor="mm")
    d.text((320, 520), "FAMOUS PIZZA", (176, 36, 30), font(42), anchor="mm")
    out("PrintPizza", im, .2)

    im = Image.new("RGB", (640, 400), (242, 176, 190))
    d = ImageDraw.Draw(im)
    for i, c in enumerate(((112, 62, 40), (250, 240, 230), (120, 190, 200))):
        cx = 150 + i * 170
        d.ellipse([cx - 66, 200, cx + 66, 332], (206, 150, 92)), d.ellipse([cx - 58, 206, cx + 58, 322], c), d.ellipse([cx - 20, 246, cx + 20, 286], (242, 176, 190))
    d.text((320, 104), "DOZEN DONUTS", (150, 40, 70), font(64), anchor="mm")
    out("PrintDonuts", im, .3)

    # Shower curtain with fish on it, because somebody lives here
    n = 1024
    im = Image.new("RGB", (n, n), (240, 243, 243))
    d = ImageDraw.Draw(im)
    for r in range(8):
        for c in range(8):
            fx, fy, way = c * 128 + (r % 2) * 64 + 32, r * 128 + 64, 1 if r % 2 else -1
            for ox in (0, -n):
                col = ((60, 130, 150), (226, 128, 84))[(r + c) % 2]
                d.ellipse([fx + ox - 30, fy - 16, fx + ox + 30, fy + 16], col), d.polygon([(fx + ox - way * 24, fy), (fx + ox - way * 48, fy - 15), (fx + ox - way * 48, fy + 15)], col)
                d.ellipse([fx + ox + way * 16 - 3, fy - 7, fx + ox + way * 16 + 3, fy - 1], (250, 250, 250))
    out("FishFabric", im, .4)


# ---------- The renovation ----------

def herringbone():
    """White oak planks of 9 x 45 cm. One copy shows three zigzags and measures 1.909 m."""
    n, w, k = 2048, .09, 5
    long, root = k * w, math.sqrt(2)
    size = 3 * root * long
    v, u = (np.mgrid[0:n, 0:n] + .5) * (size / n)
    p, q = (u + v) / root, (v - u) / root
    i, j = np.floor(p / w), np.floor(q / w)
    m = np.mod(i - j, 2 * k)
    flat = m < k
    row = j - (2 * k - m - 1)                      # first cell of the plank that runs the other way
    along = np.where(flat, p - (i - m) * w, q - row * w)
    across = np.where(flat, q - j * w, p - i * w)
    cp, cq = np.where(flat, (i - m) * w + long / 2, (i + .5) * w), np.where(flat, (j + .5) * w, row * w + long / 2)
    key = np.round((cp - cq) / root / size * 1000) % 1000 * 1000 + np.round((cp + cq) / root / size * 1000) % 1000
    planks, plank = np.unique(key.astype(np.int64), return_inverse=True)
    plank = plank.reshape(n, n)
    r = np.random.default_rng(3)
    base = [grain(1024, 240 + i * 9) for i in range(3)]
    pick, ox, oy = r.integers(3, size=len(planks))[plank], r.uniform(0, 1024, len(planks))[plank], r.uniform(0, 1024, len(planks))[plank]
    x, y = ox + along * 900, oy + across * 900
    tone, pores = (np.choose(pick, [sample(b[c], x, y) for b in base]) for c in range(2))
    tint = r.normal(1, .055, len(planks))[plank]
    warm = r.normal(0, .012, len(planks))[plank]
    shade = np.dstack([tint + warm, tint, tint - warm * 1.6])
    edge = np.minimum(np.minimum(across, w - across), np.minimum(along, long - along))
    gap = np.exp(-(edge / .0013) ** 2)
    t = np.clip((tone - .2) * 1.6, 0, 1)
    rgb = mix((.60, .465, .33), (.735, .60, .45), t) * shade * (1 - .13 * pores[..., None]) * (1 - .62 * gap[..., None])
    wear = fractal(n, 4, 291)
    save("Herringbone", rgb, .46 - .16 * pores + .16 * (wear - .5) - .3 * gap, tone * .12 - pores * .25 - gap * 2.0, 1.2)


def terrazzo():
    """Large tiles, 60 cm square, with chips of marble. One copy is two tiles wide."""
    n = 1024
    r = np.random.default_rng(8)
    im = Image.new("RGB", (n, n), (221, 218, 211))
    d = ImageDraw.Draw(im)
    chips = ((168, 164, 156), (120, 118, 114), (198, 172, 138), (240, 238, 233), (84, 88, 92), (188, 186, 180), (152, 118, 92))
    for size, count in ((2.2, 5200), (4.5, 1500), (8.5, 330)):
        for _ in range(count):
            cx, cy, a0 = r.uniform(0, n), r.uniform(0, n), r.uniform(0, 6.28)
            shape = [(size * r.uniform(.6, 1.15) * math.cos(a0 + a), size * r.uniform(.6, 1.15) * math.sin(a0 + a)) for a in np.linspace(0, 6.28, r.integers(5, 8))[:-1]]
            color = chips[r.choice(len(chips), p=(.24, .16, .13, .2, .08, .13, .06))]
            for ex in (-n, 0, n):
                for ey in (-n, 0, n):
                    if -20 < cx + ex < n + 20 and -20 < cy + ey < n + 20:
                        d.polygon([(cx + ex + a, cy + ey + b) for a, b in shape], fill=color)
    rgb = cv2.GaussianBlur(np.asarray(im, np.float32) / 255, (0, 0), .7)
    y, x = np.mgrid[0:n, 0:n]
    joint = np.minimum(np.minimum(x % 512, 511 - x % 512), np.minimum(y % 512, 511 - y % 512)) < 1.5
    joint = cv2.GaussianBlur(joint.astype(np.float32), (0, 0), .8)
    save("Terrazzo", rgb * (1 - .42 * joint[..., None]), .66 - .5 * joint + .08 * (fractal(n, 5, 301) - .5), -joint * 1.6, 1.0)


def modern_rugs():
    def wool(seed, w, h):
        pile = noise(1024, 230, 260, seed)[:h, :w]
        return pile, (.80 + .36 * pile[..., None]) * (.94 + .12 * fractal(1024, 6, seed + 1)[:h, :w, None])

    # Cream wool with a loose charcoal lattice, the kind that sheds for the first five years
    w, h = 1024, 732
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x += (noise(1024, 5, seed=311)[:h, :w] - .5) * 34 + (noise(1024, 70, seed=313)[:h, :w] - .5) * 7
    y += (noise(1024, 5, seed=312)[:h, :w] - .5) * 34 + (noise(1024, 70, seed=314)[:h, :w] - .5) * 7
    line = np.zeros((h, w), np.float32)
    for s in (1, -1):
        d = np.abs((x * .92 + s * y * 1.25) % 236 - 118)
        line = np.maximum(line, np.clip((5.2 - d) / 2, 0, 1))
    line *= .55 + .45 * np.clip(noise(1024, 30, seed=315)[:h, :w] * 3 - .6, 0, 1)
    pile, light = wool(316, w, h)
    save("RugBerber", mix((.86, .83, .77), (.20, .19, .19), line) * light, .05, pile + line * .15, 2.6)

    # Worn bands of colour, brushed sideways
    pile, light = wool(321, w, h)
    a, b, e = (fractal(1024, f, seed, 5, fy=g)[:h, :w] for f, g, seed in ((1.6, 4.5, 322), (1.3, 3.5, 323), (6, 60, 324)))
    img = np.empty((h, w, 3), np.float32)
    img[:] = (.74, .72, .68)
    for field, low, color, full in ((a, .50, (.47, .54, .57), .8), (b, .56, (.83, .80, .74), .9), (1 - a, .565, (.62, .52, .40), .55), (.5 * a + .5 * b, .575, (.24, .29, .34), .8)):
        k = np.clip((field + .22 * (e - .5) - low) * 14, 0, 1) * full * (.75 + .5 * (e - .25))
        img = mix(img, np.broadcast_to(color, img.shape), np.clip(k, 0, 1))
    save("RugAbstract", img * light, .05, pile, 2.4)

    # Flat woven runner, charcoal with cream stripes
    w, h = 1024, 256
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    band = np.minimum(x, w - x)
    img = np.empty((h, w, 3), np.float32)
    img[:] = (.23, .25, .28)
    side = np.minimum(y, h - y)
    for lo, hi, c in ((18, 24, (.80, .76, .68)), (30, 33, (.70, .48, .26))):
        img[(side > lo) & (side < hi)] = c
    for start in (40, 58, 76, 130, 148):
        img[(band > start) & (band < start + 8)] = (.80, .76, .68)
    img[(band > 100) & (band < 118)] = (.70, .48, .26)
    weave = np.sin(x * 1.05) * .5 + np.sin(y * 1.57) * .5
    save("RugRunner", cv2.GaussianBlur(img, (0, 0), .8) * (.93 + .05 * weave[..., None] + .12 * (noise(1024, 200, seed=331)[:h, :w, None] - .5)), .06, weave * .5, 1.5)


def renovation_prints():
    im = Image.new("RGB", (640, 160), (24, 25, 27))
    d = ImageDraw.Draw(im)
    d.text((168, 58), "RESTROOM", (238, 234, 224), font(58), anchor="lm")
    d.text((170, 118), "KNOCK FIRST. WE WILL NOT ANSWER.", (216, 168, 62), font(21), anchor="lm")
    cat_face(d, 84, 86, 44, (238, 234, 224), (24, 25, 27))
    save("PrintRestroom", np.asarray(im, np.float32) / 255, .4)


def fire():
    """Flames for the electric fireplace. They glow, so black stays black."""
    w, h = 512, 256
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    up = 1 - y / h
    turn = (noise(1024, 9, 4, 341)[:h, :w] - .5) * 90 * up
    n1 = sample(noise(512, 11, 3, 342), x + turn, y * 1.2 + 30)
    n2 = sample(noise(512, 26, 6, 343), x + turn * 1.3, y * 1.2)
    side = np.clip(np.minimum(x, w - x) / 70, 0, 1)
    heat = np.clip((.62 * n1 + .5 * n2) * 1.75 * side - up * 1.18 + .12, 0, 1)
    rgb = np.dstack([np.clip(heat * 3.0, 0, 1), np.clip(heat * 1.9 - .22, 0, 1), np.clip(heat * 1.5 - .85, 0, 1)])
    save("Flames", rgb, .2)


def knitwear():
    """What the owner wears: a heather grey T-shirt, navy sweatpants and mustard socks. The cat has contributed."""
    def cat_hair(n, count, longest, seed):
        rng = np.random.default_rng(seed)
        light, dark = np.zeros((n, n), np.uint8), np.zeros((n, n), np.uint8)
        for i in range(count):
            p, a, bend = rng.random(2) * n, rng.uniform(0, 6.28), rng.normal(0, .035)
            pts = [p]
            for _ in range(int(rng.uniform(.35, 1) * longest / 4)):
                a += bend
                pts.append(pts[-1] + 4 * np.array((math.cos(a), math.sin(a))))
            pts = np.array(pts)
            for dx in (-n, 0, n):     # across the edge of the tile and back in on the other side
                for dy in (-n, 0, n):
                    cv2.polylines(light if i % 4 else dark, [np.round((pts + (dx, dy)) * 16).astype(np.int32)], False, int(rng.uniform(110, 230)), 1, cv2.LINE_AA, 4)
        return light.astype(np.float32) / 255, dark.astype(np.float32) / 255

    def knit(n, columns, seed):
        y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n * columns
        x = x + (noise(n, 14, 5, seed) - .5) * 1.6
        loop = np.abs(np.sin(x * np.pi))
        return loop ** .7 * (.72 + .28 * np.abs(np.sin((y * 1.25 + (x % 1 - .5).__abs__() * .9) * np.pi)))

    n = 1024
    k = knit(n, 300, 401)
    heather = .6 * noise(n, 330, 150, 402) + .4 * noise(n, 160, 70, 403)
    rgb = np.array((.565, .580, .595)) * (.86 + .14 * k + .42 * (heather - .5) + .05 * (fractal(n, 4, 404, 3) - .5))[..., None]
    light, dark = cat_hair(n, 26, 90, 405)
    rgb = mix(mix(rgb, np.full_like(rgb, .90), light * .75), np.full_like(rgb, .07), dark * .7)
    save("Jersey", rgb, .16, k * .5 + .25 * noise(n, 220, seed=406) + .4 * noise(n, 9, 14, 407), .8)
    shirt = rgb

    k = knit(n, 230, 411)
    pill = np.clip((noise(n, 90, seed=412) - .72) * 6, 0, 1)
    rgb = np.array((.128, .158, .235)) * (.78 + .26 * k + .5 * (noise(n, 260, 120, 413) - .5) + .14 * (fractal(n, 4, 414, 3) - .5) + .25 * pill)[..., None]
    light, dark = cat_hair(n, 105, 105, 415)
    rgb = mix(mix(rgb, np.full_like(rgb, .86), light * .72), np.full_like(rgb, .03), dark * .6)
    save("Sweatpants", rgb, .12, k * .9 + .6 * pill + .4 * noise(n, 240, seed=416), 1.3)

    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    rib = .5 + .5 * np.cos(x * 36 * 2 * np.pi)
    stitch = np.abs(np.sin((y * 70 + np.abs((x * 72) % 1 - .5)) * np.pi))
    h = rib * .75 + stitch * .3
    rgb = np.ones(3) * (.62 + .33 * rib + .15 * (stitch - .5) + .28 * (noise(n, 120, seed=421) - .5))[..., None]
    light, dark = cat_hair(n, 14, 90, 422)
    save("Ribbing", mix(mix(rgb, np.ones_like(rgb), light * .8), np.full_like(rgb, .08), dark * .7), .14, h, 1.6)

    # The print on his chest, washed too often. It covers one tile of the jersey, 25 cm, and has the same knit below it.
    w, h = 1024, 1024
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)

    def line(text, size, y, wide):
        f = font(size)
        box = d.textbbox((0, 0), text, font=f)
        word = Image.new("L", (box[2] - box[0] + 8, box[3] - box[1] + 8), 0)
        ImageDraw.Draw(word).text((4 - box[0], 4 - box[1]), text, font=f, fill=255)
        word = word.resize((wide, word.height), Image.LANCZOS)
        im.paste(255, ((w - wide) // 2, y), word)
        return word.height
    line("BOSS", 330, 215, 820)
    line("OF NOBODY", 120, 545, 820)
    d.rectangle((102, 505, 922, 517), fill=255)
    paw = lambda x, y, r: [d.ellipse((x + dx * r - rx * r, y + dy * r - ry * r, x + dx * r + rx * r, y + dy * r + ry * r), fill=255)
                           for dx, dy, rx, ry in ((0, .35, .62, .5), (-.85, -.25, .26, .36), (-.32, -.72, .27, .38), (.32, -.72, .27, .38), (.85, -.25, .26, .36))]
    paw(512, 760, 62)
    cloth = cv2.resize(fractal(1024, 30, 431, 5, .7), (w, h))
    crack = np.clip((np.abs(cv2.resize(fractal(1024, 16, 432, 4, .6), (w, h)) - .5) - .006) / .012, 0, 1)
    ink = np.asarray(im, np.float32) / 255 * np.where((cloth > .62) | (crack < .5), 0, 1)
    ink = cv2.GaussianBlur(ink, (0, 0), 1.0)
    tone = np.array((.86, .845, .80)) * (.86 + .3 * (cloth - .5) + .12 * knit(1024, 300, 401))[..., None]
    # Unity's x points to his right, so on the shirt the text runs the other way. The chest starts at x = -.125 m, y = 1.14 m.
    ink = np.roll(ink[:, ::-1], (-round(1.14 / .25 % 1 * 1024), 512), (0, 1))
    tone = np.roll(tone, (3, 5), (0, 1))
    save("OwnerPrint", mix(shirt, np.ones(3), np.zeros((h, w))) * (1 - ink[..., None]) + tone * ink[..., None], .16 + .16 * ink)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = (wood, fabric, plaster, quartz, tiles, cardboard, rug, prints, house_surfaces, house_prints, new_york_surfaces, new_york_prints,
            herringbone, terrazzo, modern_rugs, renovation_prints, fire, knitwear)
    for job in jobs:   # all of them, or only the ones named on the command line
        if len(sys.argv) < 2 or job.__name__ in sys.argv:
            job()
