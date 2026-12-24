#!/usr/bin/env python3
"""ERĀ · uzorak 01 · „Povratak u stan" · VERZIJA 2 — montaža slike (24 fps, 1344x768).

Ulazi (u istom folderu):
  snimci   A.mp4 B.mp4 C.mp4 D.mp4
  crteži   k9.png leze.png oko_strah.png mandarine.png klek.png dodir_ruka.png
           dlan.png okret.png trzaj.png cerenje.png oko_crveno.png
Izlaz: pic.mp4 (bez zvuka) i cues.json (vremena rezova + svaki glitch, udar i mrak za miks).

Pokretanje: uzorak01_montaza.py [subs.json]
"""
import json
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1344, 768, 24
JP = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
SR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
rng = np.random.default_rng(712)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


# ---------- čitanje ----------
def clip(path, t0, t1, brzina=1.0):
    """Kadrovi [t0, t1) kao lista uint8 nizova; brzina > 1 preskače kadrove (nema stapanja)."""
    n0, n1 = round(t0 * FPS), round(t1 * FPS)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"select='between(n,{n0},{n1 - 1})',scale={W}:{H}", "-vsync", "0",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    n = int(len(a) / brzina)
    return [a[min(int(i * brzina), len(a) - 1)] for i in range(n)]


def crtez(ime):
    """Crtež isečen na odnos 7:4, isti kao snimci."""
    im = Image.open(f"{ime}.png").convert("RGB")
    w = min(im.width, im.height * W / H)
    h = w * H / W
    x, y = (im.width - w) / 2, (im.height - h) / 2
    return im.crop((round(x), round(y), round(x + w), round(y + h)))


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def zum(im, cx, cy, w):
    """Isečak: cx, cy, w kao udeo slike (0-1)."""
    ww = min(w, 1.0) * im.width
    hh = ww * H / W
    x0 = min(max(cx * im.width - ww / 2, 0), im.width - ww)
    y0 = min(max(cy * im.height - hh / 2, 0), im.height - hh)
    return np.asarray(im.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + ww, y0 + hh)))


# ---------- obrada ----------
def u8(x):
    return np.clip(x, 0, 255).astype(np.uint8)


def svetlo(a, k):
    return u8(a.astype(np.float32) * k)


def shift(a, dx, dy=0):
    return np.roll(np.roll(a, int(dx), axis=1), int(dy), axis=0)


def drhtaj(a, s):
    """Trzaj cele slike; ivica se popunjava ogledalski da ne ostane crn rub."""
    dx, dy = rng.uniform(-s, s, 2)
    m = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(a, m, (W, H), borderMode=cv2.BORDER_REFLECT)


def rgbsplit(a, d):
    return np.stack([shift(a[..., 0], -d), a[..., 1], shift(a[..., 2], d)], -1)


def tear(a, amount, bands=7, hmax=60):
    out = a.copy()
    for _ in range(bands):
        y = int(rng.integers(0, H - 40))
        h = int(rng.integers(6, hmax))
        out[y:y + h] = shift(out[y:y + h], int(rng.integers(-amount, amount + 1)))
    return out


def grade(a, gain=(1, 1, 1), sat=1.0, gamma=1.0, lift=0.0):
    f = (a.astype(np.float32) / 255.0) ** gamma
    l = (f * (0.299, 0.587, 0.114)).sum(-1, keepdims=True)
    f = (l + (f - l) * sat) * np.array(gain, np.float32) + lift
    return (np.clip(f, 0, 1) * 255).astype(np.uint8)


def blokovi(a, b, n, vel=64):
    """Kao oštećen video: blokovi iz slike b ostaju zalepljeni preko a, pomereni."""
    out = a.copy()
    for _ in range(n):
        w = int(rng.integers(1, 6)) * vel // 2
        h = int(rng.integers(1, 3)) * vel // 2
        x, y = int(rng.integers(0, W - w)), int(rng.integers(0, H - h))
        sx = min(max(x + int(rng.integers(-90, 91)), 0), W - w)
        sy = min(max(y + int(rng.integers(-24, 25)), 0), H - h)
        out[y:y + h, x:x + w] = b[sy:sy + h, sx:sx + w]
    return out


def sortiraj(a, n=10):
    """Pikseli u nekoliko traka se slože po svetlini: slika curi u stranu."""
    out = a.copy()
    for _ in range(n):
        y, h = int(rng.integers(0, H - 24)), int(rng.integers(3, 22))
        x0 = int(rng.integers(0, W // 2))
        x1 = x0 + int(rng.integers(W // 6, W // 2))
        s = out[y:y + h, x0:x1]
        k = np.argsort(s.sum(-1), axis=1)
        out[y:y + h, x0:x1] = np.take_along_axis(s, k[..., None], 1)
    return out


def traka(a, y, h=46, k=0.55):
    """Traka smetnji koja putuje preko slike kao na staroj kaseti."""
    out = a.astype(np.float32)
    y0, y1 = max(0, int(y)), min(H, int(y + h))
    if y1 > y0:
        s = rng.integers(0, 255, (y1 - y0, W // 6, 1)).repeat(6, 1)[:, :W]
        s = np.concatenate([s, s[:, :W - s.shape[1]]], 1)
        m = np.sin(np.linspace(0, np.pi, y1 - y0))[:, None, None] * k
        z = shift(out[y0:y1], 38)
        out[y0:y1] = z * (1 - m) + s * m
    return u8(out)


def topljenje(a, jacina, faza=0.0):
    """Kolone klize naniže svaka svojom brzinom: lice se topi."""
    x = np.arange(W, dtype=np.float32)
    d = (np.sin(x * .021 + faza) + .6 * np.sin(x * .053 + 1.7 + faza * 1.3) + .4 * np.sin(x * .131 + faza * 2)) / 2
    d = np.clip(d + .25, 0, None) * jacina
    my = YY - d[None, :] * (YY / H) ** 1.2
    return cv2.remap(a, XX, my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def razvuci(a, cx, cy, rx, ry, s, dizi):
    """Lokalno razvlači usta u širinu i diže uglove."""
    u, v = (XX - cx) / rx, (YY - cy) / ry
    m = np.clip(1 - (u * u + v * v), 0, 1) ** 1.5
    mx = cx + (XX - cx) * (1 - s * m)
    my = YY + dizi * np.abs(u) ** 1.4 * m
    return cv2.remap(a, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def talas(a, cx, cy, t, amp=11, R=520, lam=62.0):
    """Krugovi kao na vodi oko tačke dodira (t u sekundama)."""
    dx, dy = XX - cx, YY - cy
    r = np.sqrt(dx * dx + dy * dy) + 1e-3
    front = 560 * t
    m = np.exp(-r / R) * np.clip((front - r) / 60, 0, 1) * np.exp(-t * .7)
    d = amp * np.sin(2 * np.pi * (r / lam - t * 3.1)) * m
    out = cv2.remap(a, (XX + dx / r * d).astype(np.float32), (YY + dy / r * d).astype(np.float32),
                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    sjaj = np.clip(d / amp, 0, 1)[..., None] * 26
    return u8(out.astype(np.float32) + sjaj)


def ljuljanje(a, faza, k=.16):
    """Svetlo sijalice koja se njiše: jedna strana svetli, druga tone."""
    g = 1 + k * np.sin(faza) * (XX / W - .5) * 2
    return u8(a.astype(np.float32) * g[..., None])


# ---------- izgled sećanja ----------
_n = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 26)
_n /= np.abs(_n).max()
_n2 = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 5)
_n2 /= np.abs(_n2).max()
_rub = np.maximum(np.abs(XX / W - .5), np.abs(YY / H - .5) * .98) * 2
IVICA = np.clip((_rub + _n * .12 + _n2 * .04 - .93) / .11, 0, 1)
OVAL = np.clip(((XX / W - .5) ** 2 + (YY / H - .5) ** 2) * 2.6, 0, 1)[..., None]
KRIVA = np.stack([np.interp(np.arange(256), (0, 60, 128, 200, 255), c) for c in
                  ((14, 78, 176, 240, 255), (8, 50, 134, 216, 247), (5, 24, 74, 158, 212))], -1).astype(np.float32)


def secanje(a, i, ivica=True, ton=.86, bloom=.62, nagorelo=0.0):
    """Isprana, topla, meka slika sa nagorelim ivicama. `nagorelo` 0-1 pojede kadar od ivica."""
    j = i // 3                                             # sećanje se kreće „na trojke"
    r = np.random.default_rng(900 + j)
    dx, dy = r.uniform(-2.5, 2.5, 2)
    a = cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    f = a.astype(np.float32)
    s = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    mek = cv2.resize(cv2.GaussianBlur(s, (0, 0), 1.6), (W, H))
    f = f * (.62 - .4 * OVAL) + mek * (.38 + .4 * OVAL)
    l = np.clip((f * (0.299, 0.587, 0.114)).sum(-1) * 1.12 + 6, 0, 255).astype(np.uint8)
    f = f * (1 - ton) + KRIVA[l] * ton
    sj = np.clip(cv2.resize(cv2.GaussianBlur(np.clip(s - 105, 0, 255), (0, 0), 13), (W, H)), 0, 255)
    f = f + sj * bloom * np.array((1.0, .88, .62), np.float32)
    f *= 1 + r.uniform(-.055, .055)
    if ivica:
        m = np.clip(IVICA + np.clip((_rub + _n * .5 + _n2 * .12 - (1.25 - 1.5 * nagorelo)) / .10, 0, 1) * (nagorelo > 0),
                    0, 1)[..., None]
        zar = (np.clip(m * (1 - m) * 4, 0, 1)) * np.array((214, 128, 52), np.float32) * .30
        f = f * (1 - m) + np.array((12, 6, 3), np.float32) * m + zar
    for _ in range(2):                                     # ogrebotine i prašina
        x = int(r.integers(20, W - 20))
        f[:, x:x + 1] = f[:, x:x + 1] * .6 + 235 * .4
    for _ in range(9):
        cv2.circle(f, (int(r.integers(0, W)), int(r.integers(0, H))), int(r.integers(1, 4)),
                   (30, 18, 8) if r.random() < .5 else (255, 240, 200), -1)
    return u8(f)


# ---------- ekran 7:08 -> 7:12 ----------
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
    a = np.asarray(k).astype(np.float32)
    x0, x1, y0, y1 = [int(v * s) for v in (572, 662, 146, 236)]
    patch = a[y0:y1, x0:x1].copy()
    n, m = patch.shape[:2]
    u = np.linspace(0, 1, m)[None, :, None]
    v = np.linspace(0, 1, n)[:, None, None]
    T, B, L, R = patch[:1], patch[-1:], patch[:, :1], patch[:, -1:]
    a[y0:y1, x0:x1] = ((1 - v) * T + v * B + (1 - u) * L + u * R
                       - ((1 - u) * (1 - v) * patch[0, 0] + u * (1 - v) * patch[0, -1]
                          + (1 - u) * v * patch[-1, 0] + u * v * patch[-1, -1]))
    base = Image.fromarray(u8(a))
    lay = Image.new("L", base.size, 0)
    d = ImageDraw.Draw(lay)
    for i, ch in enumerate("08"):
        digit(d, ch, (588 + i * 34) * s, 163 * s, 21 * s, 52 * s, 7 * s, 255, -0.09)
    core = np.asarray(lay.filter(ImageFilter.GaussianBlur(0.9 * s))).astype(np.float32)[..., None] / 255
    glow = np.asarray(lay.filter(ImageFilter.GaussianBlur(7 * s))).astype(np.float32)[..., None] / 255
    b = np.asarray(base).astype(np.float32) + glow * np.array((20, 120, 60)) * 0.9
    b = b * (1 - core) + core * np.array((176, 255, 204))
    g = dict(gain=(0.60, 0.74, 0.66), sat=0.82, gamma=1.22)
    return [Image.fromarray(grade(np.asarray(p), **g)) for p in (Image.fromarray(u8(b)), k)]


# ---------- kartice sa tekstom (kao međunaslovi u serijama iz 90-ih) ----------
def kartica(jp, sr, boja=(232, 232, 220), velicina=230):
    f = ImageFont.truetype(JP, velicina)
    d0 = ImageDraw.Draw(Image.new("L", (8, 8)))
    b = d0.textbbox((0, 0), jp, font=f)
    im = Image.new("L", (b[2] - b[0] + 40, b[3] - b[1] + 40), 0)
    ImageDraw.Draw(im).text((20 - b[0], 20 - b[1]), jp, font=f, fill=255, stroke_width=3, stroke_fill=255)
    im = im.resize((int(im.width * .86), int(im.height * 1.32)), Image.LANCZOS)
    pl = Image.new("RGB", (W, H), (5, 5, 6))
    pl.paste(Image.new("RGB", im.size, boja), ((W - im.width) // 2, (H - im.height) // 2 - 34), im)
    d = ImageDraw.Draw(pl)
    g = ImageFont.truetype(SR, 30)
    d.text(((W - d.textlength(sr, font=g)) / 2, 690), sr, font=g, fill=(246, 246, 238))
    return np.asarray(pl)


# ---------- sklapanje ----------
class Rola:
    """Kadrovi idu pravo u međufajl bez gubitaka (ceo uzorak ne staje u memoriju)."""

    def __init__(self, path):
        self.n, self.zadnji = 0, None
        self.p = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
             "-r", str(FPS), "-i", "-", "-c:v", "libx264rgb", "-preset", "ultrafast", "-qp", "0", path],
            stdin=subprocess.PIPE)

    def __len__(self):
        return self.n

    def append(self, f):
        self.p.stdin.write(np.ascontiguousarray(f).tobytes())
        self.zadnji = f
        self.n += 1

    def extend(self, fs):
        for f in fs:
            self.append(f)

    def close(self):
        self.p.stdin.close()
        self.p.wait()


frames, cues, EV = Rola("rola.mkv"), {}, []
CRNO = np.zeros((H, W, 3), np.uint8)
BELO = np.full((H, W, 3), (255, 246, 222), np.uint8)


def mark(name):
    cues[name] = round(len(frames) / FPS, 3)


def ev(vrsta, jacina=1.0):
    """Događaj koji miks mora da pogodi u kadar."""
    EV.append([round(len(frames) / FPS, 3), vrsta, jacina])


def add(fs, name=None):
    if name:
        mark(name)
    frames.extend(fs)


def mrak(n, k=0.0, izvor=None):
    ev("mrak", n / FPS)
    frames.extend([CRNO if izvor is None else svetlo(izvor, k)] * n)


def glitch(a, b, j):
    """Jedan pokvaren kadar jačine j (0-1): a je slika, b je ono što probija ispod."""
    f = blokovi(a, b, int(4 + 26 * j))
    f = tear(f, int(20 + 150 * j), int(3 + 9 * j), int(24 + 70 * j))
    f = rgbsplit(f, int(3 + 17 * j))
    return sortiraj(f, int(2 + 12 * j)) if j > .45 else f


# == 1. ULAZAK ==============================================================
add(clip("A.mp4", 0.9, 6.0833, 1.28), "vrata")
add(clip("A.mp4", 6.0833, 9.0833, 1.22), "prag")

mark("soba")
s = clip("A.mp4", 9.0833, 11.75)
treper = {30: .62, 31: .5, 32: .9, 44: .55, 45: .38, 46: .82, 47: .45, 54: .4, 55: .25, 56: .5}
for i, f in enumerate(s):
    if i in (30, 44, 54):
        ev("treper", .6)
    if i >= 58:
        f = svetlo(f, .16)
    frames.append(svetlo(f, treper[i]) if i in treper else f)

mark("oci")
for i, f in enumerate(clip("B.mp4", 1.1, 3.6, 1.3)):
    puls = 1 + .10 * np.exp(-((i % 15) / 3.2))             # lice „bije" sa srcem
    f = svetlo(f, puls * (.62 if i in (20, 21, 33) else 1))
    frames.append(drhtaj(f, .6 + 2.6 * i / 46))

# == 2. SENKA NA PODU =======================================================
leze = crtez("leze")
mrak(6)
for n0, n1, w in ((2, 5, .50), (3, 4, .54), (2, 7, .50)):  # sijalica pokušava da upali
    ev("varnica", .8)
    f = zum(leze, .36, .47, w)
    frames.extend([svetlo(f, .72)] * n0)
    mrak(n1)
mark("senka")
ev("udar", 1.0)
N = round(3.1 * FPS)
for i in range(N):
    e = 1 - (1 - min(i / (2.1 * FPS), 1)) ** 3             # brz trzaj unazad pa smirivanje
    f = zum(leze, .36 + .14 * e, .47 + .03 * e, .50 + .50 * e)
    f = ljuljanje(f, i * .17, .15)
    k = 1.25 - .25 * min(i / 5, 1)
    if i in (41, 42, 58):
        k *= .6
    f = svetlo(f, k)
    frames.append(drhtaj(f, 7 * np.exp(-i / 4)) if i < 14 else f)

# bljesak: kakva je bila (izgled sećanja), pa nazad na pod
mark("bljesak")
ev("blic", .7)
topla = clip("B.mp4", 4.1667, 5.0)
frames.append(BELO)
for i in range(15):
    frames.append(secanje(topla[i], i, ivica=False, ton=.5, bloom=.5))
frames.append(BELO)
mark("saka")
ev("udar", .55)
for i in range(round(.95 * FPS)):
    f = zum(leze, .235, .56, .40 - .05 * i / 22)
    frames.append(ljuljanje(grade(f, gain=(.86, .95, .98), sat=.7), i * .2 + 2, .12))

mark("oko")
oko = crtez("oko_strah")
ev("udah", 1.0)
N = round(1.0 * FPS)
for i in range(N):
    e = ease(i / 15)
    f = zum(oko, .50, .47, 1.0 - .46 * e)
    frames.append(drhtaj(f, 1.5 + 5 * e))

mark("mandarine")
ev("pad", 1.0)
man = crtez("mandarine")
N = round(1.25 * FPS)
for i in range(N):
    f = zum(man, .5, .52, .90 + .10 * ease(i / N))
    d = np.exp(-i / 4.5)
    if i < 5:                                              # razmaz pri udaru
        k = 2 * (11 - 2 * i) + 1
        f = cv2.filter2D(f, -1, np.ones((k, 1), np.float32) / k)
    f = drhtaj(f, 16 * d) if d > .05 else f
    frames.append(f)

mark("klek")
ev("udar", .8)
klek = crtez("klek")
N = round(3.5 * FPS)
for i in range(N):
    e = ease(i / (N * .92))
    f = zum(klek, .60 - .10 * e, .36 + .14 * e, .56 + .44 * e)
    f = ljuljanje(f, i * .15, .26)
    k = 1.12
    if i in (50, 51, 66):
        k = .55
    frames.append(svetlo(f, k))

# == 3. KUTIJA I SLOM =======================================================
mark("ruke")
c1 = clip("C.mp4", 0.0, 28 / 24)
for i in range(17):
    f = c1[int(i * 27 / 16)]
    frames.extend([f, f])
mark("stop_kadar")
ev("glitch", 1.0)
hold = c1[-1]
for i in range(15):
    f = shift(hold, -int(46 * ease(i / 9)))
    frames.append(glitch(f, zum(klek, .5, .5, 1.0), .75) if i in (2, 3, 7, 8, 13, 14) else rgbsplit(f, 4))

# plač; ono što je dodirnuo počinje da probija ispod slike
mark("slom")
d1 = clip("D.mp4", 0.0, 1.9)
s2 = clip("C.mp4", 4.55, 8.6, 1.25)
prob = {30: 2, 31: 2, 49: 1, 50: 1, 51: 1, 62: 1, 63: 1, 64: 1, 65: 1}
for i, f in enumerate(s2):
    if i in (30, 49, 62):
        ev("proboj", .5 + i / 130)
    if i in prob:
        g = secanje(d1[24 + (i % 5)], i, ton=.75)
        f = glitch(g, f, .3 + i / 200)
    elif i in (29, 32, 48, 52, 61, 66, 71, 74):
        f = glitch(f, secanje(d1[24], i), .22 + i / 180)
    if i >= len(s2) - 9:                                   # pregoreva u belo: vrata ka sećanju
        k = (i - len(s2) + 10) / 9
        f = u8(f.astype(np.float32) * (1 - k * .8) + BELO * k * .95)
    frames.append(f)

# == 4. SEĆANJE: DODIR ======================================================
mark("secanje")
ev("secanje", 1.0)
hx, hy = 640, 346
for i, f in enumerate(d1[5:29]):
    f = d1[5 + 3 * (i // 3)]
    g = secanje(f, i)
    k = max(0, 1 - i / 9)
    frames.append(u8(g.astype(np.float32) * (1 - k) + BELO * k))
mark("dodir")
ev("dodir", 1.0)
stop = d1[30]
for i in range(17):
    frames.append(secanje(talas(stop, hx, hy, i / FPS + .04, 15), i + 40))
# isti pokret tri puta, svaki put bliže: zapelo mu je u glavi
im = [Image.fromarray(x) for x in d1]
for n, w in enumerate((.74, .52, .36)):
    ev("glitch", .35 + .15 * n)
    ev("dodir", .5 + .15 * n)
    for i in range(9 - n):
        f = zum(im[21 + int(i * 1.3)], hx / W, hy / H, w)
        f = secanje(f, i + 60 + 10 * n)
        frames.append(glitch(f, CRNO, .35) if i == 0 else f)
mark("dodir_blizu")
ev("dodir", 1.2)
dr = crtez("dodir_ruka")
N = round(1.55 * FPS)
for i in range(N):
    f = zum(dr, .50, .52, .94 - .24 * ease(i / N))

    f = talas(f, W * .50, H * .53, i / FPS + .06, 13, 640, 74)
    lag = .34 * np.sin(min(i / 20, 1) * np.pi)
    f = np.maximum(svetlo(shift(f, -34), lag + .3), f) if lag > .03 else f
    frames.append(secanje(f, i + 100, ivica=False, ton=.35, bloom=.30))

mark("shvata")                                             # rez na njega: oko sada, hladno
ev("udah", .8)
for i in range(8):
    frames.append(drhtaj(zum(oko, .50, .47, .60 - .02 * i), 3))
mark("kartica1")
ev("kartica", 1.0)
k1 = kartica("触った", "Dodirnuo sam ga.")
for i in range(17):
    frames.append(glitch(k1, CRNO, .3) if i in (0, 1) else k1)

mark("hodnik")
ev("secanje", .7)
d2 = clip("D.mp4", 4.75, 11.7, 2.05)
N = len(d2)
for i in range(N):
    f = d2[3 * (i // 3)] if i < N * .45 else d2[i]
    if i > 6:                                              # zakasneli odraz: vreme se razdvaja
        lag = d2[max(0, i - 7)]
        f = np.maximum(f, svetlo(shift(lag, 30), .45 * (1 - i / N)))
    f = talas(f, 593, 484, (i % 26) / FPS + .1, 9, 420, 58)
    g = secanje(f, i + 200, ton=.80 - .25 * i / N, nagorelo=.55 * max(0, i / N - .35))
    frames.append(glitch(g, f, .5) if i in (N - 4, N - 2, N - 1) else g)
ev("glitch", .8)

# == 5. ČETIRI MINUTA =======================================================
early, late = clock_plates()
mark("satovi")
S9 = early.width / 1100.0
N, flip = round(1.95 * FPS), round(.95 * FPS)
for i in range(N):
    p = early if i < flip else late
    f = zum(p, 552 * S9 / p.width, 300 * S9 / p.height, (740 - 60 * i / N) / 1100)
    if i == flip:
        mark("skok_4min")
        ev("glitch", .9)
    if flip - 2 <= i < flip + 3:
        f = glitch(f, CRNO, .8)
    frames.append(f)
mark("kartica2")
ev("kartica", .8)
k2 = kartica("四分間", "Četiri minuta.")
for i in range(17):
    frames.append(glitch(k2, CRNO, .3) if i in (0, 1) else k2)

# == 6. OTKRIĆE =============================================================
mark("dlan")
ev("dlan", 1.0)
dl = crtez("dlan").transpose(Image.FLIP_LEFT_RIGHT)          # ista, desna ruka kojom je dodirnuo
N = round(2.75 * FPS)
for i in range(N):
    e = ease(i / N)
    f = grade(zum(dl, .47 - .04 * e, .46, .98 - .22 * e), gain=(1.25, 1.22, 1.16), gamma=.88)
    f = talas(f, W * .42, H * .32, i / FPS + .02, 7 + 6 * e, 600, 66)
    if i > 26:                                             # šaka kasni sama za sobom
        k = .5 * ease((i - 26) / 24)
        f = np.maximum(f, svetlo(shift(f, int(26 + 40 * k)), k))
    if i in (40, 41, 55, 56, 57, 63, 64, 65):
        if i in (40, 55, 63):
            ev("glitch", .3 + (i - 40) / 60)
        f = glitch(f, secanje(np.asarray(dr.resize((W, H))), i, ton=.4), .25 + (i - 40) / 50)
    frames.append(drhtaj(f, .8 + 2.2 * e))

# == 7. PREOBRAŽAJ ==========================================================
mark("prelom")                                             # jecaj se lomi u smeh
ev("glitch", .6)
okr, cer, trz, ocr = (crtez(x) for x in ("okret", "cerenje", "trzaj", "oko_crveno"))
p1 = clip("C.mp4", 9.30, 9.875)
red = [0, 2, 4, 6, 5, 3, 5, 7, 9, 8, 6, 8, 10, 12, 11, 9, 11, 12, 10, 12, 13, 13]
for i, n in enumerate(red):
    f = p1[min(n, len(p1) - 1)]
    if i in (4, 5, 9, 10, 14, 15, 20, 21):
        f = glitch(f, zum(cer, .5, .5, 1), .3 + i / 40)
    frames.append(f)

mark("okret")                                              # svaki put kad se svetlo vrati, bliži je
for n, (cx, cy, w, on, off) in enumerate(((.50, .50, 1.0, 21, 7), (.52, .42, .66, 14, 6), (.49, .33, .36, 15, 7))):
    ev("udar", .5 + .2 * n)
    for i in range(on):
        f = zum(okr, cx, cy, w * (1 - .035 * i / on))
        f = grade(f, gain=((1.28, 1.24, 1.16), (1.12, 1.08, 1.0), (.94, .90, .82))[n], gamma=.80 + .08 * n, lift=-.012 * n)
        k = 1.0
        if i in (0, 2):
            k = .5
        if i == on - 3:
            f = glitch(f, zum(okr, .66, .3, .5), .3 + .2 * n)
        frames.append(svetlo(f, k))
    mrak(off)

mark("osmeh")
ev("glitch", .5)
c3 = clip("C.mp4", 10.0, 15.0)
ukupno = round(4.1 * FPS)
niz, t = [], 0.0
while len(niz) < ukupno:                                   # vreme zapinje, vraća se, pa preskače
    n = len(niz)
    if 26 <= n < 36:
        t += -1.6 if (n // 3) % 2 else 1.6
    elif 52 <= n < 64:
        t += -2.4 if (n // 2) % 2 else 2.4
    elif 78 <= n < 90:
        t += -3 if n % 2 else 3
    else:
        t += 1.42
    niz.append(int(min(max(t, 0), len(c3) - 1)))
sub = {37: cer, 38: cer, 66: trz, 67: trz, 84: cer, 85: cer}
for i, n in enumerate(niz):
    f = c3[n]
    e = i / ukupno
    cy = 438 - 41 * min(1, n / 60)
    sirina = 0.0
    if i in (24, 25, 26, 49, 50, 51, 52, 53) or i >= 70:   # usta se razvuku više nego što mogu
        sirina = .16 + .22 * e + .05 * np.sin(i * 2.4)
    if sirina:
        f = razvuci(f, 640, cy, 300, 175, sirina, 26 + 40 * e)
    if i in sub:
        if i in (37, 66, 84):
            ev("glitch", .8)
        f = glitch(zum(sub[i], .5, .45, .86), f, .5)
    elif i in (26, 27, 36, 39, 52, 53, 64, 65, 68, 78, 79, 86, 90, 91):
        if i in (26, 52, 78, 90):
            ev("glitch", .3 + .5 * e)
        f = glitch(f, c3[max(0, n - 30)], .25 + .6 * e)
    elif e > .4:
        f = rgbsplit(f, int(2 + 7 * e))
    if 40 <= i < 60 or i > 74:
        f = traka(f, (i * 23) % (H + 80) - 60)
    frames.append(f)

mark("trzaj")                                              # glava brža od slike
ev("trzaj", 1.0)
N = round(.95 * FPS)
for i in range(N):
    w = .98 - .30 * (i / N)
    a = zum(trz, .5, .45, w)
    d = int((26 + 74 * i / N) * (1 if i % 2 else -1))
    f = (.68 * a + .19 * shift(a, d) + .13 * shift(a, -int(d * .6))).astype(np.uint8)
    f = grade(f, gain=(1.55, 1.46, 1.38), gamma=1.04, lift=-.02)
    frames.append(glitch(f, zum(cer, .5, .45, w), .35 + .5 * i / N) if i % 5 in (3, 4) else drhtaj(f, 9))

mark("cerenje")                                            # sve stane. Gleda pravo u nas.
ev("tisina", 1.0)
N = round(2.35 * FPS)
pre = None
for i in range(N):
    e = i / N
    f = grade(zum(cer, .51, .44, .97 - .33 * ease(e) ** 1.1), gain=(1.36, 1.28, 1.24), gamma=1.05, lift=-.022)
    if e > .42:
        f = topljenje(f, 150 * ((e - .42) / .58) ** 1.6, i * .035)
    if e > .55:
        f = razvuci(f, W * .5, H * .62, 420, 230, .20 * (e - .55) / .45, 40 * (e - .55) / .45)
    f = rgbsplit(f, int(1 + 12 * max(0, e - .35)))
    if i in (15, 16, 29, 30, 38, 39, 44, 45, 48, 49, 51, 52, 53, 54, 55):
        if i in (15, 29, 38, 44, 48, 51):
            ev("glitch", .25 + .7 * e)
        f = glitch(f, pre, .2 + .8 * e)
    pre = f
    frames.append(f)

mark("oko_crveno")
ev("uvir", 1.0)
N = round(1.3 * FPS)
for i in range(N):
    e = (i / (N - 1)) ** 2.3
    w = float(np.exp(np.log(1.0) * (1 - e) + np.log(.075) * e))
    f = zum(ocr, .505, .425, w)
    if i < 5:
        f = glitch(f, zum(cer, .5, .4, .6), .8 - .12 * i)
    a = 5 * e * np.sin(i * .9)
    f = cv2.warpAffine(f, cv2.getRotationMatrix2D((W / 2, H / 2), a, 1 + .08 * e), (W, H),
                       borderMode=cv2.BORDER_REFLECT)
    frames.append(drhtaj(rgbsplit(f, int(3 + 14 * e)), 2 + 9 * e))

mark("crno")
frames.extend([CRNO] * round(1.0 * FPS))


# == 8. NASLOV ==============================================================
def title():
    im = Image.new("RGB", (W, H), (4, 6, 5))
    dr_ = ImageDraw.Draw(im)
    for t, path, vel, y, c in (("エラー", JP, 150, 236, (206, 226, 190)), ("E  R  Ā", SR, 25, 424, (150, 168, 128)),
                               ("uzorak 01 · Povratak u stan · epizoda 1", SR, 19, 474, (112, 124, 100))):
        f = ImageFont.truetype(path, vel)
        dr_.text(((W - dr_.textlength(t, font=f)) / 2, y), t, font=f, fill=c)
    a = np.asarray(im)
    g = np.asarray(im.filter(ImageFilter.GaussianBlur(14))).astype(np.float32)
    return u8(a.astype(np.float32) + g * np.array((0.25, 0.6, 0.35)))


tt = title()
mark("naslov")
for i in range(round(2.9 * FPS)):
    f = tt
    if i in (0, 2, 3, 30, 31, 56):
        f = glitch(tt, CRNO, .45)
    if i in (1, 4):
        f = CRNO
    if i in (32, 33):                                      # lice još jednom proviri ispod naslova
        f = u8(tt * .6 + zum(cer, .5, .45, .8) * .34)
    frames.append(f)
mark("kraj")
frames.close()

# ---------- titlovi (vremena dolaze iz miksa) ----------
SUBS = [
    (cues["prag"] + 1.2, cues["prag"] + 3.6, "ただいま…", "Kod kuće sam…"),
    (cues["klek"] + 1.2, cues["klek"] + 2.9, "嘘だろ…", "Ovo je laž…"),
    (cues["slom"] + 0.4, cues["slom"] + 2.1, "嘘だろ…", "Ovo je laž…"),
    (cues["osmeh"] + 0.1, cues["osmeh"] + 3.9, "ルールなんて、最初からなかったんだ。",
     "Pravila ionako nikad nisu ni postojala."),
    (cues["cerenje"] + 0.4, cues["cerenje"] + 2.25, "ただいま。", "Kod kuće sam."),
]
if len(sys.argv) > 1:
    for i, (a, b) in enumerate(json.load(open(sys.argv[1]))):
        SUBS[i] = (a, b) + SUBS[i][2:]


def subplate(jp, sr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f1, f2 = ImageFont.truetype(JP, 25), ImageFont.truetype(SR, 30)
    for t, f, y, c in ((jp, f1, 654, (214, 222, 196, 255)), (sr, f2, 690, (246, 246, 238, 255))):
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c, stroke_width=3,
               stroke_fill=(8, 10, 9, 235))
    return np.asarray(im).astype(np.float32)


plates = [(a, b, subplate(jp, sr)) for a, b, jp, sr in SUBS]
vig = 1 - 0.20 * np.clip(((XX / W - .5) ** 2 + (YY / H - .5) ** 2) * 2.0, 0, 1)[..., None]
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
        f = u8(x)
    enc.stdin.write(f.tobytes())
enc.stdin.close()
enc.wait()
cues["_ev"] = EV
json.dump(cues, open("cues.json", "w"), indent=1)
print({k: v for k, v in cues.items() if k != "_ev"}, len(EV), "dogadjaja", len(frames) / FPS, "s")
