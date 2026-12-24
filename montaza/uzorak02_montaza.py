#!/usr/bin/env python3
"""ERĀ · uzorak 02 · „Božićno veče" — montaža slike (24 fps, 1344x768).

Čin I scenarija, 00:00–01:55: ulazak u tržni centar, razglas, mrak, banda sa maskama zečeva,
majka štiti decu, Erina misao i njegov prvi glitch.

Ulazi (u istom folderu):
  crteži   ulaz atrijum igracke porodica zvucnik ruka_zeka banda vodja majka pod oko (.png, 1536x864)
  izrezi   ledja_otac ledja_majka ledja_era ledja_sestra (.png sa providnom pozadinom, sa listova likova)
Izlaz: pic.mp4 (bez zvuka) i cues.json (vremena rezova i svi događaji koje miks mora da pogodi).

Pokretanje: uzorak02_montaza.py subs.json              ceo uzorak (scene se rade paralelno)
            uzorak02_montaza.py subs.json mrak,banda   samo te scene, za brzu proveru
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1344, 768, 24
SW, SH = 1536, 864
JP = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
SR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
cv2.setNumThreads(1)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
SY, SX = np.mgrid[0:SH, 0:SW].astype(np.float32)
rng = np.random.default_rng(1224)


# ---------- osnovno ----------
def slika(ime):
    return np.asarray(Image.open(f"{ime}.png").convert("RGB").resize((SW, SH), Image.LANCZOS)).copy()


def u8(x):
    return np.clip(x, 0, 255).astype(np.uint8)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def lin(x, a, b):
    """0 pre a, 1 posle b."""
    return min(max((x - a) / (b - a), 0.0), 1.0)


def kadar(a, cx, cy, w, dx=0.0, dy=0.0, rot=0.0):
    """Virtuelna kamera: centar (cx, cy) i širina w u pikselima crteža; pomeraji su podpikselski."""
    w = min(w, SW - 2)
    h = w * H / W
    if h > SH - 2:
        h, w = SH - 2, (SH - 2) * W / H
    cx = min(max(cx + dx, w / 2), a.shape[1] - w / 2)
    cy = min(max(cy + dy, h / 2), a.shape[0] - h / 2)
    m = cv2.getRotationMatrix2D((cx, cy), rot, W / w)
    m[0, 2] += W / 2 - cx
    m[1, 2] += H / 2 - cy
    return cv2.warpAffine(a, m, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def lutka(a, delovi):
    """Pomera delove crteža kao papirnu lutku. Deo: dict(c=(x,y), r=(rx,ry), osa=(x,y), d=(dx,dy), rot, s=(sx,sy))."""
    out = a
    for q in delovi:
        (cx, cy), (rx, ry) = q["c"], q["r"]
        px, py = q.get("osa", q["c"])
        dx, dy = q.get("d", (0, 0))
        r = np.deg2rad(q.get("rot", 0.0))
        sx, sy = q.get("s", (1.0, 1.0))
        x0, x1 = int(max(cx - rx, 0)), int(min(cx + rx, a.shape[1]))
        y0, y1 = int(max(cy - ry, 0)), int(min(cy + ry, a.shape[0]))
        X, Y = SX[y0:y1, x0:x1], SY[y0:y1, x0:x1]
        d = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2)
        k = q.get("jezgro", .55)
        m = np.clip((1 - d) / (1 - k), 0, 1)
        m = m * m * (3 - 2 * m)
        ux, uy = X - px - dx, Y - py - dy
        co, si = np.cos(-r), np.sin(-r)
        sxx, syy = px + (co * ux - si * uy) / sx, py + (si * ux + co * uy) / sy
        mx, my = X + (sxx - X) * m, Y + (syy - Y) * m
        z = cv2.remap(out, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        if out is a:
            out = a.copy()
        out[y0:y1, x0:x1] = z
    return out


def grade(a, gain=(1, 1, 1), sat=1.0, gamma=1.0, lift=0.0):
    f = (a.astype(np.float32) / 255.0) ** gamma
    l = (f * (0.299, 0.587, 0.114)).sum(-1, keepdims=True)
    f = (l + (f - l) * sat) * np.array(gain, np.float32) + lift
    return (np.clip(f, 0, 1) * 255).astype(np.uint8)


def drhtaj(a, s, r):
    dx, dy = r.uniform(-s, s, 2)
    return cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)


def shift(a, dx):
    return np.roll(a, int(dx), axis=1)


def rgbsplit(a, d):
    return np.stack([shift(a[..., 0], -d), a[..., 1], shift(a[..., 2], d)], -1)


def tear(a, amount, bands, hmax, r):
    out = a.copy()
    for _ in range(bands):
        y, h = int(r.integers(0, H - 40)), int(r.integers(6, hmax))
        out[y:y + h] = shift(out[y:y + h], int(r.integers(-amount, amount + 1)))
    return out


def blokovi(a, b, n, r, vel=64):
    out = a.copy()
    for _ in range(n):
        w, h = int(r.integers(1, 6)) * vel // 2, int(r.integers(1, 3)) * vel // 2
        x, y = int(r.integers(0, W - w)), int(r.integers(0, H - h))
        sx = min(max(x + int(r.integers(-90, 91)), 0), W - w)
        sy = min(max(y + int(r.integers(-24, 25)), 0), H - h)
        out[y:y + h, x:x + w] = b[sy:sy + h, sx:sx + w]
    return out


def glitch(a, b, j, r):
    f = blokovi(a, b, int(4 + 26 * j), r)
    f = tear(f, int(20 + 150 * j), int(3 + 9 * j), int(24 + 70 * j), r)
    return rgbsplit(f, int(3 + 17 * j))


def klizi(a, b, k, r):
    """Slika a odlazi ulevo u trakama, ispod je b (k: 0-1)."""
    out = b.copy()
    y = 0
    while y < H:
        h = int(r.integers(10, 74))
        s = int(np.clip(k * W * r.uniform(.6, 1.5), 0, W))
        if s < W:
            out[y:y + h, :W - s] = a[y:y + h, s:]
        y += h
    return out


# ---------- čestice i dim ----------
def _sum_polje(seme, sig, vel=(512, 1024)):
    r = np.random.default_rng(seme)
    n = r.normal(0, 1, vel).astype(np.float32)
    n = np.fft.irfft2(np.fft.rfft2(n) * np.exp(-2 * (np.pi * sig) ** 2 * (
        np.fft.fftfreq(vel[0])[:, None] ** 2 + np.fft.rfftfreq(vel[1])[None] ** 2)), vel)
    return (n / np.abs(n).max()).astype(np.float32)


DIM = _sum_polje(5, 34) * .6 + _sum_polje(6, 15) * .3 + _sum_polje(7, 7) * .12


def dim(t, brz=(26, -9), k=1.0):
    """Polje dima 0-1 u veličini kadra, bešavno klizi."""
    x = ((XX * .62 + t * brz[0]) % 1024).astype(np.float32)
    y = ((YY * .62 + t * brz[1]) % 512).astype(np.float32)
    x2 = ((XX * .38 - t * brz[0] * .7 + 300) % 1024).astype(np.float32)
    y2 = ((YY * .38 + t * brz[1] * .5 + 90) % 512).astype(np.float32)
    f = cv2.remap(DIM, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) + \
        cv2.remap(DIM, x2, y2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return np.clip(f * k + .42, 0, 1)


class Sneg:
    def __init__(self, n, seme, vel, brz, blur, jac):
        r = np.random.default_rng(seme)
        self.x, self.y = r.uniform(0, W, n), r.uniform(-H, H, n)
        self.v = r.uniform(.7, 1.3, n) * brz
        self.f = r.uniform(0, 6.28, n)
        self.s = r.uniform(.6, 1.3, n) * vel
        self.blur, self.jac = blur, jac

    def crtaj(self, f, t, zum=1.0):
        s = np.zeros((H, W), np.uint8)
        y = (self.y + self.v * t) % (H + 40) - 20
        x = self.x + np.sin(t * 1.3 + self.f) * 16 + t * 14
        x = (W / 2 + (x - W / 2) * zum) % W
        for a, b, c in zip(x, y, self.s):
            cv2.circle(s, (int(a * 8), int(b * 8)), max(int(c * 8), 4), 255, -1, cv2.LINE_AA, 3)
        if self.blur:
            s = cv2.GaussianBlur(s, (0, 0), self.blur)
        al = s.astype(np.float32)[..., None] / 255 * self.jac
        return f * (1 - al) + np.array((236, 240, 250), np.float32) * al


class Varnice:
    def __init__(self, n, seme):
        r = np.random.default_rng(seme)
        self.x, self.y, self.f = r.uniform(0, W, n), r.uniform(0, H, n), r.uniform(0, 6.28, n)
        self.v, self.s = r.uniform(40, 130, n), r.uniform(.7, 2.2, n)

    def crtaj(self, f, t):
        s = np.zeros((H, W), np.uint8)
        for x, y, v, ph, vel in zip(self.x, self.y, self.v, self.f, self.s):
            yy = (y - v * t) % H
            xx = (x + np.sin(t * 2.1 + ph) * 26 + t * 18) % W
            k = .5 + .5 * np.sin(t * 7 + ph * 3)
            cv2.line(s, (int(xx), int(yy)), (int(xx + 3), int(yy - 7 * vel)), int(90 + 165 * k), max(int(vel), 1), cv2.LINE_AA)
        g = cv2.GaussianBlur(s, (0, 0), 5).astype(np.float32)[..., None] / 255
        s = s.astype(np.float32)[..., None] / 255
        return f + s * np.array((255, 150, 60), np.float32) + g * np.array((200, 70, 20), np.float32) * 1.4


# ---------- lice: treptaj i usta ----------
def treptaj(a, oci, k):
    """k: 0 otvoreno, .5 dopola, 1 zatvoreno. oko: (cx, cy, rx, ry, ugao)"""
    if k <= 0:
        return a
    out = a.copy()
    for cx, cy, rx, ry, ug in oci:
        koza = tuple(int(v) for v in np.median(a[int(cy + ry + 7):int(cy + ry + 13), int(cx - rx * .4):int(cx + rx * .4)].reshape(-1, 3), 0))
        s = 4
        x0, y0, x1, y1 = int(cx - rx - 12), int(cy - ry - 12), int(cx + rx + 12), int(cy + ry + 12)
        z = cv2.resize(out[y0:y1, x0:x1], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
        c = (int((cx - x0) * s), int((cy - y0) * s))
        lim = c[1] + int((-1 + 2 * k) * ry * s)                  # donja ivica kapka
        m = np.zeros(z.shape[:2], np.uint8)
        cv2.ellipse(m, c, (int((rx + 3) * s), int((ry + 3) * s)), ug, 0, 360, 255, -1)
        m[lim:] = 0
        z[m > 0] = koza
        d = int(ry * s * (.18 if k >= 1 else .10))
        yk = lim - (int(ry * .42 * s) if k >= 1 else 0)
        sir = rx * s * (1.0 if k >= 1 else np.sqrt(max(1 - ((lim - c[1]) / (ry * s)) ** 2, .1)))
        cv2.ellipse(z, (c[0], yk), (int(sir), max(d, 2)), ug, 0, 180, (24, 18, 20), int(3.4 * s), cv2.LINE_AA)
        out[y0:y1, x0:x1] = cv2.resize(z, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    return out


def usta(a, cx, cy, rx, ry, ug=0.0, boja=(104, 40, 40), jezik=(178, 92, 88)):
    """Otvorena usta nacrtana preko zatvorenih."""
    if ry < 1:
        return a
    s, p = 6, 14
    x0, y0, x1, y1 = int(cx - rx - p), int(cy - ry - p), int(cx + rx + p), int(cy + ry + p)
    z = cv2.resize(a[y0:y1, x0:x1], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    c = (int((cx - x0) * s), int((cy - y0) * s))
    ax = (int(rx * s), int(ry * s))
    cv2.ellipse(z, c, ax, ug, 0, 360, boja, -1, cv2.LINE_AA)
    m = np.zeros(z.shape[:2], np.uint8)
    cv2.ellipse(m, c, ax, ug, 0, 360, 255, -1)
    j = np.zeros_like(m)
    cv2.ellipse(j, (c[0], c[1] + int(ry * .75 * s)), (int(rx * .7 * s), int(ry * .7 * s)), ug, 0, 360, 255, -1)
    z[(m > 0) & (j > 0)] = jezik
    cv2.ellipse(z, c, ax, ug, 0, 360, (28, 18, 18), int(1.7 * s), cv2.LINE_AA)
    out = a.copy()
    out[y0:y1, x0:x1] = cv2.resize(z, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    return out


def govor(t, reci_, seme=3):
    """Otvorenost usta 0-1: menja se na dvojke dok traje neka od rečenica (početak, kraj)."""
    if not any(a <= t < b for a, b in reci_):
        return 0.0
    r = np.random.default_rng(seme * 1000 + int(t * 12))
    return float((.15, .55, 1.0, .7)[int(r.integers(0, 4))])


# ---------- sakupljanje scena ----------
class Scena:
    """Piše svoje kadrove u međufajl bez gubitaka i pamti vremena i događaje u odnosu na svoj početak."""

    def __init__(self, ime):
        self.ime, self.n, self.cues, self.ev = ime, 0, {}, []
        self.p = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
             "-i", "-", "-c:v", "libx264rgb", "-preset", "ultrafast", "-qp", "0", "-threads", "1", f"rola_{ime}.mkv"],
            stdin=subprocess.PIPE)
        self.r = np.random.default_rng(sum(map(ord, ime)) * 77)

    def add(self, f):
        self.zadnji = f
        self.p.stdin.write(np.ascontiguousarray(f if f.dtype == np.uint8 else u8(f)).tobytes())
        self.n += 1

    def mark(self, ime):
        self.cues[ime] = self.n

    def dog(self, vrsta, jacina=1.0):
        self.ev.append([self.n, vrsta, float(jacina)])

    def kraj(self):
        self.p.stdin.close()
        self.p.wait()
        json.dump(dict(n=self.n, cues=self.cues, ev=self.ev), open(f"cues_{self.ime}.json", "w"))


CRNO = np.zeros((H, W, 3), np.uint8)


def sijalice(a, x0=0, y0=0, x1=SW, y1=SH, prag=205, seme=1, van=()):
    """Vraća funkciju koja pali i gasi božićne lampice: samo sitne svetle tačke, svaka u svom ritmu."""
    f = a.astype(np.float32)
    m = np.clip((f[..., 0] - prag) / 30, 0, 1) * np.clip((f[..., 1] - prag * .72) / 40, 0, 1)
    m0 = m
    k = np.zeros((SH, SW), np.float32)
    k[y0:y1, x0:x1] = 1
    for cx, cy, rx, ry in van:
        k[((SX - cx) / rx) ** 2 + ((SY - cy) / ry) ** 2 < 1] = 0
    m = m - cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    m = m * np.clip((.34 - cv2.blur(m0, (41, 41))) / .12, 0, 1)          # izlozi i plafoni ne trepere
    m = cv2.GaussianBlur(m * k, (0, 0), 1.5)
    r = np.random.default_rng(seme)
    faza = cv2.resize(r.uniform(0, 12.6, (SH // 22 + 1, SW // 22 + 1)).astype(np.float32), (SW, SH), interpolation=cv2.INTER_CUBIC)
    halo = cv2.GaussianBlur(m, (0, 0), 9)[..., None] * np.array((255, 170, 70), np.float32)

    def daj(t, jac=1.0):
        p = np.sin(np.float32(t * 5.2) + faza)[..., None]
        return u8(f * (1 + m[..., None] * p * .34 * jac) + halo * (p * .20 + .06) * jac)
    return daj


# ==================== SCENE ====================
def ulaz():
    s = Scena("ulaz")
    bg = sijalice(slika("ulaz"), 0, 190, SW, 600, 215, 4)
    sp = {}
    for i in ("otac", "majka", "era", "sestra"):
        im = np.asarray(Image.open(f"ledja_{i}.png")).astype(np.float32)
        al = im[..., 3:] / 255
        un = cv2.erode((al[..., 0] * 255).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=7).astype(np.float32) / 255
        rub = np.clip(al[..., 0] - cv2.GaussianBlur(un, (0, 0), 5), 0, 1)[..., None]
        boja = im[..., :3] * np.array((.50, .45, .55), np.float32) + rub * np.array((205, 132, 54), np.float32) * .62
        sp[i] = np.concatenate([boja, al * 255], -1)
    # ime: (x, visina, korak u Hz, faza, skok, prag kolena)
    rasp = {"majka": (512, 505, 1.75, 0.0, 5, .87), "otac": (1012, 540, 1.7, 1.4, 6, .72),
            "era": (676, 414, 2.25, .6, 7, .74), "sestra": (838, 382, 2.55, 2.0, 12, .80)}

    def hod(p, t, hz, faza, kol):
        """Naizmenično podiže stopala: donji deo svake noge se skrati dok je u vazduhu."""
        h, w = p.shape[:2]
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        ph = 2 * np.pi * hz / 2 * t + faza
        l, d = max(np.sin(ph), 0) * h * .040, max(-np.sin(ph), 0) * h * .040
        k = np.clip((y - kol * h) / ((1 - kol) * h), 0, 1)
        lev = 1 / (1 + np.exp((x - w / 2) / 5))
        my = y + k * (l * lev + d * (1 - lev))
        mx = x + np.sin(ph) * 3.0 * np.clip((y / h - .4) * 2, 0, 1)
        return cv2.remap(p, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

    def nalepi(f, p, cx, dole, vis, rot, odraz=False):
        k = vis / p.shape[0]
        q = cv2.resize(p, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        if odraz:
            q = q[::-1]
            q = cv2.GaussianBlur(q, (0, 0), 2.2)
        m = cv2.getRotationMatrix2D((q.shape[1] / 2, 0 if odraz else q.shape[0]), rot, 1)
        m[0, 2] += cx - q.shape[1] / 2
        m[1, 2] += dole - (0 if odraz else q.shape[0])
        z = cv2.warpAffine(q, m, (SW, SH))
        al = z[..., 3:] / 255
        if odraz:
            al = al * .62 * np.clip(1 - (SY[..., None] - dole) / 210, 0, 1)
            return f * (1 - al) + z[..., :3] * .55 * al
        return f * (1 - al) + z[..., :3] * al

    sn = [Sneg(150, 1, 1.5, 70, 0, .8), Sneg(70, 2, 3.2, 120, 1.2, .75), Sneg(16, 3, 9, 230, 6, .5)]
    n = round(5.4 * FPS)
    for i in range(n):
        t = i / FPS
        t2 = (i // 2) * 2 / FPS                                # likovi se crtaju „na dvojke"
        z = 1 + .24 * (i / n)
        b = bg(t)
        m = np.float32([[z, 0, 766 * (1 - z)], [0, z, 560 * (1 - z)]])
        f = cv2.warpAffine(b, m, (SW, SH), flags=cv2.INTER_CUBIC).astype(np.float32)
        red = ("otac", "majka", "era", "sestra")
        poz = {}
        for ime in red:
            x, vis, hz, fz, skok, kol = rasp[ime]
            u = 1 - .13 * (i / n)
            ph = 2 * np.pi * hz * t2 + fz * 2
            bob = abs(np.sin(ph / 2)) * skok * u
            x = 766 + (x - 766) * u
            poz[ime] = (hod(sp[ime], t2, hz, fz, kol), x, 838 - 34 * (i / n) - (14 if ime in ("otac", "majka") else 0), vis * u, np.sin(ph / 2) * .9, bob)
        for ime in red:
            p, x, y, v, ro, bob = poz[ime]
            f = nalepi(f, p, x, y + 2, v, -ro, True)
        for ime in red:
            p, x, y, v, ro, bob = poz[ime]
            f = nalepi(f, p, x, y - bob, v, ro)
        g = kadar(u8(f), 766, 446 + 6 * np.sin(t * 1.1), 1500 - 40 * i / n).astype(np.float32)
        for q in sn:
            g = q.crtaj(g, t, 1 + .1 * i / n)
        s.add(u8(g * ease(i / 16)))
    s.kraj()


def atrijum():
    s = Scena("atrijum")
    svet = sijalice(slika("atrijum"), 0, 0, SW, SH, 212, 9)
    n = round(3.5 * FPS)
    for i in range(n):
        t = i / FPS
        e = ease(i / (n * .92))
        g = kadar(svet(t), 762, 250 + 182 * e, 860 + 630 * e)
        s.add(g)
    s.kraj()


OCI_DECA = [(545, 248, 28, 35, 3), (673, 272, 29, 35, 5), (936, 452, 25, 34, 0), (1051, 470, 28, 35, 5)]


def zatvori_usta(a, delovi):
    """Prekrije otvorena usta kožom i nacrta mala, zatečena."""
    out = a.copy()
    for (cx, cy, rx, ry), (mx, my, mr, mv) in delovi:
        koza = np.median(a[int(cy + ry + 6):int(cy + ry + 12), int(cx - 14):int(cx + 14)].reshape(-1, 3), 0)
        m = np.zeros((SH, SW), np.uint8)
        cv2.ellipse(m, (cx, cy), (rx, ry), 6, 0, 360, 255, -1)
        m = cv2.GaussianBlur(m, (0, 0), 1.2).astype(np.float32)[..., None] / 255
        out = u8(out * (1 - m) + koza * m)
        out = usta(out, mx, my, mr, mv, 4)
    return out


def igracke():
    s = Scena("igracke")
    a = slika("igracke")
    svet = sijalice(a, 1040, 0, SW, 700, 205, 2)
    n = round(4.0 * FPS)
    s.mark("sestra")
    for i in range(n):
        t = i / FPS
        t2 = (i // 2) * 2 / FPS
        f = svet(t)
        k = {30: .5, 31: 1, 32: 1, 33: 1, 34: .5}.get(i, 0)
        k2 = {58: .5, 59: 1, 60: 1, 61: 1, 62: .5}.get(i, 0)
        f = treptaj(treptaj(f, OCI_DECA[:2], k), OCI_DECA[2:], k2)
        go = govor(t, [(.75, 1.45), (1.6, 2.4)], 5)
        smeh = .5 + .5 * np.sin(t2 * 17)
        f = lutka(f, [
            dict(c=(985, 545), r=(74, 62), osa=(985, 518), s=(1, .55 + .5 * go if .7 < t < 2.45 else .8 + .22 * smeh), jezgro=.45),
            dict(c=(598, 352), r=(84, 66), osa=(598, 328), s=(1, .84 + .18 * smeh), jezgro=.45),
            dict(c=(995, 420), r=(300, 330), osa=(1000, 620), rot=2.6 * np.sin(t2 * 5.0), d=(0, -9 * abs(np.sin(t2 * 5.0)))),
            dict(c=(625, 210), r=(330, 330), osa=(610, 430), rot=1.7 * np.sin(t2 * 3.6 + 1), d=(0, -4 * abs(np.sin(t2 * 7.2))))])
        g = kadar(f, 800 - 12 * i / n, 440, 1490 - 170 * ease(i / n)).astype(np.float32)
        p = (XX * .8 + YY * .55 - 260 - t * 210)                # odsjaj koji klizi preko stakla izloga
        g += (np.exp(-(p / 60) ** 2) + .6 * np.exp(-((p - 150) / 26) ** 2))[..., None] * np.array((30, 26, 18), np.float32)
        s.add(g)
    s.kraj()


def porodica():
    s = Scena("porodica")
    svet = sijalice(slika("porodica"), 900, 0, SW, 720, 200, 8, [(960, 560, 190, 230)])
    n = round(4.3 * FPS)
    s.mark("otac")
    for i in range(n):
        t = i / FPS
        t2 = (i // 2) * 2 / FPS
        f = porodica_kadar(svet, t, t2, [(.5, 1.0), (1.12, 2.1), (2.25, 3.1)], i)
        g = kadar(f, 700 - 70 * ease(i / n), 400 - 60 * ease(i / n), 1490 - 260 * ease(i / n), dy=4 * abs(np.sin(t2 * 5.6)))
        s.add(g)
    s.kraj()


def porodica_kadar(svet, t, t2, reci_, i):
    f = svet(t)
    f = treptaj(f, [(441, 100, 13, 7, 3), (492, 105, 10, 7, 0)], {26: 1, 27: 1, 28: 1}.get(i, 0))
    f = treptaj(f, [(764, 181, 11, 14, 0), (817, 187, 12, 14, 0)], {61: .5, 62: 1, 63: 1, 64: .5}.get(i, 0))
    go = govor(t, reci_, 7)
    if go > .2:
        f = usta(f, 451, 158, 12 + 2 * go, 2.5 + 6 * go, 7)
    smeh = .5 + .5 * np.sin(t2 * 15)
    return lutka(f, [
        dict(c=(668, 458), r=(54, 44), osa=(668, 442), s=(1, .82 + .22 * smeh), jezgro=.45),
        dict(c=(933, 530), r=(48, 40), osa=(933, 516), s=(1, .85 + .2 * (1 - smeh)), jezgro=.45),
        dict(c=(985, 480), r=(190, 190), osa=(960, 590), rot=2.4 * np.sin(t2 * 5.6), d=(0, -5 * abs(np.sin(t2 * 5.6)))),
        dict(c=(640, 385), r=(190, 170), osa=(620, 490), rot=1.6 * np.sin(t2 * 5.6 + 1.2), d=(0, -4 * abs(np.sin(t2 * 5.6 + .6)))),
        dict(c=(440, 90), r=(170, 190), osa=(420, 210), rot=.9 * np.sin(t2 * 2.8), jezgro=.5)])


def zvucnik():
    s = Scena("zvucnik")
    a = slika("zvucnik")
    lamp = [(432, 590), (540, 590), (806, 655), (330, 660), (937, 790)]
    maske = [np.exp(-(((SX - x) ** 2 + (SY - y) ** 2) / (2 * 46 ** 2)))[..., None] for x, y in lamp]
    n = round(6.0 * FPS)
    zz = round(1.0 * FPS)
    red = {zz - 14: 3, zz + 30: 0, zz + 62: 2, zz + 80: 4, zz + 104: 1}   # kad se koja lampica ugasi
    ug = {}
    for i in range(n):
        t = i / FPS
        if i in red:
            ug[red[i]] = i
            s.dog("lampica", .6)
        f = a.astype(np.float32)
        for q, m in enumerate(maske):
            k = .12 * np.sin(t * 6 + q * 2)
            if q in ug:
                j = i - ug[q]
                k = -.72 if j not in (2, 3, 6) else .1
            f = f * (1 + m * k)
        f = u8(f)
        if i == zz:
            s.mark("razglas")
            s.dog("zum")
        go = govor(t, [(1.35, 5.9)], 11)
        if i > zz + 8:
            f = lutka(f, [dict(c=(772, 290), r=(120, 120), s=(1 + .035 * go,) * 2, jezgro=.3)])
        h = grade(f, (1 - .10 * lin(t, 1, 5), 1 - .04 * lin(t, 1, 5), 1 + .06 * lin(t, 1, 5)), 1 - .35 * lin(t, 1, 6))
        z = ease((i - zz) / 9)
        w = 1420 - 20 * lin(i, 0, zz) if i < zz else 1400 + (590 - 1400) * z - 70 * lin(i, zz + 9, n)
        g = kadar(h, 740 + 32 * z, 432 - 138 * z, w)
        if zz <= i < zz + 9:
            g = cv2.addWeighted(g, .5, kadar(h, 740 + 32 * z, 432 - 138 * z, w * .93), .5, 0)
        if i in (zz - 13, zz - 12, zz - 5, zz + 1):
            g = rgbsplit(tear(g, 26, 5, 40, s.r), 4)
            s.dog("smetnja", .5)
        s.add(drhtaj(g, 1.6 * go, s.r) if go > .5 else g)
    s.kraj()


def tisina():
    """Muzike više nema: ljudi stanu, pa deci nestane osmeh."""
    s = Scena("tisina")
    a = slika("atrijum")
    s.mark("ljudi")
    n = round(.95 * FPS)
    b = grade(a, (.93, .97, 1.04), .72)
    for i in range(n):
        s.add(kadar(b, 1180, 640, 700 - 26 * i / n))
    d = zatvori_usta(slika("igracke"), [((598, 352, 48, 36), (600, 346, 11, 7)), ((986, 541, 42, 33), (988, 537, 9, 6))])
    d = grade(d, (.93, .97, 1.04), .74)
    s.mark("deca")
    n = round(1.25 * FPS)
    for i in range(n):
        k = {13: .5, 14: 1, 15: 1, 16: .5}.get(i, 0)
        f = treptaj(d, OCI_DECA, k)
        f = lutka(f, [dict(c=(995, 420), r=(300, 330), osa=(1000, 620), rot=-5 * ease((i - 4) / 7)),
                      dict(c=(625, 210), r=(330, 330), osa=(610, 430), rot=3.5 * ease((i - 6) / 7))])
        s.add(kadar(f, 800, 400, 1220 - 60 * i / n))
    s.kraj()


def zeka_sloj(a):
    """Izdvaja plišanog zeca i crta pod ispod njega."""
    gc = np.full((SH, SW), cv2.GC_BGD, np.uint8)
    f = a.astype(np.int16)
    sat = f.max(-1) - f.min(-1)
    kut = (SX > 925) & (SY > 365) & ~((SX < 1100) & (SY < 505)) & ~((SX < 1200) & (SY < 500))
    gc[kut] = cv2.GC_PR_BGD
    gc[kut & (sat < 52) & (f.max(-1) > 120)] = cv2.GC_PR_FGD
    gc[(np.hypot(SX - 1235, SY - 640) < 75) | (np.hypot(SX - 1100, SY - 680) < 40)] = cv2.GC_FGD
    cv2.grabCut(a, gc, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
    m = ((gc == 1) | (gc == 3)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    _, l, st, _ = cv2.connectedComponentsWithStats(m)
    m = (l == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    rupa = cv2.dilate(m, np.ones((15, 15), np.uint8))
    k = 4
    mali = cv2.resize(a, (SW // k, SH // k), interpolation=cv2.INTER_AREA)
    mr = cv2.resize(rupa, (SW // k, SH // k), interpolation=cv2.INTER_NEAREST)
    pun = cv2.inpaint(mali, mr, 9, cv2.INPAINT_TELEA)
    pun = cv2.GaussianBlur(cv2.resize(pun, (SW, SH), interpolation=cv2.INTER_CUBIC), (0, 0), 6)
    # iste zlatne trake kao na ostatku poda
    tr = cv2.GaussianBlur(a[560:850, 210:760].astype(np.float32), (0, 0), 3)
    tr = cv2.resize(tr, (SW - 910, SH - 360))
    pr = np.zeros((SH, SW, 3), np.float32)
    pr[360:, 910:] = tr - cv2.GaussianBlur(tr, (0, 0), 70)
    al = cv2.GaussianBlur(rupa.astype(np.float32), (0, 0), 7)[..., None]
    pod_ = u8(a * (1 - al) + (pun.astype(np.float32) + pr * .55) * al)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0), pod_


def ruka():
    s = Scena("ruka")
    a = slika("ruka_zeka")
    m, pod_ = zeka_sloj(a)
    n = round(3.75 * FPS)
    s.mark("ostavi")
    c = (1200, 650)
    saka = np.zeros((SH, SW), np.uint8)                       # obris Erine šake, da prsti budu ispred zeca
    cv2.fillPoly(saka, [np.array([
        (908, 322), (930, 336), (985, 346), (1001, 347), (1030, 336), (1074, 338), (1078, 344), (1072, 353), (1045, 360), (1075, 371),
        (1092, 376), (1090, 386), (1080, 390), (1046, 385), (1064, 416), (1086, 432), (1078, 442), (1066, 441), (1030, 428), (996, 424),
        (988, 434), (1010, 464), (1033, 500), (1024, 509), (1012, 505), (985, 475), (958, 453), (935, 451), (928, 461), (920, 493),
        (904, 517), (892, 521), (881, 516), (892, 480), (893, 454), (882, 425), (879, 405), (868, 394)])], 255, cv2.LINE_AA)
    saka = cv2.GaussianBlur(saka, (0, 0), .7).astype(np.float32)[..., None] / 255
    tp = .62                                                  # kad mu zec ispadne
    for i in range(n):
        t = i / FPS
        e = max(t - tp, 0) / .55
        pad = min(e, 1) ** 1.8
        if t < tp:                                            # još ga drži: ide za rukom
            dx, dy, ro, sk = -128, -118, 24 + 3 * np.sin(t * 20), 1.0
        else:
            dx, dy, ro, sk = -128 + 128 * min(e, 1), -118 + 118 * pad, 24 - 24 * min(e, 1) - 30 * max(e - 1, 0), 1 - .0 * pad
            if e > 1:
                q = min((e - 1) / 1.2, 1)
                dx, dy, ro, sk = 22 * q, 26 * q * q, -30 * q, 1 - .04 * q
        M = cv2.getRotationMatrix2D(c, -ro, sk)
        M[0, 2] += dx
        M[1, 2] += dy
        z = cv2.warpAffine(a, M, (SW, SH), flags=cv2.INTER_CUBIC)
        al = cv2.warpAffine(m, M, (SW, SH))[..., None]
        sen = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, 26], [0, 1, 40]]) @ np.vstack([M, [0, 0, 1]]), (SW, SH)), (0, 0), 12)[..., None]
        f = pod_.astype(np.float32) * (1 - .30 * sen)
        f = f * (1 - al) + z * al
        if t < tp + .12:                                      # prsti su ispred zeca dok ga drži
            f = f * (1 - saka) + a * saka
        tr = 1 - ease(t / .30)
        povuci = ease((t - tp) / .9)
        g = kadar(u8(f), 800 - 90 * povuci + 250 * tr, 440 - 40 * povuci + 120 * tr, 1300 - 60 * povuci, rot=-2.5 + 4 * povuci)
        if tr > .02:
            kk = max(int(60 * tr), 1) | 1
            g = cv2.filter2D(g, -1, np.full((1, kk), 1 / kk, np.float32))
        if i == 0:
            s.dog("trzaj")
        if abs(t - tp) < .5 / FPS:
            s.dog("ispao")
        g = drhtaj(g, 3.2 if t > tp else 2, s.r)
        s.add(grade(g, (1 - .05 * lin(t, 1, 3.5),) * 2 + (1.03,), .92))
    s.kraj()


def _mrak_osnova(a):
    return grade(a, (.15, .175, .27), .38, 1.2)


def mrak():
    s = Scena("mrak")
    a = slika("atrijum")
    svet = sijalice(a, 560, 40, 980, 700, 205, 3)
    jelka = np.zeros((SH, SW), np.uint8)
    cv2.fillPoly(jelka, [np.array([(762, 10), (560, 690), (965, 690)])], 255)
    jelka = cv2.GaussianBlur(jelka, (0, 0), 8).astype(np.float32)[..., None] / 255
    d = _mrak_osnova(a).astype(np.float32)
    sjaj = cv2.GaussianBlur((a * jelka), (0, 0), 90) * .30        # jelka još malo obasjava pod
    n = round(5.4 * FPS)
    gasi = [(.40, 0, 262), (.95, 262, 452), (1.50, 452, SH)]
    tj, kj = 2.30, .42
    puc = [(3.05, 300, 540), (3.46, 1250, 560), (4.02, 380, 520), (4.62, 1130, 600)]
    var = Varnice(26, 4)
    for t0, _, _ in gasi:
        s.ev.append([round(t0 * FPS), "prekidac", 1.0])
    s.ev.append([round(tj * FPS), "jelka", 1.0])
    for t0, x, _ in puc:
        s.ev.append([round(t0 * FPS), "pucanj", (x - 768) / 768])
    s.ev.append([round(4.95 * FPS), "nuzno", 1.0])
    s.mark("mrak")
    crv = np.exp(-(((SX - 1330) / 520) ** 2 + ((SY - 330) / 420) ** 2))[..., None] * np.array((150, 16, 20), np.float32)
    for i in range(n):
        t = i / FPS
        on = np.zeros((SH, 1), np.float32)
        for t0, y0, y1 in gasi:
            k = 1.0 if t < t0 else (.45 if round((t - t0) * FPS) == 2 else 0.0)
            on += (((np.arange(SH) >= y0) & (np.arange(SH) < y1)) * k).astype(np.float32)[:, None]
        on = cv2.GaussianBlur(on, (1, 55), 9).reshape(SH, 1, 1) if t < 1.7 else np.zeros((SH, 1, 1), np.float32)
        je = np.clip((SY[:, :1] - (20 + 700 * lin(t, tj, tj + kj))) / 40, 0, 1)[..., None] if t >= tj else np.ones((SH, 1, 1), np.float32)
        L = svet(t).astype(np.float32)
        kj_ = np.maximum(on, jelka * je)
        f = d * (1 - kj_) + L * kj_
        if t < tj + kj:
            f += sjaj * (1 - on) * float(je.mean())
        bl = 0.0
        for t0, x, y in puc:
            q = round((t - t0) * FPS)
            if 0 <= q < 4:
                j = (1.0, .55, .22, .08)[q]
                g_ = np.exp(-(((SX - x) / 560) ** 2 + ((SY - y) / 400) ** 2))[..., None] * j
                f = f * (1 - g_ * .8) + (a * 1.02 + np.array((52, 34, 14), np.float32)) * g_ * .92
                bl = max(bl, j)
        f = f + crv * ease((t - 4.95) / .35) * (.8 + .2 * np.sin(t * 9))
        g = kadar(u8(f), 768, 440, 1490 - 70 * i / n).astype(np.float32)
        ds = lin(t, 2.7, 5.2)
        if ds > 0:
            m = (dim(t, (30, -14), 1.2) * np.clip((YY / H - .15) * 1.3, 0, 1) * ds * .62)[..., None]
            boja = np.array((44, 42, 54), np.float32) + np.array((60, 12, 14), np.float32) * ease((t - 4.95) / .35) + bl * 26
            g = g * (1 - m) + boja * m
            g = var.crtaj(g, t) if t > 3.1 else g
        g = u8(g)
        if any(0 <= round((t - t0) * FPS) < 4 for t0, _, _ in puc):
            g = drhtaj(g, 5, s.r)
        s.add(g)
    s.kraj()


GLAVE = [(380, 214), (560, 200), (766, 166), (972, 202), (1152, 214)]


def banda():
    s = Scena("banda")
    a = slika("banda")
    f0 = a.astype(np.float32)
    bela = np.clip((f0.min(-1) - 88) / 50, 0, 1)
    k = np.zeros((SH, SW), np.float32)
    maske = []
    for x, y in GLAVE:
        m = bela * ((np.abs(SX - x) < 34) & (SY > y - 32) & (SY < y + 36))
        maske.append((m[..., None], cv2.GaussianBlur(m, (0, 0), 12)[..., None]))
    n = round(5.9 * FPS)
    red = {.35: 0, .85: 4, 1.25: 1, 1.60: 3, 2.25: 2}
    for t0, q in red.items():
        s.ev.append([round(t0 * FPS), "maska", 1.0 if q == 2 else .55])
    tg = 4.55
    s.ev.append([round(tg * FPS), "glave", 1.0])
    s.mark("banda")
    var = Varnice(30, 8)
    tamno = a.astype(np.float32) * .05
    for i in range(n):
        t = i / FPS
        c = ease((t - 2.7) / 1.1)                              # crveno svetlo se pali
        z = tamno * (1 - c) + f0 * c * (1.12 + .05 * np.sin(t * 8))
        for t0, q in red.items():
            j = lin(t, t0, t0 + .05)
            if j > 0:
                o, h = maske[q]
                z = z * (1 - o * (1 - c) * j) + (np.array((238, 232, 224), np.float32) * o + np.array((120, 108, 104), np.float32) * h * .5) * (1 - c) * j
        z = u8(z)
        if t > tg - .1:                                       # svi u isto vreme nakrive glavu
            r_ = -12 * ease((t - tg) / .17)
            z = lutka(z, [dict(c=(x - 8, y - 78), r=(68 if x < 1100 else 50, 158), osa=(x, y + 34), rot=r_, jezgro=.72) for x, y in GLAVE])
        w = 1490 - 210 * ease(t / 5.9)
        g = kadar(z, 767, 432 - 70 * ease(t / 5.9), w).astype(np.float32)
        m = (dim(t, (18, -6), 1.1) * np.clip((YY / H - .25) * 1.2, 0, 1) * .34)[..., None]
        g = g * (1 - m) + (np.array((22, 21, 27), np.float32) * (1 - c) + np.array((74, 56, 66), np.float32) * c) * m
        if c > .3:
            g = var.crtaj(g, t)
        s.add(g)
    s.kraj()


def vodja():
    s = Scena("vodja")
    a = grade(slika("vodja"), (1.18, 1.14, 1.12), 1.08, .92)
    var = Varnice(34, 12)
    T1, T2 = (.62, 3.10), (4.00, 5.85)
    n = round(6.9 * FPS)
    s.mark("vodja")
    s.ev.append([round(T1[0] * FPS), "vodja1", 1.0])
    s.ev.append([round(T2[0] * FPS), "vodja2", 1.0])
    rez = round(3.62 * FPS)
    ulazak = round(5.95 * FPS)
    for i in range(n):
        t = i / FPS
        go = govor(t, [T1, T2], 21)
        nag = 2.5 * np.sin(t * 1.3) if i < rez else 0.0
        kos = 9 * ease((t - 3.72) / .13)
        f = lutka(a, [dict(c=(700, 250), r=(400, 420), osa=(690, 520), rot=nag, jezgro=.5),
                      dict(c=(1080, 660), r=(330, 300), s=(1 + .012 * go,) * 2, jezgro=.5)])
        sv = 1 + .07 * np.sin(t * 9.0)
        if i < rez:
            g = kadar(f, 780, 440, 1490 - 120 * ease(i / rez))
        elif i < ulazak:
            g = kadar(f, 668, 292, 660 - 40 * lin(i, rez, ulazak), rot=kos)
        else:                                                 # kamera uleti u crno grlo megafona
            z = ((i - ulazak) / (n - ulazak)) ** 1.5
            g = kadar(f, 668 + 262 * ease(z * 1.6), 292 + 250 * ease(z * 1.6), 620 - 470 * z, rot=kos)
            g = u8(g * (1 - lin(z, .55, .95)))
        g = var.crtaj(g.astype(np.float32) * sv, t) if i < ulazak else g
        if i == rez:
            s.dog("rez")
        g = u8(g)
        if go > .5:
            g = drhtaj(g, 2.2, s.r)
        s.add(g)
    s.kraj()


def majka():
    s = Scena("majka")
    a = grade(slika("majka"), (1.14, 1.10, 1.10), 1.05, .92)
    T = [(.45, 1.10), (1.22, 2.45), (2.75, 3.15), (3.25, 4.35)]
    n = round(5.1 * FPS)
    s.mark("majka")
    s.dog("pad")
    crv = np.exp(-(((SX - 1330) / 420) ** 2 + ((SY - 300) / 420) ** 2))[..., None] * np.array((52, 4, 6), np.float32)
    for i in range(n):
        t = i / FPS
        t2 = (i // 2) * 2 / FPS
        go = govor(t, T, 31)
        r = np.random.default_rng(500 + i // 2)
        d = r.uniform(-1.2, 1.2, (4, 2))
        f = a.astype(np.float32) + crv * (.5 + .5 * np.sin(t * 5.5))
        f = treptaj(u8(f), [(757, 172, 26, 24, 0), (873, 176, 26, 25, 0)], {62: .5, 63: 1, 64: 1, 65: .5}.get(i, 0))
        f = lutka(f, [
            dict(c=(818, 274), r=(74, 52), osa=(818, 262), s=(1 - .06 * go, .62 + .95 * go), jezgro=.45),
            dict(c=(522, 478), r=(40, 40), d=tuple(d[0] * 1.3), jezgro=.3), dict(c=(608, 500), r=(38, 38), d=tuple(d[0] * 1.3), jezgro=.3),
            dict(c=(965, 520), r=(230, 230), osa=(960, 660), d=(d[1][0], 3.4 * np.sin(t2 * 27)), rot=.8 * np.sin(t2 * 13)),
            dict(c=(975, 592), r=(60, 44), osa=(975, 578), s=(1, .8 + .4 * abs(np.sin(t2 * 13))), jezgro=.4),
            dict(c=(815, 190), r=(250, 230), osa=(815, 380), d=tuple(d[2]), rot=1.3 * np.sin(t * 2.2)),
            dict(c=(560, 470), r=(210, 200), osa=(560, 620), d=tuple(d[3] * .9))])
        e = ease((t - 2.4) / 2.5)
        w = 1440 + (700 - 1440) * e
        cx, cy = 800 + (566 - 800) * e, 420 + (486 - 420) * e
        udar = max(0, 1 - i / 5)
        g = kadar(f, cx, cy, w, dy=-230 * udar ** 1.4)
        if udar > 0:
            kk = int(90 * udar) | 1
            g = cv2.filter2D(g, -1, np.full((kk, 1), 1 / kk, np.float32))
        elif i < 14:
            g = drhtaj(g, 9 * (1 - (i - 5) / 9), s.r)
        s.add(g)
    s.kraj()


def pod():
    """Erin pogled sa poda. Zvuk je prigušen, slika dvostruka."""
    s = Scena("pod")
    a = grade(slika("pod"), (1.42, 1.36, 1.38), 1.0, .88)
    n = round(5.3 * FPS)
    kor = [.55, 1.45, 2.35, 3.25]
    s.mark("pod")
    for k in kor:
        s.ev.append([round(k * FPS), "korak", 1.0])
    s.ev.append([round(3.95 * FPS), "repetiranje", 1.0])
    tr = 4.35
    s.ev.append([round(tr * FPS), "odraz", 1.0])
    for i in range(n):
        t = i / FPS
        ph = np.pi * np.clip((t - kor[0] + .45) / .9, 0, 3.5)
        ide = 1 - lin(t, 3.1, 3.4)
        L, D = max(np.sin(ph), 0) * ide, max(-np.sin(ph), 0) * ide
        z = 1 + .085 * lin(t, .1, 3.3)
        f = lutka(a, [
            dict(c=(862, 230), r=(70, 110), osa=(862, 160), d=(0, -20 * L), jezgro=.5),
            dict(c=(952, 230), r=(76, 110), osa=(952, 160), d=(0, -20 * D), jezgro=.5),
            dict(c=(900, 90), r=(300, 300), osa=(900, 0), d=(7 * np.sin(ph) * ide, 0), s=(z, z), jezgro=.6),
            dict(c=(905, 775), r=(150, 150), osa=(905, 700), rot=19 * ease((t - tr) / .22), jezgro=.5)])
        ud = sum(np.exp(-(t - k) * 13) * (t >= k) for k in kor)
        g = kadar(f, 760, 430, 1440 - 80 * i / n, dy=9 * ud, rot=-1.2 + .8 * np.sin(t * .9))
        o = 12 * np.sin(t * 1.7) * (1 - .6 * lin(t, 3.4, 4.2))
        g = cv2.addWeighted(g, .62, cv2.warpAffine(g, np.float32([[1, 0, o], [0, 1, o * .25]]), (W, H), borderMode=cv2.BORDER_REFLECT), .38, 0)
        m = np.clip(((XX / W - .42) ** 2 + (YY / H - .55) ** 2) * 2.4, 0, .85)[..., None]
        g = g.astype(np.float32) * (1 - m) * (.92 + .08 * np.sin(t * 6.5))
        s.add(g)
    s.kraj()


def oko():
    s = Scena("oko")
    a = grade(slika("oko"), (1.12, 1.06, 1.06), 1.0, .95)
    v = Image.open("vodja.png").convert("RGB").resize((SW, SH)).crop((470, 20, 950, 500))
    v = np.asarray(v).astype(np.float32)
    v = v * np.clip((v.min(-1, keepdims=True) - 60) / 60, .25, 1) * 1.3
    jj = np.asarray(Image.open("atrijum.png").convert("RGB").resize((SW, SH)).crop((392, -10, 1132, 730)).resize((480, 480), Image.LANCZOS))
    jj = jj.astype(np.float32) * 1.1 + np.array((40, 26, 8), np.float32)
    cx, cy, R = 767, 433, 77
    n = round(7.0 * FPS)
    s.mark("oko")
    r2 = np.hypot(SX - cx, SY - cy)
    for i in range(n):
        t = i / FPS
        sir = 1 - .10 * np.exp(-((t - .5) / .4) ** 2) + .20 * ease((t - 3.4) / 3.2) + .012 * np.sin(t * 7)
        f = lutka(a, [dict(c=(cx, cy), r=(170, 170), s=(sir, sir), jezgro=.35)]).astype(np.float32)
        rr = R * sir * .97
        top = ease((t - 4.0) / 1.8)                           # u zenici se maska pretopi u jelku
        od = v * (1 - top) + jj * top
        rs = int(rr * 2.02)
        q = cv2.resize(od, (rs, rs), interpolation=cv2.INTER_AREA)
        z = np.zeros((SH, SW, 3), np.float32)
        x0, y0 = int(cx - rs / 2), int(cy - rs / 2)
        z[y0:y0 + rs, x0:x0 + rs] = q
        m = np.clip((rr - r2) / 5, 0, 1)[..., None] * (.80 * ease((t - .25) / .5))
        f = f * (1 - m * .5) + z * m * .85
        hal = np.exp(-((r2 - rr) / 60) ** 2)[..., None] * top * np.array((92, 58, 18), np.float32)
        f = f + hal
        e = i / n
        w = 1400 * (330 / 1400) ** (ease(e) ** 1.15)
        d = np.random.default_rng(800 + i // 2).uniform(-1, 1, 2) * (w / 1400) * 2.0
        s.add(kadar(u8(f), cx, cy, w, d[0], d[1]))
    s.kraj()


def zec_u_pozadini():
    """Vođa bande isečen iz svog crteža: stoji mirno među kupcima."""
    a = slika("banda")
    m = np.zeros((SH, SW), np.uint8)
    for o in ([(741, 148), (739, 188), (744, 200), (702, 230), (694, 300), (684, 392), (690, 424), (701, 430), (704, 400), (703, 558), (736, 563),
               (742, 600), (735, 626), (762, 630), (766, 566), (770, 566), (776, 624), (795, 622), (792, 563), (826, 560), (829, 402), (833, 430), (843, 424),
               (848, 392), (840, 300), (831, 228), (788, 200), (792, 188), (790, 148), (766, 134)],
              [(731, 62), (741, 62), (758, 132), (748, 146), (738, 120)], [(801, 62), (790, 62), (774, 132), (784, 146), (795, 120)]):
        cv2.fillPoly(m, [np.array(o)], 255, cv2.LINE_AA)
    m = m.astype(np.float32) / 255
    x0, x1, y0, y1 = 666, 868, 52, 640
    b = np.minimum(a.astype(np.float32), a.min(-1, keepdims=True).astype(np.float32) + 14)     # bez crvenog ruba
    return np.dstack([b * np.array((1.05, .95, .9), np.float32), cv2.GaussianBlur(m, (0, 0), 1) * 255])[y0:y1, x0:x1]


def zelja():
    """Prvi glitch: Erā sebi pokaže svet kakav želi. Porodica je cela. Samo jedan kupac nema lice."""
    s = Scena("zelja")
    svet = sijalice(slika("porodica"), 900, 0, SW, 720, 200, 8, [(960, 560, 190, 230)])
    ok = kadar(grade(slika("oko"), (1.3, 1.05, .8)), 767, 433, 330)
    vo = kadar(grade(slika("vodja"), (1.3, 1.2, 1.2)), 668, 292, 640)
    z = zec_u_pozadini()
    zh = 268
    zz = cv2.GaussianBlur(cv2.resize(z, (int(z.shape[1] * zh / z.shape[0]), zh), interpolation=cv2.INTER_AREA), (0, 0), .9)
    zx, zy = 1246, 420
    s.mark("klizanje")
    s.dog("klizi")
    n0 = 9
    n = round(3.5 * FPS)
    poj = round(1.75 * FPS)
    for i in range(n):
        t = i / FPS
        t2 = (i // 2) * 2 / FPS
        if i >= n - 13:                                      # smeh zapne: ista tri kadra u krug
            t2 = t = (n - 13 - 6 + (i % 3) * 2) / FPS
        f = porodica_kadar(svet, t, t2, [], 0)
        f = f.astype(np.float32) * 1.04 + 8
        if i >= poj:
            al = zz[..., 3:] / 255 * min((i - poj) / 3, 1) * .96
            f[zy:zy + zh, zx:zx + zz.shape[1]] = f[zy:zy + zh, zx:zx + zz.shape[1]] * (1 - al) + zz[..., :3] * al
        e = ease((i - poj + 6) / 26)
        g = kadar(u8(f), 760 + 120 * e, 420 - 24 * e, 1490 - 190 * e)
        if i < n0:
            g = klizi(ok, g, (i + 1) / n0, s.r)
            g = rgbsplit(g, 12 - i)
        if i == n - 13:
            s.dog("zapne")
        if i >= n - 13:
            q = (i - (n - 13)) / 13
            g = glitch(g, vo, .25 + .65 * q, s.r)
            if i in (n - 6, n - 5, n - 2, n - 1):
                g = cv2.addWeighted(g, .35, vo, .65, 0)
        s.add(g)
    s.kraj()


def naslov():
    s = Scena("naslov")
    s.mark("crno")
    for _ in range(round(1.0 * FPS)):
        s.add(CRNO)

    def tabla(jp, lat, boja, dod):
        im = Image.new("RGB", (W, H), (0, 0, 0))
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(JP, 150)
        sir = d.textlength("エラー", font=f)
        x = (W - sir) / 2
        d.text((x, 270), jp, font=f, fill=boja)
        g = ImageFont.truetype(SR, 34)
        ll = "   ".join(lat)
        d.text(((W - d.textlength("   ".join("ERĀ"), font=g)) / 2, 452), ll, font=g, fill=boja)
        h = ImageFont.truetype(SR, 19)
        d.text(((W - d.textlength(dod, font=h)) / 2, 520), dod, font=h, fill=(112, 124, 100))
        z = np.asarray(im).astype(np.float32)
        return u8(z + np.asarray(im.filter(ImageFilter.GaussianBlur(14))).astype(np.float32) * np.array((.3, .5, .35), np.float32))

    dod = "uzorak 02 · Božićno veče · epizoda 1"
    A = tabla("エラ", "ERA", (232, 230, 216), dod)
    B = tabla("エラー", "ERĀ", (150, 246, 178), dod)
    s.mark("naslov")
    n = round(3.6 * FPS)
    p = round(1.45 * FPS)
    for i in range(n):
        if i < p:
            f = u8(A * ease(i / 10).__float__()) if i < 10 else A
        elif i < p + 7:
            f = glitch(B if i % 2 else A, B, .55, s.r)
            if i == p:
                s.dog("crta")
        else:
            f = B
            if i in (p + 24, p + 25, p + 41):
                f = glitch(B, A, .3, s.r)
                s.dog("smetnja", .4)
        s.add(f)
    s.kraj()


SCENE = [ulaz, atrijum, igracke, porodica, zvucnik, tisina, ruka, mrak, banda, vodja, majka, pod, oko, zelja, naslov]


# ---------- titlovi ----------
# (scena/oznaka, pomak, trajanje, japanski, srpski); tačna vremena dolaze iz miksa preko subs.json
SUBS = [
    ("ulaz", .7, 3.4, "十二年前　クリスマス・イヴ", "Prije dvanaest godina. Božićno veče."),
    ("sestra", .6, 2.2, "うさぎさん！　かわいい！", "Zeko! Sladak je!"),
    ("otac", .4, 3.2, "さあ、もう少ししたら、帰ろうか。", "Hajde, još malo pa idemo kući."),
    ("razglas", .3, 4.8, "お客様は、直ちに、館外へ、避難してください。", "Molim sve posjetioce da odmah napuste tržni centar!"),
    ("ostavi", .1, 3.5, "エラ！　置いていけ！　また今度、来よう。早く！", "Era, sestro, ostavite to! Doći ćemo drugi put, odmah!"),
    ("vodja", .6, 2.8, "死にたくなければ、床に伏せろ。", "Ako niko neće da strada, lezite na pod!"),
    ("vodja", 4.0, 2.0, "動いたやつは、死ぬ。", "Ko se pomjeri, biće mrtav!"),
    ("majka", .4, 2.2, "頭を、上げちゃだめ！", "Ne dižite glave!"),
    ("majka", 2.7, 1.8, "絶対に、だめ！", "Ni slučajno!"),
    ("oko", .6, 2.9, "これは、本当じゃない。", "Ovo nije stvarno…"),
    ("oko", 3.9, 2.8, "目が、覚めるんだ。", "Probudiću se…"),
]


def subplate(jp, sr, y0=654):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f1, f2 = ImageFont.truetype(JP, 25), ImageFont.truetype(SR, 30)
    for t, f, y, c in ((jp, f1, y0, (214, 222, 196, 255)), (sr, f2, y0 + 36, (246, 246, 238, 255))):
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c, stroke_width=3, stroke_fill=(8, 10, 9, 235))
    return np.asarray(im).astype(np.float32)


def vremena(imena):
    cues, ev, n = {}, [], 0
    for ime in imena:
        c = json.load(open(f"cues_{ime}.json"))
        cues[ime] = round(n / FPS, 3)
        cues.update({k: round((n + v) / FPS, 3) for k, v in c["cues"].items()})
        ev += [[round((n + a) / FPS, 3), b, j] for a, b, j in c["ev"]]
        n += c["n"]
    cues["kraj"] = round(n / FPS, 3)
    return cues, ev


def spoji(imena, izlaz, subs):
    cues, ev = vremena(imena)
    tit = []
    for q, (zn, p, d, jp, sr) in enumerate(SUBS):
        if zn in cues:
            a, b = subs[q] if subs else (cues[zn] + p, cues[zn] + p + d)
            tit.append((a, b, subplate(jp, sr, 40 if zn == "ulaz" else 654)))    # natpis mesta ide gore, da se vide koraci
    r = np.random.default_rng(5)
    vig = 1 - .20 * np.clip(((XX / W - .5) ** 2 + (YY / H - .5) ** 2) * 2.0, 0, 1)[..., None]
    zrno = [r.normal(0, 4.2, (H, W, 1)).astype(np.float32) for _ in range(8)]
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", izlaz], stdin=subprocess.PIPE)
    b0, b1 = (round(cues["crno"] * FPS), round(cues["naslov"] * FPS)) if "crno" in cues else (-1, -1)
    i = 0
    for ime in imena:
        src = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"rola_{ime}.mkv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        while True:
            buf = src.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            if not b0 <= i < b1:
                x = f.astype(np.float32) * vig + zrno[(i // 2) % 8]
                t = i / FPS
                for a, b, p in tit:
                    if a <= t < b:
                        al = p[..., 3:] / 255 * min(1, (t - a) / .12, (b - t) / .12)
                        x = x * (1 - al) + p[..., :3] * al
                f = u8(x)
            enc.stdin.write(f.tobytes())
            i += 1
        src.wait()
    enc.stdin.close()
    enc.wait()
    cues["_ev"] = ev
    return cues


def uradi(ime):
    globals()[ime]()
    return ime


if __name__ == "__main__":
    subs = json.load(open(sys.argv[1])) if len(sys.argv) > 1 and os.path.exists(sys.argv[1]) else None
    svi = [f.__name__ for f in SCENE]
    trazi = sys.argv[2].split(",") if len(sys.argv) > 2 else svi
    if trazi != ["spoji"]:
        with ProcessPoolExecutor(min(4, os.cpu_count() or 2)) as p:
            for q in p.map(uradi, trazi):
                print("gotova scena", q, flush=True)
    if len(sys.argv) <= 2 or trazi == ["spoji"]:
        c = spoji(svi, "pic.mp4", subs)
        json.dump(c, open("cues.json", "w"), indent=1)
        print({k: v for k, v in c.items() if k != "_ev"}, len(c["_ev"]), "događaja")
    else:
        spoji(trazi, f"pic_{'_'.join(trazi)[:40]}.mp4", None)
    print("GOTOVO")
