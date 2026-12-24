#!/usr/bin/env python3
"""ERĀ · uzorak 01 · „Povratak u stan" — montaža slike (24 fps, 1344x768).

Ulazi (u istom folderu): A.mp4 B.mp4 C.mp4 D.mp4 k5.png k9.png
Izlaz: pic.mp4 (nema zvuka) i cues.json (tačna vremena rezova za miks).
"""
import json
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1344, 768, 24
JP = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
SR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
rng = np.random.default_rng(712)


def clip(path, t0, t1):
    """Kadrovi [t0, t1) kao lista uint8 nizova."""
    n0, n1 = round(t0 * FPS), round(t1 * FPS)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"select='between(n,{n0},{n1 - 1})',scale={W}:{H}", "-vsync", "0",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return list(a)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def cropzoom(img, cx, cy, w):
    """Isečak širine w (px izvora) oko (cx, cy), razmera izlaza, u okviru slike."""
    h = w * H / W
    x0 = min(max(cx - w / 2, 0), img.width - w)
    y0 = min(max(cy - h / 2, 0), img.height - h)
    return np.asarray(img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h)))


def shift(a, dx, dy=0):
    return np.roll(np.roll(a, dx, axis=1), dy, axis=0)


def rgbsplit(a, d):
    return np.stack([shift(a[..., 0], -d), a[..., 1], shift(a[..., 2], d)], -1)


def tear(a, amount, bands=7):
    out = a.copy()
    for _ in range(bands):
        y = int(rng.integers(0, H - 40))
        h = int(rng.integers(6, 60))
        out[y:y + h] = shift(out[y:y + h], int(rng.integers(-amount, amount + 1)))
    return out


def grade(a, gain=(1, 1, 1), sat=1.0, gamma=1.0, lift=0.0):
    f = (a.astype(np.float32) / 255.0) ** gamma
    l = (f * (0.299, 0.587, 0.114)).sum(-1, keepdims=True)
    f = (l + (f - l) * sat) * np.array(gain, np.float32) + lift
    return (np.clip(f, 0, 1) * 255).astype(np.uint8)


# ---------- crtež: ekran 7:08 -> 7:12 ----------
SEG = {"0": "abcdef", "8": "abcdefg", "7": "abc", "1": "bc", "2": "abged"}


def digit(d, ch, x, y, w, h, t, col, skew):
    pts = {"a": ((0, 0), (w, 0)), "b": ((w, 0), (w, h / 2)), "c": ((w, h / 2), (w, h)),
           "d": ((0, h), (w, h)), "e": ((0, h / 2), (0, h)), "f": ((0, 0), (0, h / 2)),
           "g": ((0, h / 2), (w, h / 2))}
    for s in SEG[ch]:
        (x0, y0), (x1, y1) = pts[s]
        g = t * 0.32
        if y0 == y1:
            x0, x1 = x0 + g, x1 - g
        else:
            y0, y1 = y0 + g, y1 - g
        d.line([(x + x0 - skew * y0, y + y0), (x + x1 - skew * y1, y + y1)], fill=col, width=int(t))


def clock_plates():
    """k9 (sat 7:08, ekran 7:12) i varijanta gde i ekran pokazuje 7:08."""
    k = Image.open("k9.png").convert("RGB")
    s = k.width / 1100.0
    late = k
    a = np.asarray(k).astype(np.float32)
    x0, x1, y0, y1 = [int(v * s) for v in (572, 662, 146, 236)]
    patch = a[y0:y1, x0:x1].copy()
    n, m = patch.shape[:2]
    u = np.linspace(0, 1, m)[None, :, None]
    v = np.linspace(0, 1, n)[:, None, None]
    # glatko popunjavanje ekrana iz ivica isečka (Coons)
    T, B, L, R = patch[:1], patch[-1:], patch[:, :1], patch[:, -1:]
    fill = ((1 - v) * T + v * B + (1 - u) * L + u * R
            - ((1 - u) * (1 - v) * patch[0, 0] + u * (1 - v) * patch[0, -1]
               + (1 - u) * v * patch[-1, 0] + u * v * patch[-1, -1]))
    a[y0:y1, x0:x1] = fill
    base = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    lay = Image.new("L", base.size, 0)
    d = ImageDraw.Draw(lay)
    for i, ch in enumerate("08"):
        digit(d, ch, (588 + i * 34) * s, 163 * s, 21 * s, 52 * s, 7 * s, 255, -0.09)
    core = np.asarray(lay.filter(ImageFilter.GaussianBlur(0.9 * s))).astype(np.float32)[..., None] / 255
    glow = np.asarray(lay.filter(ImageFilter.GaussianBlur(7 * s))).astype(np.float32)[..., None] / 255
    b = np.asarray(base).astype(np.float32)
    b = b + glow * np.array((20, 120, 60)) * 0.9
    b = b * (1 - core) + core * np.array((176, 255, 204))
    early = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8))
    g = dict(gain=(0.60, 0.74, 0.66), sat=0.82, gamma=1.22)
    return [Image.fromarray(grade(np.asarray(p), **g)) for p in (early, late)]


# ---------- sklapanje ----------
class Rola:
    """Kadrovi idu pravo u međufajl bez gubitaka (ceo uzorak ne staje u memoriju)."""

    def __init__(self, path):
        self.n = 0
        self.p = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
             "-r", str(FPS), "-i", "-", "-c:v", "libx264rgb", "-preset", "ultrafast", "-qp", "0", path],
            stdin=subprocess.PIPE)

    def __len__(self):
        return self.n

    def append(self, f):
        self.p.stdin.write(np.ascontiguousarray(f).tobytes())
        self.n += 1

    def extend(self, fs):
        for f in fs:
            self.append(f)

    def close(self):
        self.p.stdin.close()
        self.p.wait()


frames, cues = Rola("rola.mkv"), {}


def mark(name):
    cues[name] = round(len(frames) / FPS, 3)


def add(fs, name=None):
    if name:
        mark(name)
    frames.extend(fs)


# A: hodnik -> vrata -> soba
add(clip("A.mp4", 0, 6.0833), "vrata")
add(clip("A.mp4", 6.0833, 9.0833), "prag")
add(clip("A.mp4", 9.0833, 13.6), "soba")

# B: pogled koji izbegava pod; topla senka = sećanje
add(clip("B.mp4", 0, 4.1667), "oci")
add(clip("B.mp4", 4.1667, 6.4), "senka_topla")

# K5 (ogledalski okrenuta): hladna senka = sada; izvlačenje otkriva šal i šolju
k5 = Image.open("k5.png").convert("RGB").transpose(Image.FLIP_LEFT_RIGHT)
wfull = min(k5.width, k5.height * W / H)
sil = 0.35 * k5.width
mark("senka_hladna")
N = round(4.4 * FPS)
for i in range(N):
    e = ease((i / FPS - 0.5) / 3.2)
    w = 0.60 * wfull + e * (0.985 - 0.60) * wfull
    cx = (sil - 0.12 * w) * (1 - e) + (k5.width / 2) * e
    cy = 0.50 * k5.height
    f = cropzoom(k5, cx, cy, w)
    flick = 1.0 - 0.05 * (np.sin(i * 0.9) > 0.86)
    frames.append(np.clip(f * flick, 0, 255).astype(np.uint8))

# C1: ruke „na trojke" (svaki crtež stoji 3 kadra), pa stop-kadar 1 s koji klizi ulevo
c1 = clip("C.mp4", 0.0, 28 / 24)
mark("ruke")
for f in c1:
    frames.extend([f, f, f])
hold = c1[-1]
mark("stop_kadar")
for i in range(FPS):
    dx = -int(46 * ease(i / 14))
    f = shift(hold, dx)
    if dx:
        f[:, W + dx:] = (f[:, W + dx:] * 0.12).astype(np.uint8)
    split = 9 if i in (3, 4, 5, 13, 14, 20) else 3
    f = rgbsplit(f, split)
    if i in (4, 5, 13, 21, 22):
        f = tear(f, 70)
    frames.append(f)

# C2: slom
add(clip("C.mp4", 4.55, 9.35), "slom")

# K9: 7:08 / 7:08 -> 7:08 / 7:12
early, late = clock_plates()
S9 = early.width / 1100.0
mark("satovi")
N = round(2.9 * FPS)
flip = round(1.35 * FPS)
for i in range(N):
    w = (770 - 36 * i / N) * S9
    p = early if i < flip else late
    f = cropzoom(p, 552 * S9, 300 * S9, w)
    if flip - 2 <= i < flip + 3:
        f = tear(rgbsplit(f, 14), 110, 9)
    frames.append(f)
    if i == flip:
        mark("skok_4min")

# C3: lice, osmeh, crveno oko; zadnji kadar se drži uz spori ulaz
c3 = clip("C.mp4", 10.0, 15.0)
add(c3, "osmeh")
last = Image.fromarray(c3[-1])
mark("drzi_osmeh")
for i in range(round(1.7 * FPS)):
    f = c3[-1] if i % 5 else grade(c3[-1], gain=(1.05, 0.98, 0.98))
    frames.append(f)

# D: dodir, hodnik se udvaja, svetla se gase
d = clip("D.mp4", 0.0, 12.2)
dcut = round(4.7083 * FPS)
mark("vrata_senka")
g1 = dict(gain=(0.80, 0.80, 0.66), sat=0.74, gamma=1.34)
gd = []
while d:
    gd.append(grade(d.pop(0), **g1))
touch = round(1.25 * FPS)
for i, f in enumerate(gd):
    if i == touch:
        mark("dodir")
    if i == dcut:
        mark("hodnik")
    if touch <= i < touch + 6:
        f = rgbsplit(f, 12 - 2 * (i - touch))
    if dcut <= i < dcut + 72 and i >= 8:
        # odjek slike: isti kadar koji kasni, sve slabiji
        k = 0.42 * (1 - (i - dcut) / 72)
        lag = gd[max(dcut, i - 8)]
        f = np.maximum(f, (shift(lag, 26) * k).astype(np.uint8))
    frames.append(f)

# rez u crno, tišina
black = np.zeros((H, W, 3), np.uint8)
mark("crno")
frames.extend([black] * round(1.5 * FPS))


# naslov
def title():
    im = Image.new("RGB", (W, H), (4, 6, 5))
    dr = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(JP, 150)
    f2 = ImageFont.truetype(SR, 25)
    t = "エラー"
    w = dr.textlength(t, font=f1)
    dr.text(((W - w) / 2, 236), t, font=f1, fill=(206, 226, 190))
    t2 = "E  R  Ā"
    w = dr.textlength(t2, font=f2)
    dr.text(((W - w) / 2, 424), t2, font=f2, fill=(150, 168, 128))
    f3 = ImageFont.truetype(SR, 19)
    t3 = "uzorak 01 · Povratak u stan · epizoda 1"
    w = dr.textlength(t3, font=f3)
    dr.text(((W - w) / 2, 474), t3, font=f3, fill=(112, 124, 100))
    return np.asarray(im)


tt = title()
glow = np.asarray(Image.fromarray(tt).filter(ImageFilter.GaussianBlur(14))).astype(np.float32)
tt = np.clip(tt.astype(np.float32) + glow * np.array((0.25, 0.6, 0.35)), 0, 255).astype(np.uint8)
mark("naslov")
N = round(3.4 * FPS)
for i in range(N):
    f = tt
    if i in (0, 2, 3, 30, 31):
        f = tear(rgbsplit(tt, 10), 60)
    if i in (1, 4):
        f = black
    frames.append(f)
mark("kraj")
frames.close()

# ---------- titlovi ----------
SUBS = [
    (cues["prag"] + 2.0, cues["prag"] + 4.5, "ただいま…", "Kod kuće sam…"),
    (cues["ruke"] + 1.55, cues["stop_kadar"] + 0.35, "嘘だろ…", "Ovo je laž…"),
    (cues["slom"] + 0.4, cues["slom"] + 2.1, "嘘だろ…", "Ovo je laž…"),
    (cues["osmeh"] + 3.0, cues["osmeh"] + 6.6, "ルールなんて、最初からなかったんだ。",
     "Pravila ionako nikad nisu ni postojala."),
]
if len(sys.argv) > 1:  # vremena titlova iz miksa: [[t0, t1], ...]
    for i, (a, b) in enumerate(json.load(open(sys.argv[1]))):
        SUBS[i] = (a, b) + SUBS[i][2:]


def subplate(jp, sr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    f1, f2 = ImageFont.truetype(JP, 25), ImageFont.truetype(SR, 30)
    for t, f, y, c in ((jp, f1, 654, (214, 222, 196, 255)), (sr, f2, 690, (246, 246, 238, 255))):
        w = dr.textlength(t, font=f)
        dr.text(((W - w) / 2, y), t, font=f, fill=c, stroke_width=3, stroke_fill=(8, 10, 9, 235))
    return np.asarray(im).astype(np.float32)


plates = [(a, b, subplate(jp, sr)) for a, b, jp, sr in SUBS]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vig = 1 - 0.20 * np.clip(((xx / W - .5) ** 2 + (yy / H - .5) ** 2) * 2.0, 0, 1)[..., None]
grain = [rng.normal(0, 4.2, (H, W, 1)).astype(np.float32) for _ in range(8)]

enc = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
     "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
     "-pix_fmt", "yuv420p", "pic.mp4"], stdin=subprocess.PIPE)
blk0, blk1 = round(cues["crno"] * FPS), round(cues["naslov"] * FPS)
src = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "rola.mkv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
for i in range(len(frames)):
    f = np.frombuffer(src.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3)
    if not blk0 <= i < blk1:
        x = f.astype(np.float32) * vig + grain[(i // 2) % 8]
        t = i / FPS
        for a, b, p in plates:
            if a <= t < b:
                al = p[..., 3:] / 255 * min(1, (t - a) / 0.12, (b - t) / 0.12)
                x = x * (1 - al) + p[..., :3] * al
        f = np.clip(x, 0, 255).astype(np.uint8)
    enc.stdin.write(f.tobytes())
enc.stdin.close()
enc.wait()
json.dump(cues, open("cues.json", "w"), indent=1)
print(json.dumps(cues, indent=1), len(frames) / FPS)
