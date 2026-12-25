"""Čin I · 00:45–01:55 — mrak, pucnji, banda, majka i prvi glitch."""
from motor import *
from s1 import sija, trka

CRV, HLAD = (58, 46, 228), (232, 190, 152)

# ---------- pomoć za mračne scene ----------
def tama(c, j=1.0, boja=(.56, .44, .41), sat=.84, dole=.80, gore=1.0, strana=1):
    """Lik u mraku: hladna boja, crveni rub od sigurnosnih lampi i tanak hladan rub sa druge strane."""
    return osvetli(c, boja, sat=sat, rub=[(CRV, (6 * strana, 3), .85 * j), (HLAD, (-5 * strana, 3), .30 * j)], dole=dole, gore=gore)


def tame(cs, *a, **k):
    return [None if c is None else tama(c, *a, **k) for c in cs]


LAMPE = [(790, 62, 1.0), (2168, 78, 1.0), (1003, 425, .5), (1796, 420, .5), (2078, 860, .35)]
ODRAZI = [(815, 1620, .8), (2155, 1615, .8), (995, 1310, .45), (1835, 1370, .45)]


def mrak(M, t, blur=0.0, jac=1.0, vatra=1.0, gain=1.0):
    """Hodnik posle napada: crvene lampe kruže, vatra u dnu treperi."""
    F = pozadina2(mutna("bg_mrak", blur), M) if blur else pozadina(podloga("bg_mrak"), M)
    if gain != 1.0:
        F *= gain
    for n, (x, y, j) in enumerate(LAMPE):
        p = max(np.sin(t * 5.4 + n * 1.3), 0) ** 1.5
        sija(F, M, x, y, 130 + 420 * j, (44, 30, 230), (.16 + .55 * p) * j * jac)
    for n, (x, y, j) in enumerate(ODRAZI):
        p = max(np.sin(t * 5.4 + n * 1.3), 0) ** 1.5
        sija(F, M, x, y, 60 + 220 * j, (44, 30, 220), (.10 + .40 * p) * j * jac)
    v = .62 + .25 * np.sin(t * 11.3) * np.sin(t * 7.1 + 1) + .13 * np.sin(t * 23)
    sija(F, M, 1170, 915, 460, (24, 88, 225), .42 * v * vatra)
    sija(F, M, 1300, 950, 210, (40, 130, 250), .40 * v * vatra)
    return F


def magla(F, t, boja, jac, brz=(30, -10), raz=1.0, k=1.0, od=None, do=None):
    """Dim preko kadra; od/do: visina (px) na kojoj počinje i na kojoj je pun."""
    d = dim(t, brz, raz, k) * jac
    if od is not None:
        d = d * np.clip((YY - od) / (do - od), 0, 1)
    d = d[..., None]
    F *= 1 - d
    F += d * np.array(boja, np.float32)
    return F


class Iskre:
    """Snop varnica iz jedne tačke (u svetu), sa težinom; crta se kao kratke linije."""

    def __init__(self, t0, x, y, n, seme, brz=(300, 1100), ugao=(-160, -20), zivot=(.25, .9), tez=1500):
        r = np.random.default_rng(seme)
        a, v = np.deg2rad(r.uniform(*ugao, n)), r.uniform(*brz, n)
        self.t0, self.x, self.y, self.vx, self.vy = t0, x, y, np.cos(a) * v, np.sin(a) * v
        self.z, self.g, self.k = r.uniform(*zivot, n), tez, r.uniform(0, .12, n)

    def crtaj(self, F, M, t, boja=(120, 205, 255), oreol=(20, 90, 235), jac=1.0, tlo=None):
        q = t - self.t0
        if q < 0 or q > self.z.max() + .15:
            return F
        s = np.zeros((H // 2, W // 2), np.uint8)
        for vx, vy, z, d in zip(self.vx, self.vy, self.z, self.k):
            u = q - d
            if u < 0 or u > z:
                continue
            p = []
            for w in (u, max(u - .035, 0)):
                X, Y = self.x + vx * w * (1 - .25 * w), self.y + vy * w + .5 * self.g * w * w
                if tlo is not None and Y > tlo:
                    Y = tlo - abs(Y - tlo) * .25
                P = M @ np.array([X, Y, 1])
                p.append((int(np.clip(P[0], -3000, 5000) * 2), int(np.clip(P[1], -3000, 5000) * 2)))
            cv2.line(s, p[0], p[1], int(255 * (1 - (u / z) ** 2)), 2, cv2.LINE_AA, 2)
        g = cv2.GaussianBlur(s, (0, 0), 7)
        F += cv2.resize(s, (W, H)).astype(np.float32)[..., None] / 255 * np.array(boja, np.float32) * jac
        F += cv2.resize(g, (W, H)).astype(np.float32)[..., None] / 255 * np.array(oreol, np.float32) * 2.2 * jac
        return F


def blesak(F, x, y, jac, boja=(190, 225, 255), r=900):
    """Pucanj: beli sjaj iz jedne tačke kadra i kratko osvetljenje svega."""
    if jac <= 0:
        return F
    svetlo(F, krug(x, y, r, 1.6), boja, .9 * jac)
    svetlo(F, krug(x, y, r * .22, 1.2), (255, 255, 255), 1.1 * jac)
    return F


def pad_bleska(t, hici, d=(1.0, .55, .28, .12)):
    """Jačina bleska u trenutku t: pun na prvoj slici, pa brzo nestaje."""
    k = 0.0
    for a in hici:
        i = int(round((t - a) * FPS))
        if 0 <= i < len(d):
            k = max(k, d[i])
    return k


_eks = {}


def eksplozija(f, seme=3):
    """Crtana vatrena lopta (f = 0–1) u ravnim bojama sa linijom, kao na starim folijama. Polje 1000x1000, centar (500, 560)."""
    kl = (round(f, 3), seme)
    if kl in _eks:
        return _eks[kl]
    r = np.random.default_rng(seme)
    n = 34
    a, d, v, s = r.uniform(0, 6.283, n), r.uniform(.05, 1, n) ** .6, r.uniform(.6, 1.2, n), r.uniform(.15, .32, n)
    yy, xx = np.mgrid[-1.12:.88:500j, -1:1:500j].astype(np.float32)
    g = 1 - (1 - f) ** 3
    p = np.full(xx.shape, -9, np.float32)
    v2 = np.full(xx.shape, -9, np.float32)
    for i in range(n):
        cx, cy = np.cos(a[i]) * d[i] * v[i] * g * .62, np.sin(a[i]) * d[i] * v[i] * g * .50 - .30 * f * f - .08 * g
        R = s[i] * (.45 + 1.0 * g) * (1 - .25 * f)
        q = 1 - ((xx - cx) ** 2 + (yy - cy) ** 2) / R ** 2
        p = np.maximum(p, q)
        v2 = np.maximum(v2, q - .75 * d[i] * f - .15 * i / n)
    sum_ = cv2.resize(DIM[40:140, 100:200], (500, 500), interpolation=cv2.INTER_CUBIC)
    sit = cv2.resize(DIM[200:300, 300:400], (500, 500), interpolation=cv2.INTER_CUBIC) + .7 * cv2.resize(DIM[300:500, 500:700], (500, 500), interpolation=cv2.INTER_CUBIC)
    p, v2 = p + sum_ * .5 + sit * 1.6 * f - 1.15 * max(f - .42, 0), v2 + sum_ * .6 + sit * .9 * f - 1.05 * max(f - .25, 0)
    sv = p - np.roll(np.roll(p, 26, 0), 18, 1)                                   # osvetljena strana dima
    out = np.zeros((500, 500, 4), np.float32)
    for prag, polje, boja in ((0, p, (44, 36, 40)), (.22, np.where(sv > .05, p, -9), (74, 60, 66)), (.02, v2, (28, 40, 168)), (.26, v2, (34, 104, 242)), (.50, v2, (70, 196, 255)), (.74, v2, (214, 250, 255))):
        m = np.clip((polje - prag) * 18, 0, 1)[..., None]
        out = out * (1 - m) + np.array((*boja, 255), np.float32) * m
    al = np.clip(p * 18, 0, 1) * np.clip((1.04 - f) / .22, 0, 1)
    rub = np.clip(p * 18, 0, 1) - np.clip((p - .09) * 18, 0, 1)
    out[..., :3] *= (1 - (.75 - .5 * min(f * 1.6, 1)) * rub)[..., None]
    out[..., 3] = 255
    out *= al[..., None]
    _eks[kl] = Cel(u8(cv2.resize(out, (1000, 1000), interpolation=cv2.INTER_CUBIC)))
    return _eks[kl]


class Krhotine:
    """Ravni crtani komadi stakla koji lete i okreću se."""

    def __init__(self, t0, x, y, n, seme, brz=(500, 1700), ugao=(120, 240), vel=(10, 46), boja=(226, 214, 190), tez=1500):
        r = np.random.default_rng(seme)
        a, v = np.deg2rad(r.uniform(*ugao, n)), r.uniform(*brz, n)
        self.t0, self.x, self.y, self.vx, self.vy = t0, x, y, np.cos(a) * v, np.sin(a) * v
        self.o, self.w, self.g, self.boja = r.uniform(0, 6.28, n), r.uniform(-14, 14, n), tez, boja
        self.p = [np.array([(np.cos(b) * q, np.sin(b) * q) for b, q in zip(np.sort(r.uniform(0, 6.28, 4)), r.uniform(.5, 1, 4))]) * r.uniform(*vel) for _ in range(n)]

    def crtaj(self, F, M, t, jac=1.0):
        q = na(t, 2) - self.t0
        if q < 0:
            return F
        A = np.zeros((H, W, 3), np.uint8)
        m = np.zeros((H, W), np.uint8)
        for vx, vy, o, w, p in zip(self.vx, self.vy, self.o, self.w, self.p):
            X, Y = self.x + vx * q, self.y + vy * q + .5 * self.g * q * q
            c, s = np.cos(o + w * q), np.sin(o + w * q)
            T = np.stack([p[:, 0] * c - p[:, 1] * s + X, (p[:, 0] * s + p[:, 1] * c) * (.35 + .65 * abs(np.cos(w * q + o))) + Y, np.ones(len(p))])
            P = np.round((M @ T).T * 8).astype(np.int32)
            if np.abs(P).max() > 60000:
                continue
            k = .55 + .45 * abs(np.sin(o * 3 + w * q))
            cv2.fillPoly(m, [P], 235, cv2.LINE_AA, 3)
            cv2.fillPoly(A, [P], tuple(int(b * k) for b in self.boja), cv2.LINE_AA, 3)
            cv2.polylines(A, [P], True, (30, 24, 26), 2, cv2.LINE_AA, 3)
        al = m.astype(np.float32)[..., None] / 255 * jac
        F *= 1 - al
        F += A.astype(np.float32) * al
        return F


# ---------- 00:45 svetlo se gasi deo po deo, prvi pucnji ----------
@scena("a13", 3.5)
def gasenje(S):
    bg = podloga("bg_topli")
    tam = Cel(u8(boje(bg.a.astype(np.float32), (.30, .20, .185), .60)))
    P = list_("panika", 2, 2)
    PD = [ogledalo(c, 768) for c in P]
    sv = (svi(P, (.62, .68, .74)), svi(PD, (.62, .68, .74)))
    tm = (tame(P, .8, (.25, .185, .175), .6), tame(PD, .8, (.25, .185, .175), .6, strana=-1))
    T = (1.20, .92, .64)                                                         # blizu, sredina, daleko
    hici = (1.95, 2.38, 3.0)
    red = [(1085, 2400, -560, 0, 0, 2), (1140, 700, 600, 1, 2, 2), (1215, 2900, -640, 0, 1, 1), (1330, 150, 720, 1, 0, 1), (1500, 3300, -860, 0, 3, 0), (1500, 5400, -860, 0, 1, 0)]
    for i, t, u in S:
        kam = Kam(1536 + 10 * np.sin(t * 5), 960 - 20 * ease(u), 2850 - 420 * ease(u), rot=.35 * np.sin(t * 6))
        M = kam.m()
        L, D = pozadina(bg, M), pozadina(tam, M)
        treperi(L, "bg_topli", M, t, 40)
        p = M @ np.array([1536, 880, 1])
        r = np.maximum(np.abs(XX[::4, ::4] - p[0]), np.abs(YY[::4, ::4] - p[1] + 60) * 1.5) / kam.z      # odeljci hodnika u perspektivi
        k = [1.0 if t < a else (.30 if a + .08 < t < a + .13 else 0.0) for a in T]   # trzaj pa mrak
        m = np.where(r > 1060, k[0], np.where(r > 590, k[1], k[2])).astype(np.float32)
        m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 3), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        F = D + (L - D) * m
        b = pad_bleska(t, hici)
        if b:
            svetlo(F, krug(p[0], p[1], 760, 1.3), (120, 190, 255), .85 * b)
            svetlo(F, krug(p[0], p[1] + 330, 900, 2.2), (80, 140, 220), .35 * b)
        for y, x0, vx, s, f, z in red:
            c = (sv if t < T[z] else tm)[s]
            trka(F, M, c, t, x0, vx * (1 if t < 1.95 else 1.25), y, visina(y) / 640, f, sen=.2)
        if b:
            blesak(F, p[0] - 60, p[1] - 40, b * .8, r=520)
        if t > 1.5:                                                              # pale se crvene sigurnosne lampe
            q = lin(t, 1.5, 1.8) * (.35 + .65 * max(np.sin((t - 1.5) * 5.4), 0) ** 1.5)
            for x, y in ((520, 250), (2560, 250), (1010, 520), (2080, 520)):
                sija(F, M, x, y, 520 if y < 300 else 260, (44, 30, 232), .75 * q)
        F = sjaj(F, 172, .34)
        F = potres(F, 2 + 9 * b, S.r)
        S.add(boje(F, (1.03, 1.0, 1.0), .98, 1.05))
        for a in T:
            if abs(t - a) < .5 / FPS:
                S.dog("prekidac")
        for a in hici:
            if abs(t - a) < .5 / FPS:
                S.dog("pucanj", .8)


# ---------- 00:48,5 panika pod strobom, pada lampa ----------
_lampa = {}


def neonka(ziva=1.0):
    """Plafonska svetiljka sa dve cevi (nacrtana)."""
    k = round(ziva, 1)
    if k not in _lampa:
        a = np.zeros((240, 1000, 4), np.uint8)
        def poli(p, b, o=True):
            q = np.round(np.array(p) * 8).astype(np.int32)
            cv2.fillPoly(a, [q], (*b, 255), cv2.LINE_AA, 3)
            if o:
                cv2.polylines(a, [q], True, (22, 18, 20, 255), 7, cv2.LINE_AA, 3)
        poli([(20, 60), (980, 60), (940, 20), (60, 20)], (74, 64, 62))
        poli([(20, 60), (980, 60), (955, 150), (45, 150)], (104, 92, 88))
        for y in (82, 120):
            b = tuple(int(v * k + 70 * (1 - k)) for v in (255, 250, 236))
            poli([(70, y - 12), (930, y - 12), (926, y + 12), (74, y + 12)], b)
        poli([(20, 60), (60, 60), (80, 150), (45, 150)], (60, 52, 50))
        poli([(980, 60), (940, 60), (920, 150), (955, 150)], (60, 52, 50))
        _lampa[k] = Cel(a)
    return _lampa[k]


@scena("a14", 4.5)
def strob(S):
    P = list_("panika", 2, 2)
    PD = [ogledalo(c, 768) for c in P]
    tm = (tame(P, 1.0, (.24, .175, .165)), tame(PD, 1.0, (.24, .175, .165), strana=-1))
    fl = (svi(P, (1.0, .92, .86), sat=.55), svi(PD, (1.0, .92, .86), sat=.55))
    jed = [isecak(p, [(-40, 0), (345, 0), (300, 900), (-40, 900)]) for p in P]
    crn = (svi(jed, (.07, .05, .05), sat=.4), svi([ogledalo(c, 768) for c in jed], (.07, .05, .05), sat=.4))
    G3 = tama(list_("gomila", 2, 2)[3], 1.0, (.24, .175, .165))
    G3f = osvetli(list_("gomila", 2, 2)[3], (1.0, .92, .86), sat=.55)
    hici = (.21, .84, 1.38, 2.33, 2.88, 3.5, 4.12)
    TP = 1.62                                                                    # pukne nosač lampe
    isk = [Iskre(TP, 1330, 330, 60, 5), Iskre(TP + .08, 1330, 330, 40, 6), Iskre(TP + .66, 1650, 1490, 90, 7, (400, 1500), (-175, -5)),
           Iskre(.84, 520, 420, 40, 8), Iskre(2.88, 2620, 460, 45, 9)]
    kr = Krhotine(TP + .66, 1650, 1480, 26, 4, (300, 1300), (190, 350), (8, 34), (236, 230, 220))
    for i, t, u in S:
        b = pad_bleska(t, hici, (1.0, .7, .3, .12))
        kam = Kam(1560 + 34 * np.sin(t * 3.1) + 18 * np.sin(t * 7.7), 1010 + 14 * np.sin(t * 5.3), 2150 - 330 * ease(u), rot=1.6 * np.sin(t * 2.3) + .5 * np.sin(t * 9))
        M = kam.m()
        F = mrak(M, t, blur=3, gain=1.25)
        if b:
            F = F * (1 + 2.0 * b) + np.array((34, 28, 24), np.float32) * b
        for y, x0, vx, s, f in ((1130, 2500, -620, 0, 0), (1190, 500, 640, 1, 2)):
            trka(F, M, tm[s], t, x0, vx, y, visina(y) / 640, f, sen=.15)
            if b:
                trka(F, M, fl[s], t, x0, vx, y, visina(y) / 640, f, sen=0, alfa=b * .8)
        x3 = 1720 - 40 * (int(t * FPS / 3) % 2)
        if 1.2 < t < 3.4:                                                        # neki stanu i sagnu se
            for c, al in ((G3, 1.0), (G3f, b)):
                stavi(F, c, M, x3, 1360, visina(1360) / 830, (760, 830), alfa=al)
        magla(F, t, (40, 32, 32), .55, (60, -14), 1.2, 1.0, 380, 980)
        for y, x0, vx, s, f in ((1390, 3300, -900, 0, 1), (1390, 5500, -900, 0, 3), (1460, -700, 980, 1, 0)):
            trka(F, M, tm[s], t, x0, vx, y, visina(y) / 640, f, sen=.2)
            if b:
                trka(F, M, fl[s], t, x0, vx, y, visina(y) / 640, f, sen=0, alfa=b)
        # lampa: visi, otkine se na jednoj strani, zaljulja i padne
        q = t - TP
        if q < .66 + .2:
            if q < 0:
                x, y, r = 1650, 300, 0
            elif q < .22:
                x, y, r = 1650, 300, 34 * ease(q / .22)
            else:
                w = q - .22
                x, y, r = 1650 + 30 * w, 300 + min(2600 * w * w + 300 * w, 1180), 34 + 60 * w
            z = max(1.0 if q < 0 and (i // 2) % 7 else .35, b) if q < .22 else .3
            stavi(F, neonka(round(z, 1)), M, x - 320, y, .64, (0, 60), rot=r)
            if z > .8:
                svetlo(F, krug(*(M @ np.array([x, y + 60, 1])), 620, 1.8), (150, 140, 120), .35)
        for s in isk:
            s.crtaj(F, M, t, tlo=1500)
        kr.crtaj(F, M, t)
        for a, x0, vx, s in ((.42, 3100, -3300, 0), (3.45, 100, 3300, 1)):          # po jedna silueta promakne tik ispred kamere
            if a < t < a + 1.1:
                trka(F, M, crn[s], t - a, x0, vx, 2200, 2.5, 1, blur=11, sen=0)
        F = sjaj(F, 160, .42)
        F = potres(F, 5 + 13 * b, S.r)
        if b > .9:
            F = rgbsplit(u8(F), 5).astype(np.float32)
        S.add(boje(F, (1.05, 1.0, 1.0), .92, 1.10))
        for a in hici:
            if abs(t - a) < .5 / FPS:
                S.dog("pucanj")
        if abs(t - TP) < .5 / FPS:
            S.dog("varnice")
        if abs(t - TP - .66) < .5 / FPS:
            S.dog("lampa_pad")


# ---------- 00:53 mala eksplozija u izlogu ----------
@scena("a15", 2.0)
def prasak(S):
    P = list_("panika", 2, 2)
    tm = tame(P, 1.0, (.24, .175, .165))
    hot = svi(P, (.42, .56, .74), sat=.75, rub=[((90, 200, 255), (-12, 2), 1.7)])
    crn = svi([isecak(p, [(-40, 0), (345, 0), (300, 900), (-40, 900)]) for p in P], (.05, .035, .035), sat=.3)
    T0 = .80
    X, Y = 2440, 1010
    kr = [Krhotine(T0, X, Y - 60, 70, 3, (500, 2300), (110, 260), (10, 60)), Krhotine(T0, X, Y, 26, 9, (900, 2900), (150, 215), (40, 120), (170, 150, 130))]
    isk = [Iskre(T0, X, Y, 120, 11, (500, 2200), (-250, -80), (.3, 1.1)), Iskre(T0 + .2, X, Y - 80, 60, 12, (300, 1200), (-230, -60), (.3, 1.2), 900)]
    for i, t, u in S:
        q = t - T0
        ud = 1 if q < 0 else 0
        w = max(1 - max(q, 0) / .5, 0) if q >= 0 else 0
        kam = Kam(1980 - 90 * iz(lin(t, T0, T0 + .5)), 1010, 1900 + 130 * iz(lin(t, T0, T0 + .4)), rot=-1.2 - 1.8 * w * np.sin(q * 34))
        M = kam.m()
        F = mrak(M, t, gain=1.2)
        g = 0 if q < 0 else (1.0 if q < .1 else max(1 - (q - .1) / 1.5, 0) ** 1.4)
        if g:
            p = M @ np.array([X, Y, 1])
            F = F * (1 + 1.7 * g)
            svetlo(F, krug(p[0], p[1], 1750, 1.5), (46, 128, 240), 1.0 * g)
            svetlo(F, krug(p[0] - 300, p[1] + 420, 1300, 2.0), (30, 90, 200), .6 * g)
        for y, x0, f in ((1150, 2000, 0), (1210, 2450, 2)):
            trka(F, M, tm, t, x0, -640, y, visina(y) / 640, f, sen=.15)
            if g:
                trka(F, M, hot, t, x0, -640, y, visina(y) / 640, f, sen=0, alfa=min(g * 1.2, 1))
        if q >= 0:
            f = min(int(q * FPS / 2) / 25, 1)
            stavi(F, eksplozija(f), M, X, Y, .95 + .75 * iz(q / .6), (500, 560), alfa=1)
            sija(F, M, X, Y - 40, 1100, (40, 130, 250), .75 * g)
            if q < .09:
                F = F * .25 + np.array((215, 240, 255), np.float32) * .75
        for s in isk:
            s.crtaj(F, M, t, tlo=1500)
        for k in kr:
            k.crtaj(F, M, t)
        trka(F, M, tm, t, 1900, -950, 1450, visina(1450) / 640, 1, sen=.2)
        if g:
            trka(F, M, hot, t, 1900, -950, 1450, visina(1450) / 640, 1, sen=0, alfa=min(g * 1.2, 1))
        if t < .8:
            trka(F, M, crn, t, 3350, -3000, 2230, 2.5, 3, blur=11, sen=0)
        F = sjaj(F, 165, .45)
        F = potres(F, 3 + 24 * w, S.r)
        S.add(boje(F, (.98, 1.0, 1.04), 1.0, 1.08))
        if i == round(T0 * FPS):
            S.dog("eksplozija")


# ---------- 00:55 banda izlazi iz dima ----------
_banda = {}


def banda():
    """Četiri faze sporog hoda, poravnate po vođi (samo levo-desno, da ostane prirodno dizanje)."""
    if "b" not in _banda:
        cs = [Cel(c.a, c.ox, c.oy, c.k0) for c in list_("banda_hod", 2, 2)]
        oy = [c.oy for c in cs]
        poravnaj(cs, (700, 0, 890, 330), dom=110)
        for c, y in zip(cs, oy):
            c.oy = y
        oci = []
        for c in cs:                                                             # oči i zubi posebno: vide se kroz dim
            m = (c.a[..., :3].min(-1) > 118) & (np.arange(c.a.shape[0])[:, None] * c.k0 + c.oy < 300)
            a = c.a.copy()
            a[~cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)] = 0
            oci.append(Cel(a, c.ox, c.oy, c.k0))
        _banda["b"], _banda["o"] = cs, oci
    return _banda["b"], _banda["o"]


@scena("a16", 7.0)
def izlazak(S):
    cs, oci = banda()
    B = [osvetli(c, (.92, .80, .78), sat=.7, rub=[((40, 60, 235), (5, 4), .95), ((40, 60, 235), (-5, 4), .75)], dole=.75) for c in cs]
    st = podloga("st_banda")
    va = Varnice(46, 3, (40, 130))
    REZ = 4.6
    for i, t, u in S:
        if t < REZ:
            k = int(t * FPS / 4)                                                 # spor, težak korak: crtež na četiri slike
            q = k * 4 / FPS / REZ
            f = (0, 1, 2, 3)[k % 4]
            kam = Kam(1536 + 14 * np.sin(t * 1.4), 960 - 20 * ease(t / REZ), 1720 - 200 * ease(t / REZ))
            M = kam.m()
            F = mrak(M, t, gain=1.15, vatra=1.4)
            y = 1120 + 250 * q ** 1.2
            s = visina(y) / 800 * 1.12
            sij = max(np.sin(t * 5.4), 0) ** 1.5
            # crveno svetlo iza bande
            p = M @ np.array([1536, y - 500 * s, 1])
            svetlo(F, krug(p[0], p[1], 900, 1.7), (46, 40, 190), .34 + .22 * sij)
            magla(F, t, (50, 42, 58), .74, (46, -8), 1.3, 1.7)
            magla(F, t * .8 + 3, (40, 34, 92), .45, (-30, -14), .8, 1.8, 250, 700)
            vid = ease(lin(t, .9, 2.4))
            for px, rx in ((350, 130), (560, 130), (790, 160), (1010, 130), (1210, 130)):
                senka_pod(F, M, 1536 + (px - 790) * s, y, rx * s, 22 * s, .55 * vid)
            stavi(F, B[f], M, 1536, y, s, (790, 812), alfa=.10 + .90 * vid)
            magla(F, t + 7, (54, 46, 60), .95 - .45 * vid, (-58, -12), 1.0, 1.7, 330 + 240 * vid, 900 + 60 * vid)
            # oči i osmesi prvi izrone iz dima, jedan po jedan
            for n, (x0, x1) in enumerate(((690, 890), (440, 690), (890, 1110), (220, 440), (1110, 1420))):
                a = lin(t, .35 + .16 * n, .42 + .16 * n)
                if a > 0:
                    if (n, f) not in _banda:
                        _banda[(n, f)] = isecak(oci[f], [(x0, -50), (x1, -50), (x1, 900), (x0, 900)])
                    c = _banda[(n, f)]
                    stavi(F, c, M, 1536, y, s, (790, 812), alfa=a * .9)
                    stavi(F, c, M, 1536, y, s, (790, 812), alfa=a * .55, blur=9, nacin="dodaj")
                    stavi(F, c, M, 1536, y, s, (790, 812), alfa=a * .8, blur=26, nacin="dodaj")
                    if abs(t - .35 - .16 * n) < .5 / FPS:
                        S.dog("oci", 1 if n == 0 else .5)
            va.crtaj(F, t, jac=.8)
            if k % 2 == 0 and i % 4 == 0 and t > .8:
                S.dog("cizma", .5 + .5 * q)
        else:
            q = (t - REZ) / (7.0 - REZ)
            kam = Kam(1524, 830 - 170 * ease(q), 2900 - 900 * iz(q), rot=-1.0 + 1.0 * iz(q))
            M = kam.m()
            F = pozadina(st, M)
            sij = max(np.sin((t - REZ) * 5.4 + .5), 0) ** 1.5
            for x, y, r in ((185, 482, 520), (2852, 482, 520), (1536, 420, 1100)):
                sija(F, M, x, y, r, (44, 32, 226), (.18 + .5 * sij) * (.5 if r > 600 else 1))
            magla(F, t, (74, 60, 62), .62, (40, -6), 1.2, 1.0, 420, 860)
            for x, y in ((720, 425), (775, 425), (1086, 395), (1142, 395), (1498, 328), (1552, 328), (1914, 400), (1970, 400), (2276, 428), (2330, 428)):
                sija(F, M, x, y, 60, (225, 235, 245), .5 + .2 * np.sin(t * 20))
            va.crtaj(F, t, jac=.9)
            if i == round(REZ * FPS):
                S.dog("udar_bas")
        F = sjaj(F, 168, .40)
        F = potres(F, 1.6, S.r)
        S.add(boje(F, (1.04, 1.0, 1.02), 1.0, 1.08))


# ---------- 01:02 čizme ----------
@scena("a17", 2.0)
def cizme(S):
    cs, _ = banda()
    pol = [(655, 560), (905, 560), (905, 900), (655, 900)]
    N = [osvetli(isecak(c, pol), (1.15, 1.0, .98), sat=.7, rub=[((40, 60, 235), (4, 3), 1.0), ((190, 160, 130), (-3, 2), .5)]) for c in cs]
    ST = [osvetli(isecak(c, [(a, 560), (b, 560), (b, 900), (a, 900)]), (.62, .52, .52), sat=.6, rub=[((40, 50, 225), (4, 3), .9)]) for c in cs for a, b in ((470, 650),)]
    DE = [osvetli(isecak(c, [(a, 560), (b, 560), (b, 900), (a, 900)]), (.62, .52, .52), sat=.6, rub=[((40, 50, 225), (-4, 3), .9)]) for c in cs for a, b in ((930, 1100),)]
    kugla = ukras()
    TK = 1.04                                                                    # čizma zgazi ukras
    kr = Krhotine(TK, 1610, 1390, 30, 5, (260, 1050), (195, 345), (9, 34), (60, 52, 214), 1700)
    for i, t, u in S:
        k = int(t * FPS / 4)
        kam = Kam(1536 + 30 * u, 1210, 1180 - 60 * ease(u), rot=-2.0 + 1.0 * u)
        M = kam.m()
        F = mrak(M, t, blur=13, gain=1.35, vatra=1.3)
        magla(F, t, (52, 44, 58), .75, (50, -6), 1.2, 1.7, 100, 700)
        q = k * 4 / FPS / 2.0
        for L, x, y, s, ax in ((ST, 1080, 1285, 1.95, 560), (DE, 2010, 1295, 1.95, 1015)):
            c = L[(k + 2) % 4]
            yy = y + 90 * q
            senka_pod(F, M, x, yy, 260, 26, .6)
            stavi(F, odraz(c, 800, .22, 160, 6), M, x, yy, s, (ax, 800))
            stavi(F, c, M, x, yy, s, (ax, 790), blur=6)
        c = N[k % 4]
        y, s = 1262 + 262 * q, 2.35 + 1.15 * q
        senka_pod(F, M, 1536, y, 330 * s / 2.6, 34, .65)
        stavi(F, odraz(c, 812, .30, 170, 5), M, 1536, y, s, (788, 812))
        if t < TK:
            senka_pod(F, M, 1622, 1414, 64, 12, .7)
            stavi(F, kugla, M, 1622, 1364, .5, (120, 130))
        stavi(F, c, M, 1536, y, s, (788, 812))
        kr.crtaj(F, M, t)
        F = sjaj(F, 165, .42)
        F = potres(F, 1.2 + (7 if (i % 4) < 2 and k % 2 == 0 else 0), S.r)
        S.add(boje(F, (1.05, 1.0, 1.0), 1.0, 1.10))
        if i % 4 == 0 and k % 2 == 0:
            S.dog("cizma")
        if i == round(TK * FPS):
            S.dog("staklo")


def ukras():
    """Crvena jelkina kugla (nacrtana)."""
    a = np.zeros((960, 960, 4), np.uint8)
    cv2.rectangle(a, (440, 60), (520, 150), (70, 130, 170, 255), -1)
    cv2.rectangle(a, (440, 60), (520, 150), (24, 20, 26, 255), 12)
    cv2.circle(a, (480, 520), 380, (52, 44, 196, 255), -1, cv2.LINE_AA)
    m = np.zeros(a.shape[:2], np.uint8)
    cv2.circle(m, (480, 520), 380, 255, -1)
    n = np.zeros_like(m)
    cv2.circle(n, (400, 430), 390, 255, -1)
    a[(m > 0) & (n == 0)] = (34, 26, 128, 255)
    cv2.ellipse(a, (350, 370), (110, 62), -42, 0, 360, (196, 188, 246, 255), -1, cv2.LINE_AA)
    cv2.circle(a, (480, 520), 380, (24, 18, 30, 255), 14, cv2.LINE_AA)
    return Cel(cv2.resize(a, (480, 480), interpolation=cv2.INTER_AREA), 0, 0, .5)


# ---------- 01:04 vođa sa megafonom ----------
@scena("a18", 10.0)
def vodja(S):
    c = list_("vodja_megafon", 3, 2)
    poravnaj(c[:3], (380, 380, 640, 700))
    V = [osvetli(x, (1.25, 1.12, 1.10), sat=.75, rub=[((44, 56, 238), (6, 4), 1.0), ((214, 178, 146), (-5, 3), .45)], dole=.8) for x in c]
    G, oci = banda()
    vodj = [(660, -40), (915, -40), (915, 900), (660, 900)]
    GB = osvetli(bez(G[1], vodj), (.75, .64, .64), sat=.6, rub=[((40, 52, 230), (5, 4), .9), ((40, 52, 230), (-5, 4), .6)])
    GV = osvetli(G[1], (.85, .72, .72), sat=.6, rub=[((40, 52, 230), (5, 4), .9), ((40, 52, 230), (-5, 4), .6)])
    st = podloga("st_vodja")
    crn = [osvetli(silueta(x, (15, 11, 11)), rub=[((46, 60, 236), (0, 6), .9)]) for x in list_("gomila_leze", 2, 2)]
    va = Varnice(40, 8, (40, 130))
    A, B = 1.35, 5.55                                                            # početak dve rečenice
    for i, t, u in S:
        sij = max(np.sin(t * 5.4), 0) ** 1.5
        if t < 5.1:
            v = nivo("vodja1", t - A)
            q = 0 if t < .62 else 1 if t < .84 else 3 if A + 1.55 < t < A + 2.98 else 2
            k = ease(lin(t, 0, 5.1))
            kam = Kam(1500, 1010 - 60 * k, 1900 - 330 * k, rot=-2.5)
            M = kam.m()
            F = mrak(M, t, blur=7, gain=1.3, vatra=1.3)
            p = M @ np.array([1500, 900, 1])
            svetlo(F, krug(p[0], p[1], 950, 1.7), (44, 36, 188), .30 + .22 * sij)
            y = 1420
            stavi(F, GB, M, 1500, y, 1.02, (790, 812), blur=5)
            magla(F, t, (54, 46, 60), .62, (44, -8), 1.2, 1.6, 420, 1000)
            s = 1.30
            X, Y = 1505, 1780
            d = (0, 3)[(i // 2) % 2] * min(v, 1) if q >= 2 else 0                # megafon trza u ritmu glasa
            stavi(F, V[q], M, X, Y + d, s, (510, 860))
            S.v = v
        elif t < 8.0:
            q = t - 5.1
            v = nivo("vodja2", t - B)
            k = ease(q / 2.9)
            kam = Kam(1420 + 110 * k, 830 + 10 * k, 2500 - 560 * k, rot=2.0 - 2.4 * k)
            M = kam.m()
            F = pozadina(st, M)
            sija(F, M, 90, 465, 700, (44, 32, 228), .25 + .5 * sij)
            for x, y, r in ((1236, 506, 120), (1512, 650, 118)):
                sija(F, M, x, y, r, (235, 240, 246), .30 + .16 * np.sin(t * 19))
            magla(F, t, (52, 46, 58), .42, (52, -10), 1.1, 1.6, 300, 900)
            if v > .15:                                                          # sjaj u levku pulsira sa glasom
                sija(F, M, 2110, 1390, 560, (70, 70, 120), .30 * min(v, 1.3))
        else:
            q = t - 8.0
            v = 0
            k = ease(q / 2.0)
            kam = Kam(1536, 1000 - 30 * k, 2300 + 190 * k, rot=-1.0)
            M = kam.m()
            F = mrak(M, t, blur=2, gain=1.3, vatra=1.4)
            p = M @ np.array([1536, 800, 1])
            svetlo(F, krug(p[0], p[1], 1000, 1.6), (44, 36, 190), .34 + .24 * sij)
            y = 1230
            for px in (350, 560, 1010, 1210):
                senka_pod(F, M, 1536 + (px - 790) * .72, y, 110, 16, .5)
            stavi(F, GV, M, 1536, y, .72, (790, 812))
            magla(F, t, (54, 46, 60), .85, (40, -8), 1.1, 1.6, 470, 820)
            j = 0 if q < .55 else 1 if q < 1.25 else 2                           # ljudi u prvom planu padaju na kolena
            for x0, kad in ((1010, (.55, 1.25)), (2210, (.80, 1.50))):           # gomila pada na kolena i otkriva bandu
                j = sum(q > a for a in kad)
                stavi(F, crn[j], M, x0, (2330, 2260, 2230)[j], 1.55, (768, 850))
            if i == round(8.0 * FPS):
                S.dog("gomila_pad")
        va.crtaj(F, t, jac=.8)
        F = sjaj(F, 168, .40)
        F = potres(F, 1.0 + 3.0 * min(v, 1.2), S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.0, 1.10))
        if i == round(.62 * FPS):
            S.dog("megafon_dize")
        if i == round((A - .35) * FPS):
            S.dog("mikrofonija")


# ---------- 01:14 ljudi ležu na pod ----------
LEZE = [  # granice levo|sredina i sredina|desno za svaki crtež
    ([(455, -20), (455, 900)], [(868, -20), (862, 250), (842, 330), (852, 900)]),
    ([(425, -20), (425, 900)], [(985, -20), (985, 470), (880, 485), (860, 900)]),
    ([(497, -20), (497, 900)], [(1090, -20), (1090, 380), (960, 402), (915, 520), (915, 900)]),
    ([(600, -20), (600, 520), (480, 534), (480, 900)], [(1132, -20), (1132, 520), (850, 532), (835, 900)]),
]


def leze_delovi(svetlo_=None):
    cs = list_("gomila_leze", 2, 2)
    cs = [svetlo_(c) for c in cs] if svetlo_ else cs
    out = []
    for c, (a, b) in zip(cs, LEZE):
        out.append([isecak(c, [(-60, -20)] + a + [(-60, 900)]), isecak(c, a + b[::-1]), isecak(c, b + [(1640, 900), (1640, -20)])])
    return out


REZ = [  # iste grupe, ali podeljene po obrisima ljudi (dok menjaju poze svaka u svoje vreme)
    ([(453, -20), (453, 166), (447, 185), (444, 205), (441, 228), (436, 240), (435, 252), (430, 272), (425, 295), (423, 308), (426, 322), (433, 338), (441, 348), (452, 353), (463, 352),
      (470, 385), (476, 415), (479, 425), (480, 445), (479, 465), (470, 480), (464, 500), (463, 690), (450, 702), (445, 900)],
     [(900, -20), (900, 150), (906, 158), (906, 168), (911, 174), (898, 184), (904, 192), (897, 204), (902, 214), (914, 224), (916, 246), (901, 261), (890, 275), (880, 294), (874, 308),
      (864, 313), (855, 322), (853, 336), (855, 345), (845, 358), (839, 372), (840, 390), (848, 406), (862, 416), (878, 415), (896, 405), (906, 400), (902, 420), (897, 440), (896, 458),
      (900, 472), (898, 484), (884, 520), (870, 553), (860, 582), (853, 600), (859, 624), (872, 660), (881, 690), (878, 702), (862, 716), (855, 730), (850, 760), (850, 900)]),
    ([(440, -20), (440, 314), (428, 330), (423, 345), (419, 370), (418, 398), (415, 425), (411, 452), (408, 472), (406, 486), (409, 505), (414, 532), (418, 556), (420, 575), (425, 588),
      (427, 610), (425, 900)],
     [(985, -20), (985, 384), (968, 392), (953, 404), (942, 418), (935, 436), (932, 456), (934, 464), (916, 473), (905, 485), (897, 505), (893, 530), (892, 560), (892, 600), (889, 640),
      (887, 665), (888, 700), (889, 722), (893, 736), (880, 752), (866, 768), (858, 782), (855, 900)]),
    ([(500, -20), (500, 415), (497, 450), (497, 900)],
     [(1090, -20), (1090, 364), (1060, 367), (1038, 371), (1018, 377), (1000, 388), (984, 401), (972, 415), (960, 430), (947, 446), (941, 460), (939, 480), (937, 505), (936, 540), (934, 600),
      (936, 640), (938, 690), (930, 720), (918, 745), (915, 900)]),
    ([(632, -20), (632, 330), (622, 352), (612, 368), (603, 384), (598, 405), (592, 425), (585, 445), (581, 458), (584, 475), (588, 500), (587, 520), (583, 537), (588, 548), (580, 560),
      (520, 575), (485, 600), (480, 900)],
     [(1137, -20), (1137, 470), (1110, 512), (1088, 522), (1074, 522), (1060, 517), (1048, 517), (1036, 525), (1024, 534), (1010, 541), (995, 549), (975, 560), (940, 580), (900, 590),
      (870, 590), (868, 640), (845, 690), (835, 720), (832, 760), (832, 900)]),
]
ZAKLON = {  # (crtež, grupa): šta se docrta ispod tuđeg rukava — mnogougao, mesto uzorka boje, spoljna linija kaputa
    (0, 0): ([(436, 165), (452, 170), (460, 195), (466, 235), (469, 280), (468, 320), (464, 358), (430, 365), (412, 330), (416, 280), (428, 225)], (420, 400),
             [(451, 168), (460, 195), (466, 235), (469, 280), (468, 320), (464, 354)]),
    (0, 1): ([(880, 160), (902, 160), (912, 200), (918, 250), (921, 310), (922, 370), (918, 430), (908, 480), (895, 520), (878, 534), (845, 530), (826, 420), (826, 370), (840, 320), (862, 280)],
             (850, 460), [(893, 152), (903, 172), (912, 205), (918, 250), (921, 310), (922, 370), (918, 430), (908, 480), (895, 520), (876, 533)]),
    (1, 0): ([(420, 312), (438, 315), (446, 350), (450, 400), (449, 460), (444, 520), (434, 575), (424, 600), (396, 592), (392, 480), (400, 400), (404, 340)], (395, 430),
             [(436, 312), (446, 350), (450, 400), (449, 460), (444, 520), (434, 575), (422, 602)]),
    (1, 1): ([(925, 400), (950, 396), (958, 440), (956, 500), (946, 550), (930, 585), (900, 600), (868, 590), (862, 530), (882, 470), (905, 430)], (876, 520),
             [(950, 396), (958, 440), (956, 500), (946, 550), (930, 585), (898, 600)]),
    (2, 1): ([(1010, 360), (1036, 345), (1042, 380), (1040, 430), (1030, 475), (960, 480), (930, 470), (940, 430), (965, 395), (990, 375)], (945, 400),
             [(1035, 342), (1042, 380), (1040, 430), (1030, 474), (980, 480)]),
    (3, 0): ([(598, 352), (612, 360), (618, 400), (612, 440), (598, 470), (586, 492), (566, 480), (572, 420), (588, 380)], (556, 350),
             [(613, 360), (618, 400), (612, 440), (598, 470), (586, 492)]),
}


def grupe(svetlo_):
    """Četiri crteža × tri grupe, svaka cela (i deo koji je zaklonjen), pa smeju da legnu svaka u svoje vreme."""
    if "grupe" not in _banda:
        izl = []
        for j, (c, rez) in enumerate(zip(list_("gomila_leze", 2, 2), REZ)):
            red = []
            for g, (unutra, sa_linijom) in enumerate(podeli(c, rez)):
                dop = ZAKLON.get((j, g))
                m = unutra if dop else sa_linijom
                m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .8)[..., None]
                p = Cel(u8(c.a * m + .5), c.ox, c.oy, c.k0)
                red.append(docrtaj(p, *dop) if dop else p)
            izl.append(red)
        _banda["grupe"] = izl
    return [[svetlo_(p) for p in r] for r in _banda["grupe"]]


@scena("a19", 4.0)
def lezu(S):
    L = grupe(lambda x: tama(x, 1.0, (.54, .42, .40), .85, dole=.9))
    LD = [[ogledalo(x, 768) for x in r] for r in grupe(lambda x: tama(x, 1.0, (.36, .28, .27), .75, strana=-1))]
    G, _ = banda()
    GB = osvetli(G[1], (.72, .62, .62), sat=.6, rub=[((40, 52, 230), (5, 4), .9), ((40, 52, 230), (-5, 4), .6)])
    dno = (850, 840, 800, 810)
    pr = [(.35, .92, 1.62), (.60, 1.25, 2.12), (.28, 1.04, 1.85)]                   # svaka grupa ima svoj ritam
    pd = [(.45, 1.1, 2.0), (.30, .85, 1.5), (.7, 1.4, 2.5)]
    for i, t, u in S:
        kam = Kam(1536 + 60 * ease(u), 1130 + 40 * ease(u), 2250 - 260 * ease(u), rot=.6 - 1.2 * u)
        M = kam.m()
        F = mrak(M, t, blur=1.5, gain=1.3, vatra=1.3)
        sij = max(np.sin(t * 5.4), 0) ** 1.5
        p = M @ np.array([1536, 850, 1])
        svetlo(F, krug(p[0], p[1], 900, 1.8), (44, 36, 180), .26 + .2 * sij)
        k = int(t * FPS / 6)
        senka_pod(F, M, 1536, 1090, 330, 12, .5)
        stavi(F, GB, M, 1536, 1092, .40, (790, 812))
        magla(F, t, (52, 44, 58), .60, (40, -8), 1.2, 1.6, 300, 620)
        for grp, vr, x, y, s, zr in ((LD, pd, 2130, 1310, .80, 1), (L, pr, 1180, 1620, 1.12, 0)):
            for g in range(3):
                j = sum(t > a for a in vr[g])
                if zr:
                    jx = j
                bx = (240, 660, 1190)[g] if not zr else (1536 - 240, 1536 - 660, 1536 - 1190)[g]
                senka_pod(F, M, x + (bx - 768) * s, y - 20 * s, 300 * s, 46 * s, .5)
            for g in (range(3)):
                j = sum(t > a for a in vr[g])
                dy = 0
                if j == 3 and t - vr[g][2] < .09:
                    dy = -14
                stavi(F, grp[j][g], M, x, y + dy, s, (768, dno[j]))
                if not zr and any(abs(t - a) < .5 / FPS for a in vr[g]):
                    S.dog("telo", .5)
        magla(F, t + 5, (50, 42, 54), .40, (-44, -8), 1.0, 1.6, 640, 1080)
        F = sjaj(F, 168, .38)
        F = potres(F, 1.4, S.r)
        S.add(boje(F, (1.05, 1.0, 1.0), 1.0, 1.10))


# ---------- 01:18 majka obara decu ----------
LEZI1 = [[(480, 800), (482, 735), (540, 690), (575, 640), (598, 598), (620, 565), (650, 541), (690, 528), (730, 527), (765, 540), (795, 560), (815, 572), (850, 575), (866, 600), (866, 655), (845, 690), (832, 720), (834, 790), (700, 815)],
         [(832, 790), (834, 748), (868, 705), (900, 672), (925, 630), (945, 596), (975, 566), (1005, 546), (1022, 540), (1030, 512), (1080, 512), (1092, 536), (1110, 530), (1150, 520), (1185, 540), (1198, 600), (1212, 640), (1212, 665), (1195, 700), (1174, 728), (1172, 800), (1100, 815), (835, 812)],
         [(1174, 800), (1175, 748), (1198, 716), (1232, 688), (1248, 650), (1258, 612), (1285, 572), (1315, 550), (1332, 540), (1345, 512), (1358, 492), (1375, 480), (1400, 490), (1404, 540), (1425, 540), (1440, 500), (1455, 480), (1482, 480), (1500, 520), (1498, 560), (1485, 600), (1500, 640), (1496, 830), (1174, 830)]]


def lezeci(F, M, t, L, polozaji, blur=4.0):
    """Ljudi koji već leže u pozadini (van fokusa), svako svoj crtež."""
    if "lezi" not in _banda:
        _banda["lezi"] = [tama(isecak(list_("gomila_leze", 2, 2)[3], p), .8, (.40, .32, .30), .75) for p in LEZI1]
    for g, x, y, s in polozaji:
        senka_pod(F, M, x, y - 6, 200 * s, 26 * s, .5)
        stavi(F, _banda["lezi"][g], M, x, y, s, ((662, 1020, 1335)[g], 805), blur=blur)
    return F


@scena("a20", 4.0)
def obara(S):
    c = list_("majka_obara", 2, 2)
    zat = zatvori(c[2], 821, 525, 29, 21, [(803, 528), (813, 525), (828, 525), (841, 528)], uz=(-14, -30), deb=2.6)
    C = [osvetli(x, (.70, .59, .56), sat=.88, rub=[(CRV, (5, 4), .85), (HLAD, (-5, 3), .38)], dole=.86) for x in (*c, zat)]
    L = leze_delovi(lambda x: tama(x, .8, (.34, .27, .26), .7))
    G, _ = banda()
    GB = osvetli(G[1], (.72, .62, .62), sat=.6, rub=[((40, 52, 230), (5, 4), .9), ((40, 52, 230), (-5, 4), .6)])
    A = 1.92
    for i, t, u in S:
        pad = 0 if t < .62 else 1 if t < 1.0 else 2
        k = ease(lin(t, .5, 1.05))
        w = max(1 - (t - 1.0) / .4, 0) if t >= 1.0 else 0
        kam = Kam(1536 + 8 * np.sin(t * 4), 930 + 150 * k - 14 * ease(lin(t, 1.2, 4)), 2150 - 190 * ease(lin(t, 1.1, 4)), rot=(1 - k) * 1.5 * np.sin(t * 9))
        M = kam.m()
        F = mrak(M, t, blur=5, gain=1.35, vatra=1.3)
        senka_pod(F, M, 1300, 1075, 220, 9, .5)
        stavi(F, GB, M, 1300, 1080, .36, (790, 812), blur=2)
        lezeci(F, M, t, L, ((0, 760, 1150, .62), (2, 1060, 1105, .45), (1, 2060, 1165, .66), (2, 2440, 1230, .80)))
        magla(F, t, (54, 46, 60), .55, (42, -8), 1.2, 1.6, 200, 640)
        s = 1.25 * (1 + .045 * ease(lin(t, 1.1, 4.0)))
        j = int(t * FPS / 2)
        dx, dy = 0, 0
        if pad == 0:
            dx, dy = (0, 3, 0, -3)[j % 4], (0, 2, 4, 2)[j % 4]
        elif pad == 1:
            dy = (0, 34, 76, 126, 180)[min(int((t - .62) * FPS / 2), 4)]
        if pad == 2:
            v = usta3("majka1", t - A, (.28, .9))
            q = 2 if v or t < A - .25 else 4
            if t > 3.42:
                q = 3
            dy = (16, -6, 0)[min(int((t - 1.0) * FPS / 2), 2)]
        else:
            q = pad
        B = np.array([[s, 0, W / 2 - 768 * s + dx], [0, s, H - 864 * s + dy + (0 if pad < 2 else -46)]], np.float64)
        if pad == 2:
            for px, rx in ((330, 260), (560, 300), (840, 260), (1040, 300), (1260, 220)):
                senka_pod(F, B, px, 800, rx, 24, .5)
        cc = C[q]
        stavi(F, cc, B, cc.ox, cc.oy)
        if w:                                                                    # prašina kad padnu
            for sm in (-1, 1):
                x = W / 2 + sm * (420 + 900 * (1 - w ** 2))
                svetlo(F, np.clip(krug(x, H - 90, 420, 1.4) - .0, 0, 1) * (_dimc(t) * .8 + .2), (70, 62, 70), .8 * w)
        F = sjaj(F, 168, .38)
        F = potres(F, 1.6 + 5 * (pad < 2) + 16 * w, S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.03, 1.08))
        if i == round(1.0 * FPS):
            S.dog("telo", 1)


def _dimc(t):
    return cv2.resize(dim(t, (90, -40), .7, 1.6), (W // 4, H // 4), interpolation=cv2.INTER_AREA)


def era_na_podu():
    """Erā na podu sa majčinom rukom na glavi; rukav je na listu presečen, pa se ovde produžava van kadra."""
    L = [Cel(x.a, x.ox, x.oy, x.k0) for x in list_("era_pod", 3, 2)]
    return poravnaj([produzi_desno(x, 20, 150, 250) for x in L], (330, 700, 650, 800))


# ---------- 01:22 majka i Erā iz blizine ----------
def zatvorena_majka(c):
    c = zatvori(c, 603, 690, 30, 24, None, uz=(34, -34))
    return zatvori(c, 560, 698, 70, 28, [(516, 692), (540, 700), (575, 701), (606, 691)], uz=(-20, -42), deb=4.2)


@scena("a21", 4.5)
def ruka_na_glavi(S):
    c = list_("majka_sestra", 3, 2)[0]
    zat = zatvorena_majka(c)
    osv = dict(boja=(.74, .62, .59), sat=.9, rub=[(CRV, (7, 4), .95), (HLAD, (-6, 3), .42)], dole=.82)
    MA = [osvetli(x, **osv) for x in (zat, c)]
    E = [None if x is None else osvetli(x, **osv) for x in era_na_podu()]
    L = leze_delovi(lambda x: tama(x, .8, (.34, .27, .26), .7))
    A, R = .32, 2.25
    for i, t, u in S:
        sij = max(np.sin((t + 1.2) * 5.4), 0) ** 1.5
        if t < R:
            kam = Kam(1700, 900, 1250 - 60 * u)
            F = mrak(kam.m(), t + 4, blur=16, gain=1.5, vatra=1.4)
            s = 1.36 + .05 * t / R
            v = usta3("majka2", t - A, (.25, .9))
            q = 1 if v else 0
            j = int(t * FPS / 3) % 4
            B = np.array([[s, 0, W / 2 - 545 * s + (0, 2, 0, -2)[j]], [0, s, H - 862 * s + 10 + (3 if v == 2 else 0)]], np.float64)
            x = MA[q]
            stavi(F, x, B, x.ox, x.oy)
        else:
            q = t - R
            kam = Kam(1536, 1035, 1500 - 70 * ease(q / 2.25))
            M = kam.m()
            F = mrak(M, t + 4, blur=9, gain=1.45, vatra=1.4)
            lezeci(F, M, t, L, ((2, 1010, 1190, .72), (0, 1240, 1120, .42), (1, 2060, 1185, .70)), 5)
            s = 1.30 + .07 * ease(q / 2.25)
            j = 0 if q < .55 else 2                                              # ruka mu pritisne glavu, zatvori oči
            dy = (0, 10, 5)[min(int(max(q - .55, 0) * FPS / 2), 2)] if q >= .55 else 0
            dy += (0, 1.5, 0, -1.5)[int(t * FPS / 3) % 4]
            B = np.array([[s, 0, W / 2 - 505 * s], [0, s, H - 800 * s - 78 + dy]], np.float64)
            senka_pod(F, B, 500, 806, 620, 34, .75)
            x = E[j]
            stavi(F, odraz(x, 802, .22, 130, 6), B, x.ox, 802)
            stavi(F, x, B, x.ox, x.oy)
            if i == round((R + .55) * FPS):
                S.dog("stisak")
        svetlo(F, krug(W * .06, H * .3, 900, 1.6), CRV, .16 * sij)
        F = sjaj(F, 176, .32)
        F = potres(F, 1.7, S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.03, 1.08))


# ---------- 01:26,5 sestra vrišti ----------
class Suze:
    """Nacrtane suze koje klize niz obraz: (x, y početka, y kraja, trenutak, trajanje) u koordinatama crteža."""

    def __init__(self, L, vel=6.5):
        self.L, self.vel = L, vel

    def crtaj(self, F, B, t, boja=(236, 222, 206)):
        s = float(np.hypot(B[0, 0], B[1, 0]))
        for x, y0, y1, t0, d, *k in self.L:
            k = k[0] if k else 0
            q = na(t - t0, 2) / d
            if q <= 0 or q >= 1.25:
                continue
            f = min(q, 1) ** 1.5
            y = y0 + (y1 - y0) * f
            p = B @ np.array([x + k * f * f + 2 * np.sin(f * 4), y, 1])
            v = self.vel * s * (1 - .5 * max(q - 1, 0) * 4)
            pts = np.array([(0, -2.1), (.55, -.7), (.95, .15), (.72, .85), (0, 1.12), (-.72, .85), (-.95, .15), (-.55, -.7)]) * v + p[:2]
            Z = np.zeros((H, W), np.uint8)
            cv2.fillPoly(Z, [np.round(pts * 8).astype(np.int32)], 235, cv2.LINE_AA, 3)
            a = Z.astype(np.float32)[..., None] / 255 * .75
            F *= 1 - a
            F += a * np.array(boja, np.float32)
            cv2.polylines(F, [np.round(pts * 8).astype(np.int32)], True, (70, 56, 60), max(int(.16 * v), 1), cv2.LINE_AA, 3)
            cv2.circle(F, (int(p[0] - .3 * v), int(p[1])), max(int(.22 * v), 1), (255, 255, 255), -1, cv2.LINE_AA)
        return F


@scena("a22", 4.5)
def vrisak(S):
    c = poravnaj([Cel(x.a, x.ox, x.oy, x.k0) for x in list_("majka_sestra", 3, 2)[3:]], (380, 700, 660, 850))
    osv = dict(boja=(.76, .64, .60), sat=.92, rub=[(CRV, (7, 4), .95), (HLAD, (-6, 3), .42)], dole=.82)
    C = [osvetli(x, **osv) for x in c]
    G, _ = banda()
    crn = silueta(isecak(G[1], [(440, 100), (660, 100), (660, 900), (440, 900)]), (9, 6, 7))
    su = Suze([(352, 440, 632, 2.5, 1.0, 40), (657, 440, 636, 3.05, 1.0, -36), (354, 440, 632, 3.7, .8, 40)])
    for i, t, u in S:
        kam = Kam(1450, 960, 1300 - 90 * u)
        F = mrak(kam.m(), t + 8, blur=14, gain=1.5, vatra=1.4)
        s = 1.42 - .10 * iz(lin(t, 0, .35)) + .09 * ease(lin(t, 2.2, 4.5))
        if t < 1.95:
            q = 0 if (i // 3) % 5 != 4 else 1
        elif t < 2.45:
            q = 1
        else:
            q = 2
        jj = int(t * FPS / 2)
        a = 5 if t < 1.95 else 1.5
        B = np.array([[s, 0, W / 2 - 505 * s + (0, a, 0, -a)[jj % 4]], [0, s, H - 860 * s + 12 + (0, -a * .6)[jj % 2]]], np.float64)
        stavi(F, C[q], B, C[q].ox, C[q].oy)
        su.crtaj(F, B, t)
        # senka nekoga ko prolazi iznad njih
        w = lin(t, 2.3, 4.0)
        if 0 < w < 1:
            x = -500 + 2900 * w
            m = np.clip(1.2 - np.abs(_dx4() - x) / 420, 0, 1)
            F *= 1 - .72 * cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
            stavi(F, crn, np.array([[1, 0, 0], [0, 1, 0]], float), x + 180, H + 260 + (0, -10)[int(t * FPS / 6) % 2], 2.9, (550, 800), blur=15)
            if int(t * FPS) % 12 == 0:
                S.dog("cizma", .6)
        F = sjaj(F, 176, .32)
        F = potres(F, 6.5 * (t < 1.95) + 1.2, S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.03, 1.08))
        if i == 3:
            S.dog("vrisak")


def _dx4():
    return np.repeat(np.arange(W // 4, dtype=np.float32)[None] * 4, H // 4, 0)


# ---------- 01:31 majka podiže pogled ----------
@scena("a23", 4.0)
def pogled(S):
    c = list_("majka_sestra", 3, 2)
    osv = dict(boja=(.74, .62, .59), sat=.9, rub=[(CRV, (7, 4), .95), (HLAD, (-6, 3), .42)], dole=.82)
    C = [osvetli(x, **osv) for x in (zatvorena_majka(c[0]), c[1], c[2])]
    G, _ = banda()
    crn = [silueta(isecak(x, [(440, 100), (660, 100), (660, 900), (440, 900)]), (9, 6, 7)) for x in G]
    su = Suze([(538, 470, 668, 2.35, 1.2, -46)])
    I = np.array([[1, 0, 0], [0, 1, 0]], float)
    for i, t, u in S:
        q = 0 if t < .38 else 1 if t < 2.0 else 2
        kam = Kam(1650 - 260 * ease(lin(t, 1.8, 2.3)), 930, 1350 - 80 * u)
        F = mrak(kam.m(), t + 12, blur=14, gain=1.5, vatra=1.4)
        s = 1.32 + .06 * u
        j = int(t * FPS / 3) % 4
        B = np.array([[s, 0, W / 2 - (545, 520, 505)[q] * s + (0, 1.5, 0, -1.5)[j]], [0, s, H - 862 * s + 12]], np.float64)
        stavi(F, C[q], B, C[q].ox, C[q].oy)
        if q == 2:
            su.crtaj(F, B, t)
        for t0, x0, vx in ((.55, 2500, -1350), (2.55, -700, 1250)):              # čizme i kaputi prolaze između njih i nas
            w = t - t0
            if w > 0:
                k = int(w * FPS / 5)
                stavi(F, crn[k % 4], I, x0 + vx * w, H + 420 + (0, -14)[k % 2], 3.3, (550, 800), blur=15)
                if int(w * FPS) % 10 == 0 and w < 1.8:
                    S.dog("cizma", .8)
        F = sjaj(F, 176, .32)
        F = potres(F, 1.5, S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.03, 1.08))


# ---------- 01:35 Erā u šoku ----------
@scena("a24", 5.0)
def sok(S):
    E = [osvetli(x, (.80, .68, .64), sat=.9, rub=[(CRV, (7, 4), .95), (HLAD, (-6, 3), .42)], dole=.78)
         for x in era_na_podu()]
    L = leze_delovi(lambda x: tama(x, .8, (.34, .27, .26), .7))
    for i, t, u in S:
        k = ease(u)
        kam = Kam(1536, 1035, 1500 - 260 * k)
        M = kam.m()
        F = mrak(M, t + 16, blur=9, gain=1.45, vatra=1.4)
        lezeci(F, M, t, L, ((2, 1010, 1190, .72), (0, 1240, 1120, .42), (1, 2060, 1185, .70)), 5)
        q = 2 if t < .5 else 0 if t < 2.3 else 1 if t < 2.55 else 0 if t < 3.4 else 1
        s = 1.36 + .36 * k
        B = np.array([[s, 0, W / 2 - 505 * s], [0, s, H - 800 * s - 78 + 150 * k]], np.float64)
        senka_pod(F, B, 500, 806, 620, 34, .75)
        x = E[q]
        stavi(F, odraz(x, 802, .22, 130, 6), B, x.ox, 802)
        stavi(F, x, B, x.ox, x.oy)
        # zvuk se gubi: svet se udvaja i gubi boju, slika diše sa otkucajem srca
        g = ease(lin(t, .6, 2.4))
        o = 26 * g * (1 + .5 * np.sin(t * 2.3))
        F = F * (1 - .32 * g) + pomeri(F, o) * .16 * g + pomeri(F, -o) * .16 * g
        p = abs(np.sin(t * np.pi * 1.15)) ** 10
        F *= (1 - .72 * g * np.clip(np.hypot((XX - W / 2) / (W * .58), (YY - H * .52) / (H * .66)) - .42, 0, 1) * (1 + .35 * p))[..., None]
        F = sjaj(F, 176, .32)
        S.add(boje(F, (1.05, 1.0, .99), 1.03 - .38 * g, 1.06))
        if i % 21 == 0 and t > .5:
            S.dog("srce", .6 + .4 * g)


# ---------- 01:40 pogled sa poda ----------
def pod_sa_zecom():
    """Pogled sa poda: isti zec, sa mašnom oko vrata."""
    if "pod" not in _banda:
        _banda["pod"] = vezi(podloga("st_pod"), (627, 942), 1.49, 27, osa=(385, 360), okreni=True, boja=(.78, .56, .66), senka=.45)
    return _banda["pod"]


@scena("a25", 4.0)
def sa_poda(S):
    st = pod_sa_zecom()
    tr = (0.0, 1.22, 2.42)                                                       # trepne; posle svakog treptaja čizme su bliže
    kd = ((1500, 900, 2900, -1.5), (1640, 720, 2150, 1.0), (1760, 520, 1480, -1.0))
    for i, t, u in S:
        f = 2 if t >= tr[2] else 1 if t >= tr[1] else 0
        q = t - tr[f]
        cx, cy, sir, rot = kd[f]
        kam = Kam(cx + 12 * np.sin(t * 2.1), cy + 7 * np.sin(t * 2.9), sir * (1 - .04 * q), rot=rot + .7 * np.sin(t * 1.4))
        M = kam.m()
        F = pozadina(st, M)
        sij = max(np.sin(t * 5.4), 0) ** 1.5
        for x, y, r in ((840, 90, 420), (1060, 140, 320), (2700, 110, 420), (2720, 1110, 300), (2560, 850, 300)):
            sija(F, M, x, y, r, (52, 40, 230), .10 + .34 * sij)
        magla(F, t, (62, 52, 62), .40, (30, -6), 1.2, 1.5, H * .05, H * .4)
        F = mek(F, 7 * max(1 - q / .45, 0) + .01) if q < .45 else F              # pogled se izoštrava posle treptaja
        o = 18 * (1 + .6 * np.sin(t * 2.6))
        F = F * .72 + pomeri(F, o) * .14 + pomeri(F, -o) * .14
        # kapci
        z = 0.0
        for a in (*tr, 4.0):
            d = t - a
            z = max(z, 1 - lin(d, 0, .26) if d >= 0 else lin(d, -.13, 0))
        z = max(z, .06)
        h = H * .5 * z * 1.25
        xx = (XX[0] - W / 2) / (W / 2)
        g = h + 130 * (xx ** 2) * (.4 + z)
        m = np.clip((YY - g[None]) / 34, 0, 1) * np.clip((H - g[None] - YY) / 34, 0, 1)
        F *= m[..., None]
        F = sjaj(F, 172, .36)
        S.add(boje(F, (1.05, 1.0, 1.0), .72, 1.06))
        if i % 21 == 5:
            S.dog("srce", 1)
        if i == round(1.75 * FPS):
            S.dog("udarac_tup")
        if i == round(2.95 * FPS):
            S.dog("repetiranje")
        if any(abs(t - a) < .5 / FPS for a in tr):
            S.dog("treptaj", .5)


# ---------- 01:44 prvi glitch: porodica cela, ali neko stoji iza sestre ----------
@scena("a26", 7.0)
def zelja(S):
    c = list_("porodica_spreda", 2, 2)
    osv = dict(boja=(.93, 1.0, 1.06), rub=[((130, 215, 255), (5, 4), .5), ((130, 215, 255), (-5, 4), .5)])
    P = svi(c, **osv)
    ref = svi(c, (.55, .30, .42), sat=.25, rub=[((40, 40, 240), (6, 4), 1.0), ((40, 40, 240), (-6, 4), 1.0)])
    G, oci = banda()
    vodj = [(655, -40), (915, -40), (915, 900), (655, 900)]
    V = osvetli(isecak(G[1], vodj), (1.0, .85, .85), sat=.6, rub=[((60, 110, 240), (4, 3), .6), ((60, 110, 240), (-4, 3), .6)])
    VO = isecak(oci[1], vodj)
    bg = podloga("bg_topli")
    pod_, st = mutna("bg_topli", 5), pod_sa_zecom()
    crv = Cel(u8(boje(cv2.GaussianBlur(cv2.resize(bg.a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), (0, 0), 2.5).astype(np.float32), (.20, .16, .75), .5)), 0, 0, 2.0)
    pr = Prah(60, 21)
    X, Y, s = 1560, 1520, 1.08
    # korak u mestu: prvo miran osmeh, pa pogled, pa deca potrče
    red = ((.0, 1), (1.55, 0), (2.7, 2), (3.75, 3))
    upad = ((2.35, 2.50, 1536, 1130, .46), (3.38, 3.58, 1560, 1240, .68), (4.45, 9.0, 1330, 1480, 1.06))  # svaki put bliže
    TK = 5.05
    prosli = None
    for i, t, u in S:
        q = [k for a, k in red if t >= a][-1]
        kam = Kam(1536 + 40 * u, 1040 - 20 * u, 2250 - 330 * ease(u), rot=.4 * np.sin(t))
        M = kam.m()
        lose = t >= TK
        F = pozadina2(crv if lose else pod_, M)
        if not lose:
            treperi(F, "bg_topli", M, t, 40)
            pr.crtaj(F, t, jac=.7)
            p = M @ np.array([1536, 500, 1])
            svetlo(F, krug(p[0], p[1], 1100, 1.8), (120, 190, 235), .30)
        for a, b, x, y, sv in upad:
            if a <= t < b:
                senka_pod(F, M, x, y, 130 * sv, 18 * sv, .5)
                bl = 5 if y < 1300 else 1.5
                stavi(F, V, M, x, y, sv, (790, 812), blur=bl)
                stavi(F, VO, M, x, y, sv, (790, 812), alfa=.8, blur=6, nacin="dodaj")
                if abs(t - a) < .5 / FPS:
                    S.dog("zec_iza", .5 + .5 * (y > 1300))
        kq = P[q]
        for px, rx in (((560, 120), (740, 80), (960, 80), (1170, 120)) if q != 3 else ((230, 90), (520, 90), (900, 110), (1130, 110))):
            senka_pod(F, M, X + (px - 768) * s, Y, rx * s, 18 * s, .32)
        dy = (0, -5, -8, -5)[int(t * FPS / 4) % 4] if q == 3 and not lose else 0
        stavi(F, ref[q] if lose else kq, M, X, Y + dy, s, (768, 836))
        if not lose:                                                             # preosvetljeno, kao sećanje
            F = F * .93 + 20
            svetlo(F, np.clip(np.hypot((_dx4() - W / 2) / (W * .62), (_dy4() - H / 2) / (H * .62)) - .45, 0, 1), (190, 228, 250), .55)
        F = sjaj(F, 158, .55)
        F = boje(F, (1.0, 1.0, 1.02), 1.02, 1.0)
        # prelaz iz sveta u želju i nazad: raspad kadra
        g = 0.0
        if t < .55:
            g = 1 - t / .55
        for a, b, *_ in upad[:2]:
            if a - .05 <= t < b + .05:
                g = max(g, .55)
        if TK - .12 < t < TK + .25:
            g = 1.0
        elif lose:
            g = .35 + .65 * lin(t, 6.0, 6.8)
        if g > 0:
            A = u8(F * VIN)
            Mb = Kam(1760, 520, 1480).m()
            B_ = u8(boje(pozadina(st, Mb), (.8, .7, 1.2), .7))
            A = glic(A, B_, g, S.r)
            F = vhs(A, t, S.r, .5 + .8 * g)
            if g > .5 and i % 3 == 0:
                S.dog("glic", g)
            if lose and t > 6.3:
                F *= 1 - lin(t, 6.55, 6.95)
        S.add(F, vin=g == 0)
        if i == 0:
            S.dog("glic_ulaz")
        if i == round(TK * FPS):
            S.dog("glic_crveno")


def _dy4():
    return np.repeat(np.arange(H // 4, dtype=np.float32)[:, None] * 4, W // 4, 1)


# ---------- 01:51 oko ----------
_oko = {}


def oko_slika(r0):
    """Naslikano oko sa manjom ili većom zenicom: šara dužice se širi ka centru, sve ostalo je isto. Vraća isečak dužice."""
    k = int(r0)
    if k not in _oko:
        a = podloga("st_oko").a
        X, Y, R, P = 1535, 870, 352, 153
        z = a[Y - R - 4:Y + R + 5, X - R - 4:X + R + 5]
        n = z.shape[0]
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        dx, dy = xx - R - 4, yy - R - 4
        r = np.hypot(dx, dy)
        q = np.clip((r - r0) / (R - r0), 0, 1)
        rs = P + 6 + q * (R - P - 6)
        f = rs / np.maximum(r, 1)
        b = cv2.remap(z, dx * f + R + 4, dy * f + R + 4, cv2.INTER_LINEAR).astype(np.float32)
        m = np.clip(r0 - r + .5, 0, 1)[..., None]
        b = b * (1 - m) + np.array((9, 7, 8), np.float32) * m
        al = np.clip(R - 3 - r + .5, 0, 1)[..., None]
        _oko[k] = Cel(u8(np.concatenate([b * al, al * 255], -1)), X - R - 4, Y - R - 4)
    return _oko[k]


@scena("a27", 4.0)
def oko(S):
    st = podloga("st_oko")
    v = list_("vodja_megafon", 3, 2)[0]
    a = v.a.copy()
    m = (a[..., :3].min(-1) > 120) & (np.arange(a.shape[0])[:, None] * v.k0 + v.oy < 330)
    a[~m] = 0
    maska = Cel(a, v.ox, v.oy, v.k0)                                            # samo oči i zubi maske
    su = Suze([(1795, 1400, 1760, 1.9, 1.3)], vel=34)
    TR = 2.55                                                                    # zenica se naglo skupi
    for i, t, u in S:
        k = ease(u)
        kam = Kam(1536 + 6 * np.sin(t * 9), 868 + 5 * np.sin(t * 7), 2750 - 850 * k, rot=-1.5 * k)
        M = kam.m()
        F = pozadina(st, M)
        sij = max(np.sin(t * 5.4), 0) ** 1.5
        r0 = 168 + 6 * np.sin(na(t, 2) * 6)
        if t > TR:
            r0 = (150, 118, 86, 70, 76, 72)[min(int((t - TR) * FPS / 2), 5)] + 2 * np.sin(na(t, 2) * 40)
        c = oko_slika(round(r0 / 2) * 2)
        stavi(F, c, M, c.ox, c.oy)
        z = .30 + .52 * ease(lin(t, .3, TR)) + (.0 if t < TR else .02)          # odraz maske raste u zenici
        if t > TR:
            z = min(z, .62)
        vid = lin(t, .3, 1.1)
        stavi(F, maska, M, 1535, 872, z * r0 / 84, (507, 262), alfa=.86 * vid)
        sija(F, M, 2350, 700, 900, (40, 34, 225), .10 + .26 * sij)
        su.crtaj(F, M, t)
        F = sjaj(F, 172, .30)
        F = boje(F, (1.03, 1.0, 1.0), .95, 1.08)
        g = 0
        if t < .2:
            g = .8 * (1 - t / .2)
        elif TR <= t < TR + .25:
            g = .85
        elif t > 3.55:
            g = .35
        if g:                                                                    # prva „greška" se rađa u oku
            A = u8(F * VIN)
            F = glic(A, A[:, ::-1], g * .7, S.r).astype(np.float32)
        S.add(potres(F, 1.5 + (6 if TR <= t < TR + .3 else 0), S.r), vin=g == 0)
        if i % 21 == 2:
            S.dog("srce", 1)
        if i == round(TR * FPS):
            S.dog("zenica")
