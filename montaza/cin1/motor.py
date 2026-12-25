"""ERĀ · motor za animaciju na folijama (24 fps, 1920x1080).

Pravilo: nijedno lice i nijedno telo se ne krivi. Pokret nastaje samo zamenom crteža (na dvojke, trojke, četvorke)
i pomeranjem celih slojeva ispred naslikane pozadine. Kamera radi na 24 slike u sekundi.
"""
import json
import os
import subprocess

import cv2
import numpy as np

W, H, FPS = 1920, 1080, 24
D = os.path.dirname(os.path.abspath(__file__)) + "/"
HD = D + "hd/"
cv2.setNumThreads(1)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


# ---------- osnovno ----------
def lin(x, a, b):
    return min(max((x - a) / (b - a), 0.0), 1.0)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def iz(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def na(t, n):
    """Vreme zaokruženo na n-tu sliku: 2 = dvojke, 3 = trojke."""
    return int(t * FPS / n + 1e-6) * n / FPS


def u8(x):
    return np.clip(x, 0, 255).astype(np.uint8)


# ---------- crteži ----------
class Cel:
    """Jedan crtež na foliji: BGRA sa pomnoženom providnošću. (ox, oy) je gornji levi ugao u koordinatama polja,
    k0 je veličina jednog piksela slike u tim koordinatama (0.5 = dvostruko finiji crtež)."""

    def __init__(self, a, ox=0.0, oy=0.0, k0=1.0):
        self.a, self.ox, self.oy, self.k0 = a, float(ox), float(oy), float(k0)
        self.mip = {1: a}

    def nivo(self, s):
        """Najgrublja umanjena verzija koja je i dalje dovoljno oštra za razmeru s; vraća (veličina piksela, slika)."""
        k = 1
        while s * self.k0 * k < .55 and k < 16:
            k *= 2
            if k not in self.mip:
                self.mip[k] = cv2.resize(self.mip[k // 2], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        return self.k0 * k, self.mip[k]

    @property
    def w(self):
        return self.a.shape[1] * self.k0

    @property
    def h(self):
        return self.a.shape[0] * self.k0


def pm(a):
    f = a.astype(np.float32)
    f[..., :3] *= f[..., 3:] / 255
    return u8(f + .5)


_kes = {}


def list_(ime, kol, red, prag=40, najm=500, seci=False):
    """Razreže list na crteže po povezanim delovima, tako da susedna polja ne upadaju jedno u drugo.
    Svi crteži imaju sidro u gornjem levom uglu svog polja, pa se poklapaju kad se zamene."""
    kl = (ime, kol, red)
    if kl in _kes:
        return _kes[kl]
    fin = os.path.exists(D + f"xd/{ime}.png")
    izv, kp = (D + "xd/" if fin else HD) + ime + ".png", D + f"kes/{ime}_{kol}{red}{int(seci)}.npz"
    if os.path.exists(kp) and os.path.getmtime(kp) > os.path.getmtime(izv):      # već isečeno: učitaj sa diska
        with np.load(kp) as z:
            _kes[kl] = [Cel(z[f"a{i}"], *z[f"p{i}"]) if f"a{i}" in z else None for i in range(kol * red)]
        return _kes[kl]
    a = cv2.imread((D + "xd/" if fin else HD) + ime + ".png", cv2.IMREAD_UNCHANGED)
    k0 = 3072 / a.shape[1]
    h, w = a.shape[:2]
    m = (a[..., 3] > prag).astype(np.uint8)
    cw, ch = w / kol, h / red
    if seci:  # likovi se dodiruju preko ivice polja: razdvoji ih tačno po mreži
        for k in range(1, kol):
            m[:, int(k * cw)] = 0
        for k in range(1, red):
            m[int(k * ch)] = 0
    n, l, st, c = cv2.connectedComponentsWithStats(m, connectivity=8)
    out = []
    pripada = np.full(n, -1)
    for i in range(1, n):
        if st[i, 4] < 60 / k0 ** 2:
            continue
        x, y = (c[i] if st[i, 4] > najm / k0 ** 2 else (st[i, 0] + st[i, 2] / 2, st[i, 1] + st[i, 3] / 2))
        pripada[i] = min(int(y / ch), red - 1) * kol + min(int(x / cw), kol - 1)
    polje = pripada[l]
    for q in range(kol * red):
        mm = (polje == q).astype(np.uint8)
        if not mm.any():
            out.append(None)
            continue
        ys, xs = np.where(mm)
        x0, x1, y0, y1 = max(xs.min() - 6, 0), min(xs.max() + 7, w), max(ys.min() - 6, 0), min(ys.max() + 7, h)
        rub = cv2.dilate(mm[y0:y1, x0:x1], np.ones((5, 5), np.uint8))
        b = a[y0:y1, x0:x1].copy()
        b[..., 3] = b[..., 3] * (mm[y0:y1, x0:x1] if seci else rub)
        out.append(Cel(pm(b), (x0 - (q % kol) * cw) * k0, (y0 - (q // kol) * ch) * k0, k0))
    _kes[kl] = out
    os.makedirs(D + "kes", exist_ok=True)
    tmp = kp[:-4] + f".{os.getpid()}.npz"
    np.savez(tmp, **{f"a{i}": c.a for i, c in enumerate(out) if c}, **{f"p{i}": (c.ox, c.oy, c.k0) for i, c in enumerate(out) if c})
    os.replace(tmp, kp)
    return out


def poravnaj(cs, reg, ref=0, dom=70):
    """Poklopi crteže po delu koji miruje (reg = x0, y0, x1, y1 u polju), bez ikakvog krivljenja."""
    def polje(c, R=1100):
        z = np.zeros((R, R + 700, 4), np.uint8)
        x, y = int(round(c.ox)) + 100, int(round(c.oy)) + 100
        x0, y0 = max(x, 0), max(y, 0)
        A = c.a if c.k0 == 1 else cv2.resize(c.a, None, fx=c.k0, fy=c.k0, interpolation=cv2.INTER_AREA)
        s = A[y0 - y:, x0 - x:][:R - y0, :R + 700 - x0]
        z[y0:y0 + s.shape[0], x0:x0 + s.shape[1]] = s
        return cv2.cvtColor(z[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32) + z[..., 3].astype(np.float32) * .6
    x0, y0, x1, y1 = [int(v) + 100 for v in reg]
    t = polje(cs[ref])[y0:y1, x0:x1]
    for i, c in enumerate(cs):
        if i == ref or c is None:
            continue
        p = polje(c)
        ya, xa = max(y0 - dom, 0), max(x0 - dom, 0)
        r = cv2.matchTemplate(p[ya:y1 + dom, xa:x1 + dom], t, cv2.TM_CCOEFF_NORMED)
        _, v, _, mx = cv2.minMaxLoc(r)
        c.ox -= mx[0] - (x0 - xa)
        c.oy -= mx[1] - (y0 - ya)
    return cs


def podloga(ime):
    kl = "bg_" + ime
    if kl not in _kes:
        _kes[kl] = Cel(cv2.imread(HD + ime + ".png")[..., :3])
    return _kes[kl]


def ogledalo(c, osa):
    """Isti crtež okrenut oko uspravne ose (x u polju)."""
    return Cel(c.a[:, ::-1].copy(), 2 * osa - (c.ox + c.w), c.oy, c.k0)


def noge(c, ljudi):
    """Druga polovina koraka: donji deo svakog lika okrenut oko sopstvene ose. ljudi: (x0, x1, osa, porub)."""
    a = c.a.copy()
    for x0, x1, osa, por in ljudi:
        X0, X1, O, P = int((x0 - c.ox) / c.k0), int((x1 - c.ox) / c.k0), (osa - c.ox) / c.k0, int((por - c.oy) / c.k0)
        X0, X1 = max(X0, 0), min(X1, a.shape[1])
        M = np.float32([[-1, 0, 2 * O], [0, 1, 0]])
        d = c.a.copy()
        d[:, :X0] = 0
        d[:, X1:] = 0
        d = cv2.warpAffine(d, M, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR)
        a[P:, X0:X1] = 0
        s, z = a[P:].astype(np.float32), d[P:].astype(np.float32)
        a[P:] = u8(z + s * (1 - z[..., 3:] / 255))
    return Cel(a, c.ox, c.oy, c.k0)


# ---------- svetlo na likovima ----------
def osvetli(c, boja=(1, 1, 1), rub=None, dole=None, gore=None, sat=1.0, gama=1.0):
    """boja: množilac BGR; rub: (BGR, (dx, dy), jačina) svetlo sa ivice; dole/gore: množilac na dnu/vrhu crteža."""
    f = c.a.astype(np.float32)
    al = f[..., 3:] / 255
    rgb = f[..., :3]
    if gama != 1.0:
        rgb = 255 * al * (np.clip(rgb / np.maximum(al * 255, 1e-3), 0, 1) ** gama)
    if sat != 1.0:
        l = (rgb * (.114, .587, .299)).sum(-1, keepdims=True)
        rgb = l + (rgb - l) * sat
    k = np.array(boja, np.float32)
    if dole is not None or gore is not None:
        g = np.linspace(0, 1, c.a.shape[0], dtype=np.float32)[:, None, None]
        k = k * ((gore or 1.0) * (1 - g) + (dole or 1.0) * g)
    rgb = rgb * k
    for bo, (dx, dy), j in ([rub] if isinstance(rub, tuple) else rub or []):
        A = al[..., 0]
        P = cv2.warpAffine(A, np.float32([[1, 0, dx / c.k0], [0, 1, dy / c.k0]]), (A.shape[1], A.shape[0]))
        r = np.clip(A - cv2.GaussianBlur(P, (0, 0), 2.2 / c.k0), 0, 1)
        r = cv2.GaussianBlur(r, (0, 0), 1.0 / c.k0)[..., None] * al
        rgb = rgb + r * np.array(bo, np.float32) * j
    return Cel(u8(np.concatenate([np.minimum(rgb, al * 255), f[..., 3:]], -1) + .5), c.ox, c.oy, c.k0)


def silueta(c, boja):
    a = c.a.copy()
    a[..., :3] = u8(c.a[..., 3:].astype(np.float32) / 255 * np.array(boja, np.float32))
    return Cel(a, c.ox, c.oy, c.k0)


def zaobli(c, r=40):
    """Silueta bez tankih izraslina (cipele iza leđa ljudi koji leže inače liče na zečje uši)."""
    q = 4
    a = cv2.resize(c.a[..., 3], None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA)
    d = int(2 * r / c.k0 / q) | 1
    a = np.pad(a, d)
    a = cv2.morphologyEx(a, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d)))[d:-d, d:-d]
    a = cv2.GaussianBlur(a, (0, 0), 2.0)
    m = cv2.resize(a, (c.a.shape[1], c.a.shape[0]), interpolation=cv2.INTER_CUBIC).astype(np.float32)[..., None] / 255
    boja = c.a[..., :3].reshape(-1, 3).max(0).astype(np.float32)
    return Cel(u8(np.concatenate([boja * m, 255 * m], -1) + .5), c.ox, c.oy, c.k0)


def odraz(c, tlo, jac=.34, dub=420, mek=5.0):
    """Odraz u uglačanom podu: okrenut nadole od linije tla (y u polju), sve bleđi i mekši."""
    k, a = c.nivo(.28)
    f = a[::-1].astype(np.float32)
    f = cv2.GaussianBlur(f, (0, 0), sigmaX=mek * .5 / k, sigmaY=mek / k)
    dno = c.oy + c.h
    y = np.arange(f.shape[0], dtype=np.float32) * k - (dno - tlo)
    f *= (np.clip(1 - y / dub, 0, 1) ** 1.3 * jac * (y > -4))[:, None, None]
    return Cel(u8(f), c.ox, tlo - (dno - tlo), k)


# ---------- kamera i crtanje ----------
class Kam:
    """Virtuelna kamera nad pozadinom od 3072x1728. sir = koliko piksela pozadine staje u širinu kadra."""

    def __init__(self, cx, cy, sir, rot=0.0):
        self.cx, self.cy, self.z, self.rot = cx, cy, W / sir, rot

    def m(self, dub=1.0, osn=None):
        """dub: 1 = u ravni pozadine, >1 bliže kameri (brže klizi), <1 dalje. osn: tačka oko koje se računa dubina."""
        cx, cy, z = self.cx, self.cy, self.z
        if dub != 1.0 and osn is not None:
            cx, cy = osn[0] + (cx - osn[0]) * dub, osn[1] + (cy - osn[1]) * dub
            z = osn[2] * (z / osn[2]) ** dub if len(osn) > 2 else z
        c, s = np.cos(np.deg2rad(self.rot)) * z, np.sin(np.deg2rad(self.rot)) * z
        return np.array([[c, -s, W / 2 - c * cx + s * cy], [s, c, H / 2 - s * cx - c * cy]], np.float64)


def spoj(A, B):
    """A posle B (obe 2x3)."""
    return (np.vstack([A, [0, 0, 1]]) @ np.vstack([B, [0, 0, 1]]))[:2]


def pozadina(c, M, blur=0.0):
    s = float(np.hypot(M[0, 0], M[1, 0]))
    k, a = c.nivo(s)
    K = spoj(M, np.array([[k, 0, (k - 1) / 2], [0, k, (k - 1) / 2]], np.float64))
    f = cv2.warpAffine(a, K, (W, H), flags=cv2.INTER_CUBIC if s * k > .9 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if blur:
        f = mek(f, blur)
    return f.astype(np.float32)


def mek(f, s):
    """Brzo zamućenje: velika zamućenja rade na umanjenoj slici."""
    if s > 6:
        k = 4 if s > 12 else 2
        g = cv2.resize(f, (f.shape[1] // k, f.shape[0] // k), interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(g, (0, 0), s / k), (f.shape[1], f.shape[0]), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(f, (0, 0), s)


def stavi(F, c, M, x=0.0, y=0.0, s=1.0, sidro=None, rot=0.0, alfa=1.0, blur=0.0, nacin="preko"):
    """Nacrta crtež c na sliku F. (x, y) je tačka u svetu u koju ide sidro (tačka u polju crteža), s je veličina."""
    if c is None or alfa <= 0:
        return F
    ax, ay = sidro if sidro is not None else (c.ox, c.oy)
    r = np.deg2rad(rot)
    C, S = np.cos(r) * s, np.sin(r) * s
    px, py = c.ox - ax, c.oy - ay
    L = np.array([[C, -S, x + C * px - S * py], [S, C, y + S * px + C * py]], np.float64)
    K = spoj(M, L)
    sk = float(np.hypot(K[0, 0], K[1, 0]))
    k, a = c.nivo(sk)
    K = spoj(K, np.array([[k, 0, (k - 1) / 2], [0, k, (k - 1) / 2]], np.float64))
    h, w = a.shape[:2]
    p = K @ np.array([[0, w, 0, w], [0, 0, h, h], [1, 1, 1, 1]], np.float64)
    d = 3 + 3 * blur
    x0, x1 = int(max(np.floor(p[0].min() - d), 0)), int(min(np.ceil(p[0].max() + d), W))
    y0, y1 = int(max(np.floor(p[1].min() - d), 0)), int(min(np.ceil(p[1].max() + d), H))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return F
    K = K.copy()
    K[0, 2] -= x0
    K[1, 2] -= y0
    z = cv2.warpAffine(a, K, (x1 - x0, y1 - y0), flags=cv2.INTER_CUBIC if sk * k > .8 else cv2.INTER_LINEAR)
    if blur:
        z = mek(z, blur)
    z = z.astype(np.float32)
    if alfa != 1.0:
        z *= alfa
    R = F[y0:y1, x0:x1]
    if nacin == "dodaj":
        R += z[..., :3]
    elif nacin == "senka":
        R *= 1 - z[..., 3:] / 255
    else:
        R *= 1 - z[..., 3:] / 255
        R += z[..., :3]
    return F


_sen = {}


def senka_pod(F, M, x, y, rx, ry, jac=.45):
    """Meka senka na podu ispod stopala."""
    if "e" not in _sen:
        yy, xx = np.mgrid[-1:1:128j, -1:1:128j].astype(np.float32)
        q = np.clip(1 - np.hypot(xx, yy), 0, 1)
        _sen["e"] = Cel(u8(np.dstack([q * 0] * 3 + [q * q * (3 - 2 * q) * 255])))
    c = _sen["e"]
    L = np.array([[rx / 64, 0, x - rx], [0, ry / 64, y - ry]], np.float64)
    K = spoj(M, L)
    p = K @ np.array([[0, 128, 0, 128], [0, 0, 128, 128], [1, 1, 1, 1]], np.float64)
    x0, x1 = int(max(p[0].min(), 0)), int(min(p[0].max() + 1, W))
    y0, y1 = int(max(p[1].min(), 0)), int(min(p[1].max() + 1, H))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return F
    K[0, 2] -= x0
    K[1, 2] -= y0
    z = cv2.warpAffine(c.a[..., 3], K, (x1 - x0, y1 - y0)).astype(np.float32)[..., None] / 255
    F[y0:y1, x0:x1] *= 1 - z * jac
    return F


# ---------- čestice, dim, svetlo ----------
def _sum_polje(seme, sig, vel=(512, 1024)):
    r = np.random.default_rng(seme)
    n = r.normal(0, 1, vel).astype(np.float32)
    n = np.fft.irfft2(np.fft.rfft2(n) * np.exp(-2 * (np.pi * sig) ** 2 * (
        np.fft.fftfreq(vel[0])[:, None] ** 2 + np.fft.rfftfreq(vel[1])[None] ** 2)), vel)
    return (n / np.abs(n).max()).astype(np.float32)


DIM = _sum_polje(5, 30) * .6 + _sum_polje(6, 13) * .32 + _sum_polje(7, 6) * .14
_dx, _dy = [v.astype(np.float32) for v in np.meshgrid(np.arange(W // 4) * 4, np.arange(H // 4) * 4)]


def dim(t, brz=(30, -10), raz=1.0, k=1.0):
    """Polje dima 0-1 u veličini kadra, bešavno klizi (računa se na četvrtini slike)."""
    a = cv2.remap(DIM, ((_dx * .42 / raz + t * brz[0]) % 1024), ((_dy * .42 / raz + t * brz[1]) % 512), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    b = cv2.remap(DIM, ((_dx * .26 / raz - t * brz[0] * .7 + 300) % 1024), ((_dy * .26 / raz + t * brz[1] * .5 + 90) % 512), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return cv2.resize(np.clip((a + b) * k + .42, 0, 1), (W, H), interpolation=cv2.INTER_LINEAR)


class Sneg:
    def __init__(self, n, seme, vel, brz, blur=0.0, jac=.8, vetar=16):
        r = np.random.default_rng(seme)
        self.x, self.y = r.uniform(0, W, n), r.uniform(0, H + 60, n)
        self.v, self.f, self.s = r.uniform(.7, 1.3, n) * brz, r.uniform(0, 6.28, n), r.uniform(.6, 1.35, n) * vel
        self.blur, self.jac, self.vet = blur, jac, vetar

    def crtaj(self, F, t, zum=1.0, dx=0.0, dy=0.0, boja=(250, 240, 236), maska=None):
        k = 2 if self.blur > 3 else 1
        s = np.zeros((H // k, W // k), np.uint8)
        y = (self.y + self.v * t + dy) % (H + 60) - 30
        x = self.x + np.sin(t * 1.3 + self.f) * 20 + t * self.vet + dx
        x = (W / 2 + (x - W / 2) * zum) % W
        for a, b, c in zip(x / k, y / k, self.s / k):
            cv2.circle(s, (int(a * 8), int(b * 8)), max(int(c * 8), 5), 255, -1, cv2.LINE_AA, 3)
        if self.blur:
            s = cv2.GaussianBlur(s, (0, 0), self.blur / k)
        if k > 1:
            s = cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR)
        al = s.astype(np.float32)[..., None] * (self.jac / 255)
        if maska is not None:
            al *= maska
        F *= 1 - al
        F += al * np.array(boja, np.float32)
        return F


class Varnice:
    """Žar koji se diže (brz < 0 pada) ili prah u svetlu."""

    def __init__(self, n, seme, brz=(50, 150), vel=(1.0, 2.8)):
        r = np.random.default_rng(seme)
        self.x, self.y, self.f = r.uniform(0, W, n), r.uniform(0, H, n), r.uniform(0, 6.28, n)
        self.v, self.s = r.uniform(*brz, n), r.uniform(*vel, n)

    def crtaj(self, F, t, boja=(70, 160, 255), sjaj=(24, 78, 210), jac=1.0, dx=0.0):
        s = np.zeros((H // 2, W // 2), np.uint8)
        for x, y, v, ph, vel in zip(self.x, self.y, self.v, self.f, self.s):
            yy, xx = (y - v * t) % H, (x + np.sin(t * 2.1 + ph) * 36 + t * 24 + dx) % W
            k = .5 + .5 * np.sin(t * 7 + ph * 3)
            cv2.line(s, (int(xx / 2), int(yy / 2)), (int(xx / 2 + 2), int(yy / 2 - 3.2 * vel)), int(90 + 165 * k), max(int(vel * .8), 1), cv2.LINE_AA)
        g = cv2.GaussianBlur(s, (0, 0), 5)
        a = cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255 * jac
        b = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255 * jac * 1.4
        F += a * np.array(boja, np.float32) + b * np.array(sjaj, np.float32)
        return F


def krug(x, y, r, tvr=1.0):
    """Meka mrlja svetla 0-1 na četvrtini kadra (za kasnije množenje)."""
    q = np.clip(1 - np.hypot(_dx - x, _dy - y) / r, 0, 1) ** tvr
    return q.astype(np.float32)


def svetlo(F, polje, boja, jac=1.0):
    """Dodaje svetlo: polje je na četvrtini kadra."""
    F += cv2.resize(polje, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * np.array(boja, np.float32) * jac
    return F


def snop(x0, y0, x1, y1, w0, w1, poc=0.0):
    """Snop svetla od (x0, y0) do (x1, y1), širine w0 -> w1, na četvrtini kadra."""
    ux, uy = x1 - x0, y1 - y0
    L = np.hypot(ux, uy)
    ux, uy = ux / L, uy / L
    p = (_dx - x0) * ux + (_dy - y0) * uy
    q = np.abs(-(_dx - x0) * uy + (_dy - y0) * ux)
    k = np.clip(p / L, 0, 1)
    w = w0 + (w1 - w0) * k
    return (np.clip(1.25 - q / w, 0, 1) * (np.clip(p / (poc * L), 0, 1) if poc else (p > 0)) * np.clip(1.15 - p / L, 0, 1)).astype(np.float32)


# ---------- obrada celog kadra ----------
def sjaj(F, prag=168, jac=.35, s=26):
    """Mek sjaj oko svetlih delova, kao filtar na staroj kameri."""
    g = cv2.resize(F, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    g = np.clip(g - prag, 0, 255)
    g = cv2.GaussianBlur(g, (0, 0), s / 4)
    F += cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * jac * 1.6
    return F


VIN = np.clip(1.10 - .42 * (((XX - W / 2) / (W * .62)) ** 2 + ((YY - H / 2) / (H * .72)) ** 2), .45, 1.0)[..., None]


def boje(F, gain=(1, 1, 1), sat=1.0, kon=1.0, lift=0.0):
    if sat != 1.0:
        l = F @ np.array((.114, .587, .299), np.float32)
        F = l[..., None] + (F - l[..., None]) * sat
    F = F * np.array(gain, np.float32)
    if kon != 1.0:
        F = (F - 92) * kon + 92
    return F + lift if lift else F


def potres(F, s, r):
    dx, dy = r.uniform(-s, s, 2)
    return cv2.warpAffine(F, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)


def pomeri(a, dx):
    return np.roll(a, int(dx), axis=1)


def rgbsplit(a, d):
    return np.stack([pomeri(a[..., 0], d), a[..., 1], pomeri(a[..., 2], -d)], -1)


def tear(a, amount, bands, hmax, r):
    out = a.copy()
    for _ in range(bands):
        y, h = int(r.integers(0, H - 60)), int(r.integers(8, hmax))
        out[y:y + h] = pomeri(out[y:y + h], int(r.integers(-amount, amount + 1)))
    return out


def blokovi(a, b, n, r, vel=96):
    out = a.copy()
    for _ in range(n):
        w, h = int(r.integers(1, 6)) * vel // 2, int(r.integers(1, 3)) * vel // 2
        x, y = int(r.integers(0, W - w)), int(r.integers(0, H - h))
        sx = min(max(x + int(r.integers(-130, 131)), 0), W - w)
        sy = min(max(y + int(r.integers(-34, 35)), 0), H - h)
        out[y:y + h, x:x + w] = b[sy:sy + h, sx:sx + w]
    return out


def glic(a, b, j, r):
    f = blokovi(a, b, int(4 + 26 * j), r)
    f = tear(f, int(30 + 210 * j), int(3 + 9 * j), int(34 + 100 * j), r)
    return rgbsplit(f, int(4 + 24 * j))


def vhs(F, t, r, jac=1.0, prat=None):
    """Stara traka: boja razmazana udesno, talasanje redova, pruga praćenja i sneg na dnu."""
    a = u8(F)
    y = cv2.cvtColor(a, cv2.COLOR_BGR2YCrCb)
    c = cv2.resize(cv2.resize(y[..., 1:], (W // 14, H // 2), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_LINEAR)
    y[..., 1:] = pomeri(c, 9)
    a = cv2.cvtColor(y, cv2.COLOR_YCrCb2BGR)
    red = np.arange(H)
    w = (np.sin(red * .021 + t * 9) * 2.2 + np.sin(red * .11 + t * 31) * 1.1) * jac
    p = int(((t * .37) % 1.2 if prat is None else prat) * H)
    w = w + np.exp(-((red - p) / 26.0) ** 2) * 90 * jac + np.where(red > H - 34, (red - H + 34) * 3.2 * jac, 0)
    mx = (XX + w[:, None]).astype(np.float32)
    a = cv2.remap(a, mx, YY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    n = r.random((H // 3, W // 8)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_NEAREST)
    k = (np.exp(-((red - p) / 20.0) ** 2) * .55 + (red > H - 30) * .5)[:, None] * jac
    f = a.astype(np.float32)
    f += ((n > .72) * k * 210)[..., None]
    f += ((n - .5) * 16 * jac)[..., None]
    f *= (1 - .07 * jac * (red % 4 < 2))[:, None, None]
    return f


# ---------- sakupljanje scena ----------
class Scena:
    """Piše kadrove u međufajl i pamti događaje (za zvuk) u odnosu na svoj početak."""

    def __init__(self, ime, traje, mapa="role/"):
        self.ime, self.n, self.ev, self.mapa = ime, 0, [], D + mapa
        self.N = round(traje * FPS)
        self.r = np.random.default_rng(sum(map(ord, ime)) * 77)
        self.proba = os.environ.get("PROBA")
        if self.proba:
            os.makedirs(D + "proba", exist_ok=True)
            self.p = None
            return
        os.makedirs(self.mapa, exist_ok=True)
        self.p = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-c:v", "libx264", "-preset", "ultrafast", "-crf", "7", "-pix_fmt", "yuv444p", "-threads", "2", f"{self.mapa}{ime}.mkv"],
            stdin=subprocess.PIPE)

    def __iter__(self):
        izbor = range(self.N)
        if self.proba:
            p = self.proba
            izbor = [min(int(float(x) * FPS), self.N - 1) for x in p.split(",")] if "," in p or "." in p else \
                [int((k + .5) * self.N / int(p)) for k in range(int(p))]
        for i in izbor:
            self.i, self.t, self.u = i, i / FPS, i / max(self.N - 1, 1)
            yield i, i / FPS, i / max(self.N - 1, 1)

    def add(self, f, vin=True):
        if f.dtype != np.uint8:
            if vin:
                f = f * VIN
            f = cv2.convertScaleAbs(np.maximum(f, 0))
        self.zadnji = f
        self.n += 1
        if self.proba:
            g = cv2.resize(f, (640, 360), interpolation=cv2.INTER_AREA)
            cv2.putText(g, f"{self.ime} {self.t:.2f}", (8, 22), 0, .6, (0, 0, 0), 4)
            cv2.putText(g, f"{self.ime} {self.t:.2f}", (8, 22), 0, .6, (255, 255, 255), 1)
            self.ps = getattr(self, "ps", []) + [g]
            cv2.imwrite(D + f"proba/{self.ime}_{self.n}.png", f)
            return
        self.p.stdin.write(np.ascontiguousarray(f).tobytes())

    def dog(self, vrsta, jac=1.0, t=None):
        self.ev.append([round(self.t if t is None else t, 3), vrsta, float(jac)])

    def kraj(self):
        if self.proba:
            n = 3
            L = self.ps + [np.zeros_like(self.ps[0])] * (-len(self.ps) % n)
            cv2.imwrite(D + f"proba/{self.ime}.jpg", np.vstack([np.hstack(L[i:i + n]) for i in range(0, len(L), n)]), [1, 88])
            return
        self.p.stdin.close()
        self.p.wait()
        assert self.n == self.N, (self.ime, self.n, self.N)
        json.dump(dict(n=self.n, ev=self.ev), open(f"{self.mapa}{self.ime}.json", "w"))
        print(self.ime, self.n, flush=True)


# ---------- slaganje crteža ----------
def _maska(c, poli):
    m = np.zeros(c.a.shape[:2], np.uint8)
    for p in poli:
        q = np.round((np.array(p, np.float64) - (c.ox, c.oy)) / c.k0 * 16).astype(np.int32)
        cv2.fillPoly(m, [q], 255, cv2.LINE_AA, 4)
    return m.astype(np.float32)[..., None] / 255


def isecak(c, *poli):
    """Samo deo crteža unutar mnogougla (koordinate polja)."""
    return Cel(u8(c.a * _maska(c, poli) + .5), c.ox, c.oy, c.k0)


def bez(c, *poli):
    """Crtež bez delova unutar mnogouglova."""
    return Cel(u8(c.a * (1 - _maska(c, poli)) + .5), c.ox, c.oy, c.k0)


def slozi(lista):
    """Spoji više crteža (jedan preko drugog) u jedan, bez promene oblika. Stavke: Cel ili (Cel, dx, dy)."""
    L = [(x, 0, 0) if isinstance(x, Cel) else x for x in lista if x is not None]
    k = min(c.k0 for c, _, _ in L)
    x0, y0 = min(c.ox + dx for c, dx, _ in L), min(c.oy + dy for c, _, dy in L)
    x1, y1 = max(c.ox + c.w + dx for c, dx, _ in L), max(c.oy + c.h + dy for c, _, dy in L)
    Z = np.zeros((int(np.ceil((y1 - y0) / k)) + 2, int(np.ceil((x1 - x0) / k)) + 2, 4), np.float32)
    for c, dx, dy in L:
        M = np.float64([[c.k0 / k, 0, (c.ox + dx - x0) / k], [0, c.k0 / k, (c.oy + dy - y0) / k]])
        a = cv2.warpAffine(c.a, M, (Z.shape[1], Z.shape[0]), flags=cv2.INTER_LINEAR).astype(np.float32)
        Z = Z * (1 - a[..., 3:] / 255) + a
    return Cel(u8(Z + .5), x0, y0, k)


def pas(cs, red, t, n, faza=0):
    """Crtež iz niza: red je redosled, n koliko slika traje jedan crtež."""
    return cs[red[(int(t * FPS / n + 1e-6) + faza) % len(red)]]


# ---------- lampice ----------
_lam = {}


def lampice(ime, prag=205, najv=900, seme=3, van=()):
    """Nađe naslikane sijalice (male svetle mrlje) i svakoj da svoju fazu treperenja."""
    if ime in _lam:
        return _lam[ime]
    a = podloga(ime).a
    s = cv2.resize(a, (W // 2 * 8 // 5, 864), interpolation=cv2.INTER_AREA)
    k = a.shape[1] / s.shape[1]
    v = s.max(-1).astype(np.float32)
    lok = v - cv2.GaussianBlur(v, (0, 0), 9)
    m = ((v > prag) & (lok > 22)).astype(np.uint8)
    n, l, st, c = cv2.connectedComponentsWithStats(m, connectivity=8)
    r = np.random.default_rng(seme)
    f = r.uniform(0, 6.283, n).astype(np.float32)
    ok = (st[:, 4] < najv / 4) & (st[:, 4] >= 2)
    ok[0] = False
    for x0, y0, x1, y1 in van:
        cx, cy = c[:, 0] * k, c[:, 1] * k
        ok &= ~((cx > x0) & (cx < x1) & (cy > y0) & (cy < y1))
    j = ok[l].astype(np.float32)
    j = np.maximum(j, cv2.GaussianBlur(j, (0, 0), 3.2) * 1.6)
    g = cv2.dilate(np.where(ok[l], f[l] + 1, 0).astype(np.float32), np.ones((13, 13)))
    _lam[ime] = (np.dstack([np.clip(j, 0, 1), g]), k)
    return _lam[ime]


def treperi(F, ime, M, t, jac=70, boja=(.42, .80, 1.0), brz=1.0, **kw):
    """Dodaje treperenje lampica na kadar (računa se na pola rezolucije)."""
    q, k = lampice(ime, **kw)
    K = spoj(np.array([[.5, 0, 0], [0, .5, 0]], np.float64), spoj(M, np.array([[k, 0, 0], [0, k, 0]], np.float64)))
    z = cv2.warpAffine(q, K, (W // 2, H // 2), flags=cv2.INTER_LINEAR)
    s = np.clip(np.sin(t * 3.1 * brz + z[..., 1] * 5.0) * .5 + .5, 0, 1) ** 2.2 * z[..., 0]
    F += cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * np.array(boja, np.float32) * jac
    return F


SCENE = {}


def scena(ime, traje):
    """Dekorater: prijavi scenu; funkcija dobija S i crta kadar po kadar."""
    def d(f):
        def g():
            S = Scena(ime, traje)
            f(S)
            S.kraj()
        SCENE[ime] = (g, traje)
        return f
    return d


# ---------- pomoć za scene ----------
def mutna(ime, s, gain=(1, 1, 1), sat=1.0):
    """Pozadina van fokusa (jednom izračunata)."""
    kl = ("mutna", ime, s, gain, sat)
    if kl not in _kes:
        a = cv2.resize(podloga(ime).a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        a = cv2.GaussianBlur(a, (0, 0), s / 2) if s else a
        if gain != (1, 1, 1) or sat != 1.0:
            a = u8(boje(a.astype(np.float32), gain, sat))
        _kes[kl] = Cel(a, 0, 0, 2.0)
    return _kes[kl]


def pozadina2(c, M, blur=0.0):
    """Kao pozadina(), ali za sliku sa sopstvenom veličinom piksela (k0)."""
    s = float(np.hypot(M[0, 0], M[1, 0]))
    k, a = c.nivo(s)
    K = spoj(M, np.array([[k, 0, (k - 1) / 2], [0, k, (k - 1) / 2]], np.float64))
    f = cv2.warpAffine(a, K, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return (mek(f, blur) if blur else f).astype(np.float32)


_obv = {}


def nivo(ime, t):
    """Jačina glasa 0–1 u trenutku t od početka replike (za usta na dvojke)."""
    if ime not in _obv:
        import wave
        w = wave.open(D + f"glas/{ime}.wav")
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
        a = a.reshape(-1, w.getnchannels()).mean(1)
        n = int(w.getframerate() / FPS * 2)
        e = np.array([np.sqrt((a[i:i + n] ** 2).mean()) for i in range(0, len(a), n)])
        _obv[ime] = e / np.percentile(e, 92)
    e = _obv[ime]
    i = int(t * FPS / 2 + 1e-6)
    return float(e[i]) if 0 <= t and i < len(e) else 0.0


def traje(ime):
    import wave
    w = wave.open(D + f"glas/{ime}.wav")
    return w.getnframes() / w.getframerate()


def usta3(ime, t, pragovi=(.22, .75)):
    """0 zatvorena, 1 poluotvorena, 2 otvorena."""
    v = nivo(ime, t)
    return 0 if v < pragovi[0] else 1 if v < pragovi[1] else 2


def zatvori(c, cx, cy, rx, ry, linija, uz=(0, 0), deb=3.2, boja_l=(34, 30, 48), ugao=0, tup=2.0):
    """Zatvorena usta: ravna boja kože preko otvorenih, pa jedna nacrtana linija (koordinate polja)."""
    a = c.a.copy()
    k = c.k0
    X, Y = (cx - c.ox) / k, (cy - c.oy) / k
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    ca, sa = np.cos(np.deg2rad(ugao)), np.sin(np.deg2rad(ugao))
    d = (np.abs(((xx - X) * ca + (yy - Y) * sa) / (rx / k)) ** tup + np.abs(((yy - Y) * ca - (xx - X) * sa) / (ry / k)) ** tup) ** (1 / tup)
    px, py = int(X + uz[0] / k), int(Y + uz[1] / k)
    koza = np.median(a[py - 3:py + 4, px - 3:px + 4, :3].reshape(-1, 3), 0)
    m = np.clip((1.0 - d) * min(rx, ry) / k / 1.2 + .5, 0, 1)[..., None]
    a[..., :3] = u8(a[..., :3] * (1 - m) + koza * m + .5)
    if linija is None:
        return Cel(a, c.ox, c.oy, c.k0)
    p = (np.array(linija, np.float64) - (c.ox, c.oy)) / k
    u = np.linspace(0, 1, len(p))
    v = np.linspace(0, 1, 400)
    q = np.polynomial.polynomial.polyval(v, np.polynomial.polynomial.polyfit(u, p, min(len(p) - 1, 3))).T
    z = np.zeros(a.shape[:2], np.uint8)
    for (x, y_), w in zip(q, v):                                                 # potez pera: na krajevima tanji
        cv2.circle(z, (int(x * 16), int(y_ * 16)), max(int(deb / k * (.26 + .28 * np.sin(np.pi * w) ** .7) * 16), 8), 255, -1, cv2.LINE_AA, 4)
    z = cv2.GaussianBlur(z, (0, 0), .5 / k).astype(np.float32)[..., None] / 255
    a[..., :3] = u8(a[..., :3] * (1 - z) + np.array(boja_l, np.float32) * z + .5)
    return Cel(a, c.ox, c.oy, c.k0)


def oboji(c, poli, uz, mek=.6):
    """Mrlja na crtežu: mnogougao se preboji ravnom bojom uzetom sa mesta uz (koordinate polja)."""
    a, k = c.a.copy(), c.k0
    p = ((np.array(poli, np.float64) - (c.ox, c.oy)) / k * 16).astype(np.int32)
    m = np.zeros(a.shape[:2], np.uint8)
    cv2.fillPoly(m, [p], 255, cv2.LINE_AA, 4)
    m = cv2.GaussianBlur(m, (0, 0), mek / k).astype(np.float32)[..., None] / 255
    x, y = int((uz[0] - c.ox) / k), int((uz[1] - c.oy) / k)
    b = np.median(a[y - 4:y + 5, x - 4:x + 5, :3].reshape(-1, 3), 0)
    a[..., :3] = u8(a[..., :3] * (1 - m) + b * m + .5)
    return Cel(a, c.ox, c.oy, k)


def masna():
    """Crvena mašna plišanog zeca (list „rekviziti") kao poseban crtež; čvor je u (549, 405), sredina glave u (385, 360)."""
    if "masna" not in _kes:
        c = list_("rekviziti", 3, 2)[2]
        k, x0, y0, x1, y1 = c.k0, 448, 312, 672, 612
        a = c.a[int((y0 - c.oy) / k):int((y1 - c.oy) / k), int((x0 - c.ox) / k):int((x1 - c.ox) / k)]
        f = a[..., :3].astype(np.int16)
        cr = ((f[..., 2] - np.maximum(f[..., 0], f[..., 1])) > 40).astype(np.uint8)
        cr = cv2.morphologyEx(cr, cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8))
        _, l, st, _ = cv2.connectedComponentsWithStats(cr)
        cr = (l == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
        m = cr | (cv2.dilate(cr, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) & (f.max(-1) < 88).astype(np.uint8))
        m = cv2.medianBlur(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), 5)
        A = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .8)[..., None]
        _kes["masna"] = Cel(u8(np.concatenate([a[..., :3] * A, 255 * A], -1) + .5), c.ox + int((x0 - c.ox) / k) * k, c.oy + int((y0 - c.oy) / k) * k, k)
    return _kes["masna"]


def vezi(c, meta, s, ugao, osa=(549, 405), okreni=False, boja=(1, 1, 1), obris=0.0, senka=.30, ispred=None):
    """Mašna se zaveže na crtež c: tačka osa ide u meta, s je veličina, ugao u stepenima; okreni: kao u ogledalu.
    obris: za koliko se podeblja linija (u poljima mašne); ispred: maska delova koji ostaju preko nje (prsti)."""
    m, k = masna(), c.k0
    a = c.a.astype(np.float32)
    b = np.pad(m.a, ((60, 60), (60, 60), (0, 0)))
    if obris:
        r = int(2 * obris / m.k0) | 1
        al = cv2.dilate(b[..., 3], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))).astype(np.float32)[..., None] / 255
        b = b.astype(np.float32)
        b = np.concatenate([b[..., :3] + np.array((24, 18, 20), np.float32) * np.clip(al - b[..., 3:] / 255, 0, 1), 255 * al], -1)
    z = -1.0 if okreni else 1.0
    r = np.deg2rad(ugao)
    C, S = np.cos(r) * s, np.sin(r) * s
    px, py = m.ox - 60 * m.k0 - osa[0], m.oy - 60 * m.k0 - osa[1]
    T = np.array([[C * z * m.k0, -S * m.k0, meta[0] + C * z * px - S * py], [S * z * m.k0, C * m.k0, meta[1] + S * z * px + C * py]])
    T[0, 2] -= c.ox
    T[1, 2] -= c.oy
    T /= k
    q = s * m.k0 / k                                                             # smanjenje: prvo zamuti da linije ne iskrzaju
    b = b.astype(np.float32)
    if q < .8:
        b = cv2.GaussianBlur(b, (0, 0), .42 / q)
    w = cv2.warpAffine(b, T, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR)
    if ispred is not None:
        w = w * (1 - ispred[..., None])
    if senka:
        d = 5 * s / k
        g = cv2.GaussianBlur(cv2.warpAffine(w[..., 3], np.float32([[1, 0, d * .5], [0, 1, d]]), (a.shape[1], a.shape[0])), (0, 0), 1.6 * s / k + .5)[..., None] / 255
        if ispred is not None:
            g = g * (1 - ispred[..., None])
        a[..., :3] *= 1 - senka * g
    al = w[..., 3:] / 255
    a[..., :3] = a[..., :3] * (1 - al) + w[..., :3] * np.array(boja, np.float32)
    if a.shape[2] == 4:
        a[..., 3:] = np.maximum(a[..., 3:], 255 * al)
    return Cel(u8(a + .5), c.ox, c.oy, k)


def saka(c, x0, y0, x1, y1, levo=0):
    """Maska šake (boja kože i njena linija) unutar pravougaonika: ono što je uz nju ide ispod prstiju.
    levo: sve levo od te linije je takođe zaklonjeno."""
    k = c.k0
    f = c.a[..., :3].astype(np.int16)
    m = np.zeros(f.shape[:2], np.uint8)
    o = (slice(int((y0 - c.oy) / k), int((y1 - c.oy) / k)), slice(int((x0 - c.ox) / k), int((x1 - c.ox) / k)))
    m[o] = ((f[o][..., 2] - f[o][..., 0] > 62) & (f[o][..., 2] > 150)).astype(np.uint8)
    m = cv2.morphologyEx(cv2.medianBlur(m, 5), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    m |= cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))) & (f.max(-1) < 96).astype(np.uint8)
    m[:, :max(int((levo - c.ox) / k), 0)] = 1
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), .8)


def podeli(c, linije, pojas=9):
    """Crtež grupe ljudi podeljen po obrisima: linije su otprilike povučene granice, a tačnu ivicu nalazi razlivanje
    boje sa obe strane. Vraća maske delova sleva nadesno; crna linija između ostaje u oba dela."""
    k = c.k0
    h, w = c.a.shape[:2]
    q = lambda p: np.round((np.array(p, np.float64) - (c.ox, c.oy)) / k).astype(np.int32)
    L = np.zeros((h, w), np.int32)
    for p in linije:
        z = np.zeros((h, w), np.uint8)
        cv2.fillPoly(z, [q(list(p) + [(1700, 900), (1700, -20)])], 1)
        L += z
    L += 1
    tr = np.zeros((h, w), np.uint8)
    for p in linije:
        cv2.polylines(tr, [q(p)], False, 1, int(2 * pojas / k))
    L[tr > 0] = 0
    cv2.watershed(c.a[..., :3].copy(), L)
    izl = []
    kr = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * r / k) | 1, int(2 * r / k) | 1))
    tam = ((c.a[..., :3].max(-1) < 80) & (c.a[..., 3] > 60)).astype(np.uint8)
    pun = (c.a[..., 3] > 60).astype(np.uint8)
    uz = cv2.dilate(tr, kr(7)) > 0                                               # samo uz rez: ostaci tuđe linije se brišu
    for i in range(1, len(linije) + 2):
        m = cv2.dilate((L == i).astype(np.uint8), np.ones((3, 3), np.uint8))
        m[(L > 0) & (L != i)] = 0
        m &= pun
        unutra = np.where(uz, cv2.erode(m, kr(2.6)), m)
        m |= cv2.dilate(m, kr(2.5)) & tam
        m = np.where(uz, m & cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, kr(4.5)), kr(3)), m)
        unutra = np.where(uz, unutra & cv2.dilate(cv2.morphologyEx(unutra, cv2.MORPH_OPEN, kr(4.5)), kr(3)), unutra)
        izl.append((unutra, m))
    return izl


def docrtaj(c, poli, uz, linija, deb=3.0):
    """Deo koji je na crtežu bio zaklonjen (kaput iza tuđeg rukava): ista boja i linija, ispod onoga što već postoji."""
    k = c.k0
    a = c.a.astype(np.float32)
    q = lambda p: ((np.array(p, np.float64) - (c.ox, c.oy)) / k * 16).astype(np.int32)
    m, l = np.zeros(a.shape[:2], np.uint8), np.zeros(a.shape[:2], np.uint8)
    cv2.fillPoly(m, [q(poli)], 255, cv2.LINE_AA, 4)
    u = np.linspace(0, 1, len(linija))
    v = np.linspace(0, 1, 120)
    p = np.array(linija, np.float64)
    kr = np.stack([np.convolve(np.pad(np.interp(v, u, p[:, i]), 14, "edge"), np.ones(29) / 29, "valid") for i in (0, 1)], 1)
    cv2.polylines(l, [q(kr)], False, 255, int(deb / k), cv2.LINE_AA, 4)
    x, y = int((uz[0] - c.ox) / k), int((uz[1] - c.oy) / k)
    b = np.median(a[y - 6:y + 7, x - 6:x + 7, :3].reshape(-1, 3), 0)
    m, l = m.astype(np.float32)[..., None] / 255, l.astype(np.float32)[..., None] / 255
    z = np.concatenate([b * m * (1 - l) + np.array((24, 18, 20), np.float32) * l, 255 * np.maximum(m, l)], -1)
    return Cel(u8(a + z * (1 - a[..., 3:] / 255) + .5), c.ox, c.oy, k)


def produzi_desno(c, y0, y1, dno, jos=320, nagib=.22):
    """Crtež presečen desnom ivicom lista (rukav): linije i boje se nastave istim pravcem, naviše udesno."""
    k, a = c.k0, c.a
    r0, r1 = int(max(y0 - c.oy, 0) / k), int((y1 - c.oy) / k)
    kol = np.where((a[r0:r1, :, 3] > 200).mean(0) > .5)[0].max() - int(5 / k)    # poslednja puna kolona, malo unutra
    n = int(jos / k)
    z = np.zeros((a.shape[0], kol + n, 4), np.uint8)
    z[:, :kol] = a[:, :kol]
    s = cv2.GaussianBlur(a[:, kol - 12:kol + 1], (0, 0), .8)[:, 6].astype(np.float32)
    yy = np.arange(a.shape[0], dtype=np.float32)[:, None] + nagib * np.arange(1, n + 1, dtype=np.float32)[None]
    d = cv2.remap(s[:, None, :], np.zeros_like(yy), yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    d[int((dno - c.oy) / k):] = 0
    z[:, kol:] = u8(d)
    ost = a[int((dno - c.oy) / k):, kol:]                                    # ispod rukava ostaje kako je nacrtano
    z[int((dno - c.oy) / k):, kol:kol + ost.shape[1]] = ost[:, :n]
    return Cel(z, c.ox, c.oy, k)


def svi(cs, *a, **k):
    return [None if c is None else osvetli(c, *a, **k) for c in cs]


def visina(y, H0=870, kam=1.5, m=1.75):
    """Koliko piksela sveta je visoka osoba čija su stopala na liniji y (hodnik tržnog centra)."""
    return (y - H0) / kam * m


class Prah:
    """Sitan prah u toplom svetlu: meke tačke, uvek iza likova."""

    def __init__(self, n, seme, vel=(1.2, 2.6), brz=(4, 12)):
        r = np.random.default_rng(seme)
        self.x, self.y, self.f = r.uniform(0, W, n), r.uniform(0, H, n), r.uniform(0, 6.28, n)
        self.s, self.v = r.uniform(*vel, n), r.uniform(*brz, n)

    def crtaj(self, F, t, boja=(120, 200, 255), jac=.5, dx=0.0):
        z = np.zeros((H // 2, W // 2), np.uint8)
        for x, y, s, v, f in zip(self.x, self.y, self.s, self.v, self.f):
            xx, yy = (x + 14 * np.sin(t * .7 + f) + dx) % W, (y + v * t) % H
            cv2.circle(z, (int(xx * 4), int(yy * 4)), int(s * 6), int(120 + 110 * np.sin(t * 1.7 + f * 3)), -1, cv2.LINE_AA, 3)
        z = cv2.GaussianBlur(z, (0, 0), 1.6)
        F += cv2.resize(z, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255 * np.array(boja, np.float32) * jac
        return F


def flik(t, rupe):
    """Treperenje svetla: rupe = [(početak, trajanje, jačina ostatka)], sa mekim ivicama od jedne slike."""
    k = 1.0
    for a, d, j in rupe:
        if a <= t < a + d:
            k = min(k, j)
    return k


def najveci(c, n=1):
    """Zadrži samo n najvećih povezanih delova crteža."""
    m = (c.a[..., 3] > 30).astype(np.uint8)
    k, l, st, _ = cv2.connectedComponentsWithStats(m)
    kr = 1 + np.argsort(-st[1:, 4])[:n]
    q = cv2.dilate(np.isin(l, kr).astype(np.uint8), np.ones((3, 3), np.uint8))
    return Cel(c.a * q[..., None], c.ox, c.oy, c.k0)
