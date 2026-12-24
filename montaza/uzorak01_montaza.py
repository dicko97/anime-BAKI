#!/usr/bin/env python3
"""ERĀ · uzorak 01 · „Povratak u stan" · VERZIJA 3 — montaža slike (24 fps, 1344x768).

Ulazi (u istom folderu):
  snimci   A.mp4 B.mp4 C.mp4
  crteži   k2_soba kutija_prazna kutija_puna mandarine mandarina_kutija leze oko_strah klek
           ruke_kutija vizija senka_ruka covek_glic sta_vidi ruka_senka okret trzaj cerenje
           oko_crveno (svi .png)
Izlaz: pic.mp4 (bez zvuka) i cues.json (vremena rezova + svaki glitch, udar i mrak za miks).

Pokretanje: uzorak01_montaza.py [subs.json]            ceo uzorak
            uzorak01_montaza.py subs.json kutija,baka  samo te celine, za brzu proveru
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
    g = ImageFont.truetype(SR, 34)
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


TAG = "" if len(sys.argv) < 3 else "_" + sys.argv[2].split(",")[0]
frames, cues, EV = Rola(f"rola{TAG}.mkv"), {}, []
CRNO = np.zeros((H, W, 3), np.uint8)
BELO = np.full((H, W, 3), (255, 246, 222), np.uint8)
BLEDO = np.full((H, W, 3), (226, 244, 224), np.uint8)
OKO_K = (754, 390, 92)                                     # zenica na crtežu oko_strah: x, y, poluprečnik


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


# ---------- crteži kao ravni za animaciju ----------
def niz(ime, okreni=False):
    im = crtez(ime)
    return np.asarray(im.transpose(Image.FLIP_LEFT_RIGHT) if okreni else im).copy()


def poligon(sh, tacke, pero=2.0, dx=0):
    m = np.zeros(sh[:2], np.uint8)
    cv2.fillPoly(m, [np.int32([(x + dx, y) for x, y in tacke])], 255)
    return cv2.GaussianBlur(m, (0, 0), pero).astype(np.float32) / 255 if pero else m.astype(np.float32) / 255


def popuni(a, m, k=4, zrno=0.0):
    """Podloga ispod predmeta: rupa m se zatvori iz okoline (u maloj veličini, pa nazad)."""
    h, w = a.shape[:2]
    s = cv2.resize(a, (w // k, h // k), interpolation=cv2.INTER_AREA)
    ms = (cv2.resize(m.astype(np.float32), (w // k, h // k), interpolation=cv2.INTER_AREA) > .02).astype(np.uint8)
    f = cv2.resize(cv2.inpaint(s, cv2.dilate(ms, np.ones((3, 3), np.uint8)), 5, cv2.INPAINT_TELEA), (w, h),
                   interpolation=cv2.INTER_CUBIC).astype(np.float32)
    if zrno:
        vp = a.astype(np.float32) - cv2.GaussianBlur(a.astype(np.float32), (0, 0), 5)
        f += np.roll(vp, (int(h * .32), int(w * .30)), (0, 1)) * zrno
    mm = np.clip(cv2.GaussianBlur(cv2.dilate(m.astype(np.float32), np.ones((7, 7))), (0, 0), 2.5), 0, 1)[..., None]
    return u8(a * (1 - mm) + f * mm)


def uzmi(m, mx, my, van=1.0):
    return cv2.remap(m.astype(np.float32), mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_CONSTANT, borderValue=van)


def uzmi3(a, mx, my):
    return cv2.remap(a.astype(np.float32), np.float32(np.clip(mx, 0, a.shape[1] - 1)), np.float32(np.clip(my, 0, a.shape[0] - 1)),
                     cv2.INTER_LINEAR)


KOST = np.stack([np.interp(np.arange(256), (0, 40, 110, 190, 255), c) for c in
                 ((2, 26, 112, 214, 246), (4, 34, 130, 230, 252), (5, 32, 112, 200, 226))], -1).astype(np.float32)


def vizija(a, i, ivica=True, ton=.45, bloom=.42):
    """Vizija moći: bolesno bledozelena, tvrde crne senke, crn rub bez žara. Nije sećanje, sećanje je toplo."""
    j = i // 2
    r = np.random.default_rng(3100 + j)
    dx, dy = r.uniform(-2, 2, 2)
    a = cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    f = a.astype(np.float32)
    s = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    l = np.clip((f * (0.299, 0.587, 0.114)).sum(-1), 0, 255).astype(np.uint8)
    f = f * (1 - ton) + KOST[l] * ton
    sj = np.clip(cv2.resize(cv2.GaussianBlur(np.clip(s - 110, 0, 255), (0, 0), 14), (W, H)), 0, 255)
    f = (f + sj * bloom * np.array((.82, 1.0, .84), np.float32)) * (1 + r.uniform(-.06, .06))
    if ivica:
        f *= 1 - np.clip(IVICA * 1.1, 0, 1)[..., None]
    x = int(r.integers(20, W - 20))
    f[:, x:x + 1] = f[:, x:x + 1] * .6 + 220 * .4
    for _ in range(6):
        cv2.circle(f, (int(r.integers(0, W)), int(r.integers(0, H))), int(r.integers(1, 3)),
                   (6, 8, 7) if r.random() < .6 else (225, 245, 228), -1)
    return u8(f)


# --- V1: senka koja se izdužuje kroz hodnik
viz = niz("vizija")
VH, VW = viz.shape[:2]
VY, VX = np.mgrid[0:VH, 0:VW].astype(np.float32)
_sen = [(552, 864), (552, 772), (590, 744), (700, 690), (775, 622), (828, 570), (866, 520), (872, 478), (912, 425),
        (940, 372), (948, 330), (962, 296), (958, 262), (962, 238), (978, 218), (994, 222), (997, 300), (992, 402),
        (996, 418), (1012, 428), (992, 492), (956, 532), (908, 612), (886, 662), (858, 722), (838, 782), (812, 864)]
_mv = poligon(viz.shape, _sen, 0, -12) * (viz.astype(np.float32).mean(-1) < 62)
_mv = cv2.morphologyEx(_mv.astype(np.float32), cv2.MORPH_CLOSE, np.ones((9, 9)))
_mv = cv2.dilate(_mv, np.ones((9, 13))) * (1 - poligon(viz.shape, [(1000, 200), (1000, 300), (993, 408), (1004, 416),
                                                                   (1008, 424), (1100, 424), (1100, 200)], 0, -12))
_mv *= (VX > 556) | (VY < 700)
cist = viz.astype(np.float32).copy()
for _y in range(205, VH):                                  # pod i zid se dopune red po red, sa ivica oko senke
    _x = np.flatnonzero(_mv[_y])
    if len(_x):
        x0, x1 = _x[0], _x[-1]
        L = np.median(viz[_y, x0 - 12:x0 - 1], 0) if _y < 730 else None
        D = np.median(viz[_y, x1 + 2:x1 + 16], 0) if _y > 440 else L     # iznad 440 desno je čovekov kaput
        L = D * .74 if L is None else L
        k = np.linspace(0, 1, x1 - x0 + 1)[:, None]
        cist[_y, x0:x1 + 1] = L * (1 - k) + D * k
_vis = viz.astype(np.float32) - cv2.GaussianBlur(viz.astype(np.float32), (0, 0), 6)
_zr = np.roll(_vis, -150, 1) * (np.roll(_mv, -150, 1) < .5)[..., None] * (VY > 440)[..., None]
_g = cv2.GaussianBlur(cist, (0, 0), sigmaX=5, sigmaY=1.3) + np.clip(_zr, -22, 22) * .8 + rng.normal(0, 2.5, (VH, VW, 1))
_mm = cv2.GaussianBlur(_mv, (0, 0), 1.3)[..., None]
cist = cist * (1 - _mm) + _g * _mm
mat = np.clip((viz.astype(np.float32).mean(-1) + 2) / (cist.mean(-1) + 2), 0, 1)
mat = 1 - (1 - mat) * cv2.GaussianBlur(_mv, (0, 0), 1.2)
_osa = np.array([(216, 978), (240, 978), (285, 971), (340, 954), (400, 944), (455, 930), (500, 910), (545, 888),
                 (610, 842), (690, 772), (760, 701), (864, 686)], np.float32)
osa = lambda y: np.interp(y, _osa[:, 0], _osa[:, 1] - 12)


def hodnik(g):
    """g 0-1: koliko je senka prešla puta od njegovih nogu do čoveka."""
    if g >= 1:
        return viz
    if g <= .02:
        return u8(cist)
    yp = 863 - (863 - VY) / g
    P = lambda y: np.maximum(y - 150, 70)
    r = P(np.maximum(yp, 216)) / P(VY)
    r = 1 + (r - 1) * .8
    xp = osa(yp) + (VX - osa(VY)) * r
    m = uzmi(mat, xp, np.where(yp < 212, -50, yp))
    m = np.where((VX < 562) & (VY > 560), 1, m)
    return u8(cist * m[..., None])


# --- V2: šaka od senke na kaputu
sr = niz("senka_ruka")
_sl = sr.astype(np.float32).mean(-1)
_sp = poligon(sr.shape, [(375, 864), (470, 700), (500, 620), (462, 530), (478, 420), (520, 398), (560, 480), (572, 290),
                         (650, 212), (690, 280), (772, 172), (792, 196), (760, 330), (852, 252), (874, 274), (800, 420),
                         (900, 366), (918, 392), (800, 560), (742, 700), (655, 864)], 0, -12)
sak = cv2.GaussianBlur(cv2.morphologyEx(((_sl < 15) * _sp).astype(np.float32), cv2.MORPH_CLOSE, np.ones((5, 5))), (0, 0), 1.0)
_zel = ((sr[..., 1].astype(int) > 58) & (sr[..., 1] > sr[..., 0] * 1.35) & (VX > 630) & (VX < 1330) & (VY > 140) & (VY < 690))
puk = np.clip(cv2.GaussianBlur(cv2.dilate(_zel.astype(np.float32), np.ones((19, 25))), (0, 0), 3) * 1.5, 0, 1)
kaput = popuni(sr, np.maximum(sak, (puk > .3).astype(np.float32)))
zel = cv2.GaussianBlur(sr.astype(np.float32) * _zel[..., None], (0, 0), 9) * np.array((.8, 3.2, 1.4), np.float32)


def dodir_senke(dy, stezaj, front, sjaj, klizi):
    """dy: koliko je šaka još ispod kadra; front: dokle su pukotine stigle; klizi: pomak traka kaputa."""
    f = kaput.astype(np.float32)
    if front > 0:
        k = (puk * np.clip((front - VX) / 40, 0, 1))[..., None]
        f = f * (1 - k) + sr * k + zel * k * sjaj
    c = 640
    m = uzmi(sak, c + (VX - c) * (1 + .22 * stezaj), VY - dy, 0)[..., None]
    f = u8(f * (1 - m) + np.array((3, 3, 5), np.float32) * m)
    if klizi:
        for n, (y0, y1) in enumerate(((150, 268), (268, 372), (372, 496), (496, 600), (600, 690))):
            d = klizi * (1, -.7, 1.3, -1, .6)[n]
            x = np.arange(VW)                              # od prstiju udesno traka se razvlači, pa klizi
            f[y0:y1] = f[y0:y1][:, np.clip(x - d * np.clip((x - 610) / 170, 0, 1), 0, VW - 1).astype(int)]
    return f


# --- V5: prava šaka miruje, senka ne
rs = niz("ruka_senka", True)


def ziva_senka(s, ugao, sirina=0.0, talas_=0.0):
    """Senka prave šake: dužina, ugao i širina prstiju se menjaju sami od sebe, a šaka se ne pomera.
    Savija se sam crtež, samo u polju senke, pa pod ispod nje ne mora da se izmišlja."""
    zx, zy = 1536 - 690 - 12, 690
    dx, dy = VX - zx, VY - zy
    ox, oy = -.50, -.866                                   # osa senke (posle okretanja ide gore ulevo)
    u, v = dx * ox + dy * oy, -dx * oy + dy * ox
    k = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    w = k(u, 200, 480) * (1 - k(np.abs(v), 300, 500))
    a = (np.deg2rad(ugao) + talas_ * np.sin(u / 80)) * w
    ca, sa = np.cos(a), np.sin(a)
    su, sv_ = u * ca + v * sa, -u * sa + v * ca
    su = su / (1 + (s - 1) * w)
    sv_ = sv_ * (1 + sirina * w)
    return cv2.remap(rs, (zx + su * ox - sv_ * oy).astype(np.float32), (zy + su * oy + sv_ * ox).astype(np.float32),
                     cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)


# --- mandarina koja se dokotrlja do kutije
mk = niz("mandarina_kutija")
MX, MY, MR = 650 - 12, 596, 93
_el = np.clip((1 - ((VX - MX) / 94) ** 2 - ((VY - MY) / 95) ** 2) * 20, 0, 1)
_sp0 = mk[MY - 100:MY + 100, MX - 100:MX + 100].copy()
for _k in range(200):                                      # levi rub je iza kutije: dopuni ga bojom kore
    _sp0[_k, :34] = _sp0[_k, 36]
_sm = _el[MY - 100:MY + 100, MX - 100:MX + 100]
_rupa = ((VX > 560 - 12) & (((VX - MX) / 104) ** 2 + ((VY - MY) / 106) ** 2 < 1)).astype(np.float32)
_kut = 1 - np.clip((VX - (598 - 12 - 30 * (VY - 245) / 483)) / 2, 0, 1)            # sve levo od ivice kutije
_dop = uzmi3(mk, VX + 190, VY + np.interp(VY, (590, 660), (32, 74)))
_rm2 = cv2.GaussianBlur(_rupa, (0, 0), 3)[..., None]
mk_cist = mk * (1 - _rm2) + _dop * _rm2
mk_cist = mk_cist * (1 - _kut[..., None]) + mk * _kut[..., None]


def kotrlja(dx, blur=0):
    if dx <= 0:
        return mk
    f = mk_cist.copy()
    sen = np.clip(1.15 - ((VX - MX - dx - 20) / 112) ** 2 - ((VY - MY - 88) / 20) ** 2, 0, 1) * .75
    f *= (1 - sen * (1 - _kut))[..., None]
    R = cv2.getRotationMatrix2D((100, 100), -np.rad2deg(dx / MR), 1)
    s = cv2.warpAffine(_sp0, R, (200, 200), borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    l = np.clip(.78 + .34 * (np.mgrid[0:200, 0:200][1] - 70) / 100, .55, 1.08)[..., None]     # svetlo ostaje sa desne strane
    s = np.clip(cv2.GaussianBlur(s, (0, 0), 1 + blur) * l, 0, 255)
    x0, y0 = int(MX + dx) - 100, MY - 100
    x1 = min(x0 + 200, VW)
    if x1 > x0:
        a = (_sm[:, :x1 - x0] * (1 - _kut[y0:y0 + 200, x0:x1]))[..., None]
        f[y0:y0 + 200, x0:x1] = f[y0:y0 + 200, x0:x1] * (1 - a) + s[:, :x1 - x0] * a
    return u8(f)


slika = lambda a: Image.fromarray(a)
CEO = lambda a: np.asarray(slika(a).resize((W, H), Image.LANCZOS))
SAMO = sys.argv[2].split(",") if len(sys.argv) > 2 else None                       # provera: samo neke celine


def deo(ime):
    return SAMO is None or ime in SAMO


leze, oko, man, klek, ruk = (crtez(x) for x in ("leze", "oko_strah", "mandarine", "klek", "ruke_kutija"))
prazna, puna = crtez("kutija_prazna"), crtez("kutija_puna")
okr, cer, trz, ocr, cov, sv = (crtez(x) for x in ("okret", "cerenje", "trzaj", "oko_crveno", "covek_glic", "sta_vidi"))

# oko u kome se vidi prazna kutija
_o = np.asarray(oko).astype(np.float32)
_ox, _oy, _or = OKO_K
_kk = np.asarray(prazna.crop((190, 60, 1230, 800)).resize((int(_or * 2.5), int(_or * 1.9)), Image.LANCZOS)).astype(np.float32) * 1.25
_sl_ = np.zeros_like(_o)
_h2, _w2 = _kk.shape[:2]
_sl_[_oy - _h2 // 2:_oy - _h2 // 2 + _h2, _ox - _w2 // 2:_ox - _w2 // 2 + _w2] = _kk
_km = np.clip((1 - np.sqrt((VX - _ox) ** 2 + (VY - _oy) ** 2) / _or) * 6, 0, 1)[..., None]
oko_k = slika(u8(_o * (1 - _km) + _sl_ * _km * .92))

# == 1. ULAZAK ==============================================================
if deo("ulaz"):
    add(clip("A.mp4", 0.9, 6.0833, 1.28), "vrata")
    add(clip("A.mp4", 6.0833, 9.0833, 1.22), "prag")
    mark("soba")
    s = clip("A.mp4", 9.0833, 11.0)
    treper = {24: .62, 25: .5, 26: .9, 36: .55, 37: .38, 38: .82, 39: .45}
    for i, f in enumerate(s):
        if i in (24, 36):
            ev("treper", .6)
        frames.append(svetlo(f, treper[i]) if i in treper else f)
    mark("oci")
    for i, f in enumerate(clip("B.mp4", 1.1, 3.0, 1.3)):
        puls = 1 + .10 * np.exp(-((i % 13) / 3.2))         # lice „bije" sa srcem
        frames.append(drhtaj(svetlo(f, puls * (.62 if i in (20, 21) else 1)), .6 + 2.6 * i / 34))

# == 2. KUTIJA ==============================================================
if deo("kutija"):
    mark("ka_kutiji")                                      # pogled poleti pravo na štek
    ev("polet", 1.0)
    soba = crtez("k2_soba")
    N = 13
    for i in range(N):
        ac = np.zeros((H, W, 3), np.float32)
        for k in range(9):                                 # zumiranje sa razmazom ka sredini
            e = min(1, ((i + k / 9) / N)) ** 2.1
            w = float(np.exp(np.log(.20) * e))
            ac += zum(soba, .50 + .20 * min(1, e * 1.25), .50 + .315 * min(1, e * 1.25), w)
        frames.append(drhtaj(u8(ac / 9), 1 + 4 * i / N))
    mark("kutija")
    ev("udar", 1.0)
    N = round(1.75 * FPS)
    for i in range(N):
        e = ease(i / N)
        f = zum(prazna, .50 - .005 * e, .50 + .105 * e, .985 - .42 * e)
        k = 1.35 - .27 * min(i / 6, 1) + .07 * np.exp(-((i - 8) % 14) / 3)
        f = svetlo(f, k * (.55 if i in (19, 20) else 1))
        frames.append(drhtaj(f, 9 * np.exp(-i / 3.5)) if i < 12 else f)
    mark("puna")                                           # kakva je bila: pune tri godine smena
    ev("blic", .8)
    frames.append(BELO)
    N = round(.95 * FPS)
    for i in range(N):
        frames.append(secanje(zum(puna, .50, .50, .98 - .10 * i / N), i + 400, ivica=False, ton=.35, bloom=.42))
    mark("nema")                                           # puna, prazna, puna, prazna
    for n, (iz, d) in enumerate(((prazna, 3), (puna, 2), (prazna, 3), (puna, 1), (prazna, 2), (puna, 1))):
        if n % 2 == 0:
            ev("glitch", .45 + .1 * n)
        for i in range(d):
            f = zum(iz, .49, .60, .62 - .03 * n)
            f = f if iz is prazna else secanje(f, i + 440, ivica=False, ton=.4, bloom=.4)
            frames.append(glitch(f, zum(puna if iz is prazna else prazna, .5, .6, .6), .42) if i == 0 else f)
    mark("nema_nicega")
    ev("udar", .7)
    N = round(.8 * FPS)
    for i in range(N):
        frames.append(svetlo(zum(prazna, .485, .625, .335 - .025 * i / N), 1.18 - .1 * i / N))
    mark("oko1")
    ev("udah", 1.0)
    for i in range(round(.80 * FPS)):
        e = ease(i / 12)
        frames.append(drhtaj(zum(oko_k, .50, .47, .92 - .46 * e), 1.5 + 5 * e))
    mark("mandarine")
    ev("pad", 1.0)
    for i in range(round(.95 * FPS)):
        f = zum(man, .5, .52, .90 + .10 * ease(i / 23))
        d = np.exp(-i / 4.5)
        if i < 5:                                          # razmaz pri udaru
            k = 2 * (11 - 2 * i) + 1
            f = cv2.filter2D(f, -1, np.ones((k, 1), np.float32) / k)
        frames.append(drhtaj(f, 16 * d) if d > .05 else f)
    mark("mandarina")                                      # jedna se dokotrlja do kutije, a iza kutije...
    ev("kotrlja", 1.0)
    put_ = [round(760 * (1 - i / 17) ** 1.35) for i in range(17)]
    N = round(2.05 * FPS)
    for i in range(N):
        a = kotrlja(put_[i], max(0, 2.2 - i * .16)) if i < 17 else mk
        if i == 17:
            ev("tok", 1.0)
        e = ease((i - 25) / 13)
        f = zum(slika(a), .42 + .37 * e, .56 - .18 * e, .84 - .46 * e)
        if 27 <= i <= 34:
            f = cv2.GaussianBlur(f, (0, 0), 1 + 2.6 * np.sin((i - 26) / 9 * np.pi))
        if i in (42, 43, 46):
            f = svetlo(f, .45)
        frames.append(drhtaj(f, 5) if 17 <= i < 20 else f)

# == 3. BAKA ================================================================
if deo("baka"):
    mark("mrak1")
    mrak(8)
    for n0, n1, w in ((2, 5, .50), (3, 6, .54)):           # sijalica pokušava da upali
        ev("varnica", .8)
        frames.extend([svetlo(zum(leze, .36, .47, w), .72)] * n0)
        mrak(n1)
    mark("senka")
    ev("udar", 1.0)
    N = round(2.75 * FPS)
    for i in range(N):
        e = 1 - (1 - min(i / (1.9 * FPS), 1)) ** 3         # brz trzaj unazad pa smirivanje
        f = ljuljanje(zum(leze, .36 + .14 * e, .47 + .03 * e, .50 + .50 * e), i * .17, .15)
        k = 1.25 - .25 * min(i / 5, 1)
        f = svetlo(f, k * (.6 if i in (41, 42, 58) else 1))
        frames.append(drhtaj(f, 7 * np.exp(-i / 4)) if i < 14 else f)
    mark("bljesak")                                        # kakva je bila (toplo = sećanje), pa nazad na pod
    ev("blic", .7)
    topla = clip("B.mp4", 4.1667, 5.0)
    frames.append(BELO)
    for i in range(14):
        frames.append(secanje(topla[i], i, ivica=False, ton=.5, bloom=.5))
    frames.append(BELO)
    mark("oko2")
    ev("udar", .55)
    ev("udah", 1.0)
    for i in range(round(.85 * FPS)):
        e = ease(i / 13)
        frames.append(drhtaj(zum(oko, .50, .47, .80 - .34 * e), 1.5 + 5 * e))
    mark("klek")
    ev("udar", .8)
    N = round(3.2 * FPS)
    for i in range(N):
        e = ease(i / (N * .92))
        f = ljuljanje(zum(klek, .60 - .10 * e, .36 + .14 * e, .56 + .44 * e), i * .15, .26)
        frames.append(svetlo(f, .55 if i in (50, 51, 66) else 1.12))

# == 4. SLOM ================================================================
if deo("slom"):
    mark("ruke")
    ev("drvo", 1.0)
    N = round(1.45 * FPS)
    for i in range(N):
        f = grade(zum(ruk, .50, .50 + .03 * i / N, .97 - .17 * ease(i / N)), gain=(1.35, 1.32, 1.24), gamma=.90)
        frames.append(drhtaj(f, (1.0 + 2.2 * i / N) * (1 if (i // 2) % 2 else .3)))
    mark("stop_kadar")
    ev("glitch", 1.0)
    hold = frames.zadnji
    for i in range(14):
        f = shift(hold, -int(46 * ease(i / 9)))
        frames.append(glitch(f, zum(puna, .5, .5, .9), .75) if i in (2, 3, 7, 8, 12, 13) else rgbsplit(f, 4))
    mark("slom")                                           # plač; vizija počinje da probija ispod slike
    s2 = clip("C.mp4", 4.55, 8.6, 1.28)
    prob = {30: .35, 31: .4, 49: .55, 50: .6, 51: .62, 62: .75, 63: .8, 64: .85, 65: .9}
    for i, f in enumerate(s2):
        if i in (30, 49, 62):
            ev("proboj", .5 + i / 130)
        if i in prob:
            f = glitch(vizija(CEO(hodnik(prob[i])), i), f, .3 + i / 200)
        elif i in (29, 32, 48, 52, 61, 66, 71, 74):
            f = glitch(f, vizija(CEO(viz), i), .22 + i / 180)
        if i >= len(s2) - 8:
            k = (i - len(s2) + 9) / 8
            f = u8(f.astype(np.float32) * (1 - k * .8) + BLEDO * k * .95)
        frames.append(f)

# == 5. VIZIJA: SENKA DODIRUJE ČOVEKA =======================================
if deo("vizija"):
    mark("vizija")
    ev("vizija", 1.0)
    N = round(2.55 * FPS)
    for i in range(N):
        t = i / FPS
        g = 0 if t < .55 else min(1, ((t - .55) / 1.35)) ** 1.7
        a = hodnik(g if g >= 1 else round(g * 60) / 60)
        if i == 13:
            ev("senka_puzi", 1.35)
        w = 1 - .24 * ease((t - .35) / 2.0)
        f = zum(slika(a), .50 + .14 * ease((t - .5) / 1.8), .50 - .09 * ease((t - .5) / 1.8), w)
        f = vizija(f, i)
        k = max(0, 1 - i / 8)
        frames.append(u8(f.astype(np.float32) * (1 - k) + BLEDO * k))
    mark("miruje")                                         # njegova prava šaka visi. On ga nije ni pipnuo.
    for i in range(round(.6 * FPS)):
        frames.append(vizija(zum(slika(viz), .385, .80, .40 - .02 * i / 14), i + 70))
    mark("senka_ruka")
    ev("puzi", .85)
    N, KON = round(1.75 * FPS), round(.88 * FPS)
    for i in range(N):
        j = 2 * (i // 2)
        if i < KON:
            e = 1 - (1 - j / KON) ** 1.8
            a = dodir_senke(560 * (1 - e), 1 - .4 * e, 0, 0, 0)
        else:
            q = (i - KON) / (N - KON)
            a = dodir_senke(0, .6 * max(0, 1 - q * 5), 640 + 760 * min(1, q * 2.6), .5 + 1.2 * abs(np.sin(i * 1.3)),
                            int(4 + 50 * q ** 1.5) if q > .22 else 0)
        if i == KON:
            ev("dodir", 1.2)
        f = zum(slika(a), .50, .50 - .04 * i / N, .98 - .12 * i / N)
        if i >= KON:
            f = talas(f, W * .50, H * .36, (i - KON) / FPS + .06, 12, 600, 70)
            f = drhtaj(f, 7 * np.exp(-(i - KON) / 4))
        f = vizija(f, i + 90, ivica=False, ton=.15)
        if i in (KON, N - 3, N - 1):
            f = glitch(f, CRNO, .5)
        frames.append(f)
    mark("kartica1")
    ev("kartica", 1.0)
    k1 = kartica("見ろ", "Gledaj.", velicina=300)
    for i in range(15):
        frames.append(glitch(k1, CRNO, .3) if i in (0, 1) else k1)

    mark("covek")                                          # čovek se kvari kao snimak
    ev("glitch", .8)
    ev("covek", 1.0)
    N = round(1.95 * FPS)
    sv_a = grade(np.asarray(sv), gamma=.80)                # kapuljaši u vratima moraju da se vide
    lice = np.clip((1 - ((VX - 742) / 66) ** 2 - ((VY - 175) / 96) ** 2) * 5, 0, 1)[..., None]
    mala = cv2.resize(sv_a, (330, 189), interpolation=cv2.INTER_AREA)
    u_licu = np.zeros((VH, VW, 3), np.float32)
    u_licu[80:80 + 189, 742 - 165:742 + 165] = mala
    cva = np.asarray(cov).astype(np.float32)
    for i in range(N):
        e = i / N
        k = np.clip((e - .30) * 1.7, 0, 1) * (1 if (i // 2) % 3 else .35)          # u crnom licu se nešto pojavi
        a = u8(cva * (1 - lice * k) + u_licu * 1.25 * lice * k)
        z = ease((e - .62) / .38) ** 1.4
        w = float(np.exp(np.log(.98) * (1 - z) + np.log(.115) * z))
        f = zum(slika(a), .50 - .012 * z, .50 - .285 * z, w)
        am = .25 + .75 * abs(np.sin(i * .55)) * min(1, .4 + e)
        if i % 6 in (0, 1, 3):
            f = tear(f, int(30 + 110 * am), 9, 60)
        elif i % 6 == 4:
            f = np.maximum(svetlo(f, .8), svetlo(shift(f, int(60 + 60 * e)), .5))
        f = rgbsplit(f, int(2 + 9 * am))
        if i in (9, 21, 31):
            ev("glitch", .5 + .4 * e)
            f = glitch(f, zum(sv, .5, .5, .8), .6)
        frames.append(vizija(drhtaj(f, 2 + 5 * am), i + 140, ivica=False, ton=.25, bloom=.3))

    mark("sta_vidi")                                       # ono što on vidi, a Erā bira
    ev("sta_vidi", 1.0)
    N = round(2.55 * FPS)
    OCI = [(948, 458, 10), (595, 451, 16), (467, 395, 22), (1080, 405, 27), (564, 161, 31), (205, 259, 37), (1355, 280, 37)]
    crv = np.zeros((VH, VW), np.float32)
    ar = sv_a.astype(int)
    crv[(ar[..., 0] > 70) & (ar[..., 0] > ar[..., 1] * 1.6) & (ar[..., 0] > ar[..., 2] * 1.6)] = 1
    crv = cv2.dilate(crv, np.ones((5, 5)))
    ugas = sv_a.astype(np.float32) * (1 - crv[..., None]) + np.array((6, 7, 9), np.float32) * crv[..., None]
    for i in range(N):
        t, e = i / FPS, i / N
        a = ugas.copy()
        for x, y, n0 in OCI:
            if i >= n0:
                if i == n0:
                    ev("oko_pali", .5 + .5 * (n0 > 30))
                r2 = (VX - x + 12) ** 2 + (VY - y) ** 2
                m = np.clip(crv * (r2 < 26 ** 2), 0, 1)[..., None]
                pr = 1 + 1.2 * np.exp(-(i - n0) / 4)
                a = a * (1 - m) + sv_a * m * 1.25 + np.exp(-r2 / (2 * 6.5 ** 2))[..., None] * np.array((95, 4, 3)) * pr
        a = u8(a)
        # zidovi dišu, voda se talasa
        d = 7 * np.sin(2 * np.pi * (t * .9 - np.sqrt((VX - 763) ** 2 + (VY - 510) ** 2) / 420))
        vod = np.clip((VY - 560) / 90, 0, 1)
        nx = VX + (VX - 763) / 763 * d + vod * 9 * np.sin(VY / 9 + t * 11)
        a = cv2.remap(a, nx.astype(np.float32), (VY + (VY - 510) / 432 * d).astype(np.float32), cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_REFLECT)
        z = ease(e) * .5 + .5 * e ** 3
        f = zum(slika(a), .505, .50 + .09 * z, 1 - .42 * z)
        f = cv2.warpAffine(f, cv2.getRotationMatrix2D((W / 2, H * .55), 2.4 * np.sin(t * 1.7) + 5 * e ** 3, 1.045), (W, H),
                           borderMode=cv2.BORDER_REFLECT)
        if i in (0, 1, 22, 37, 38, N - 4, N - 3, N - 1):
            if i in (22, 37, N - 4):
                ev("glitch", .4 + .5 * e)
            f = glitch(f, zum(cov, .5, .4, .8), .35 + .5 * e)
        frames.append(vizija(f, i + 200, ton=.25, bloom=.34))

# == 6. NJEGOVA SENKA =======================================================
if deo("senka_ziva"):
    mark("povratak")                                       # rez na njega: hladno, stvarno
    ev("udah", .8)
    for i in range(9):
        frames.append(drhtaj(zum(oko, .50, .47, .60 - .02 * i), 3))
    mark("dlan")                                           # prava šaka leži mirno. Senka te šake ne.
    ev("dlan", 1.0)
    N = round(2.75 * FPS)
    MRK = {0: .10, 1: .10, 2: .62, 3: .16, 4: .8, 33: .12, 34: .10, 35: .5, 46: .10, 47: .08, 48: .45, 56: .1, 57: .1}
    for i in range(N):
        j = 3 * (i // 3)                                   # senka se miče „na trojke"
        if i < 33:                                         # prsti se polako rašire
            q = ease((j - 13) / 17)
            p = (.99 + .02 * q, -2.5 * q, .24 - .27 * q, .010 * np.sin(j * .7) * q)
        elif i < 46:                                       # posle svakog mraka druga poza, sve veća
            p = (1.03, 5.0 + .8 * np.sin(j), -.14 + .06 * np.sin(j * 1.3), .025 * np.sin(j * .9))
        elif i < 56:
            p = (1.05, -6.0 - .8 * np.sin(j), .10 + .08 * np.sin(j * 1.1), .03 * np.sin(j * .8 + 1))
        else:                                              # i na kraju se stegne kao da nešto drži
            q = ease((i - 57) / 6)
            p = (1.04 - .10 * q, 1.5, -.12 + .72 * q, .02)
        if i == 13:
            ev("senka_puzi", .9)
        if i in (2, 33, 46, 56):
            ev("treper", .8)
        w = .94 - .05 * ease(i / 33) - (.07 if i >= 34 else 0) - (.08 if i >= 47 else 0)
        f = grade(zum(slika(ziva_senka(*p)), .50, .53 - (.05 if i >= 47 else 0), w), gain=(1.62, 1.58, 1.46), gamma=.92)
        f = svetlo(f, MRK.get(i, 1))
        if i in (44, 45, 62, 63, 64, 65):
            if i in (44, 62):
                ev("glitch", .35 + (i - 44) / 50)
            f = glitch(f, vizija(CEO(sr), i, ivica=False), .3 + (i - 44) / 50)
        frames.append(drhtaj(f, .5 + 1.4 * i / N))
    mark("kartica2")
    ev("kartica", .8)
    k2 = kartica("今のは、何だ", "Šta je ovo bilo?", velicina=170)
    for i in range(20):
        frames.append(glitch(k2, CRNO, .3) if i in (0, 1) else k2)

# == 7. PREOBRAŽAJ ==========================================================
if deo("preobrazaj"):
    mark("prelom")                                             # jecaj se lomi u smeh
    ev("glitch", .6)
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


if deo("naslov"):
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
if SAMO:
    cues = {**dict.fromkeys(("prag", "klek", "slom", "osmeh", "cerenje", "crno", "naslov"), -99.0), **cues}
SUBS = [
    (cues["prag"] + 1.2, cues["prag"] + 3.6, "ただいま…", "Kod kuće sam…"),
    (cues["klek"] + 1.2, cues["klek"] + 2.9, "嘘だろ…", "Ovo je laž…"),
    (cues["slom"] + 0.4, cues["slom"] + 2.1, "嘘だろ…", "Ovo je laž…"),
    (cues["osmeh"] + 0.1, cues["osmeh"] + 3.9, "ルールなんて、最初からなかったんだ。",
     "Pravila ionako nikad nisu ni postojala."),
    (cues["cerenje"] + 0.4, cues["cerenje"] + 2.25, "ただいま。", "Kod kuće sam."),
]
if len(sys.argv) > 1 and not SAMO:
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
     "-pix_fmt", "yuv420p", f"pic{TAG}.mp4"], stdin=subprocess.PIPE)
blk0, blk1 = round(cues["crno"] * FPS), round(cues["naslov"] * FPS)
src = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"rola{TAG}.mkv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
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
json.dump(cues, open(f"cues{TAG}.json", "w"), indent=1)
print({k: v for k, v in cues.items() if k != "_ev"}, len(EV), "dogadjaja", len(frames) / FPS, "s")
