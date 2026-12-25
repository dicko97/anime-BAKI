"""Čin I · 01:55–03:12 — čovek kao primer, otac ustaje, majka beži sa decom."""
from motor import *
from s1 import sija, trka
from s2 import CRV, HLAD, tama, tame, mrak, magla, Iskre, blesak, pad_bleska, Krhotine, banda, leze_delovi, lezeci, Suze, _dimc, _dx4, _dy4, _banda, era_na_podu

LIK = dict(boja=(.76, .64, .61), sat=.9, rub=[(CRV, (7, 4), .95), (HLAD, (-6, 3), .42)], dole=.82)
SREDNJI = dict(boja=(.70, .59, .56), sat=.88, rub=[(CRV, (5, 4), .85), (HLAD, (-5, 3), .38)], dole=.86)
CRNI = dict(boja=(1.2, 1.05, 1.03), sat=.75, rub=[((44, 56, 238), (6, 4), 1.0), ((214, 178, 146), (-5, 3), .5)], dole=.8)


def B(s, x, y, X=W / 2, Y=H, dx=0.0, dy=0.0, rot=0.0):
    """Crtež direktno u kadru: tačka (x, y) polja ide na (X, Y) ekrana, uvećano s puta."""
    c, k = np.cos(np.deg2rad(rot)) * s, np.sin(np.deg2rad(rot)) * s
    return np.array([[c, -k, X - c * x + k * y + dx], [k, c, Y - k * x - c * y + dy]], np.float64)


def crtaj(F, c, M, **k):
    return stavi(F, c, M, c.ox, c.oy, **k)


def sirena(t, f=0.0):
    return max(np.sin(t * 5.4 + f), 0) ** 1.5


def udarni(F, n):
    """Crtani „udarni kadar”: na jednu sliku sve postane belo-crveni crtež."""
    g = cv2.cvtColor(u8(F), cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = np.clip((g - 34) * 5, 0, 255)[..., None] / 255
    if n == 0:
        return (1 - g) * np.array((236, 240, 250), np.float32) + g * np.array((30, 22, 150), np.float32)
    return g * np.array((240, 244, 252), np.float32) + (1 - g) * np.array((22, 14, 60), np.float32)


# ---------- 01:55 napadač i čovek ----------
@scena("b01", 5.0)
def udarac(S):
    c = list_("napadac_leze", 2, 2)
    C = [osvetli(x, (.92, .78, .75), sat=.82, rub=[(CRV, (5, 4), .95), (HLAD, (-5, 3), .38)], dole=.84) for x in c]
    G, _ = banda()
    GB = osvetli(isecak(G[2], [(180, -40), (675, -40), (675, 900), (180, 900)]), (.72, .62, .62), sat=.6, rub=[((40, 52, 230), (5, 4), .9)])
    T, R = 1.92, 3.25                                                            # udarac, rez na bliži kadar
    for i, t, u in S:
        w = max(1 - (t - T) / .45, 0) if t >= T else 0
        if t < R:
            kam = Kam(1470, 1015, 1960 - 90 * ease(u * 1.5), rot=-4.0 + 2.2 * iz(lin(t, T, T + .3)))
            F = mrak(kam.m(), t + 20, blur=4, gain=1.4, vatra=1.3)
            lezeci(F, kam.m(), t, None, ((2, 760, 1150, .60), (0, 2140, 1175, .66)), 4)
            stavi(F, GB, kam.m(), 2230, 1120, .50, (450, 790), blur=3)
            magla(F, t, (54, 46, 60), .55, (42, -8), 1.2, 1.6, 260, 760)
            q = 0 if t < T else 1
            s = 1.27 + .05 * ease(t / R)
            M = B(s, 850, 866, dx=0 if q == 0 else 150 * s, dy=6 if q == 0 else (-10, 14, 4)[min(int((t - T) * FPS / 2), 2)])
            senka_pod(F, M, 1060 if q == 0 else 980, 858, 420, 40, .6)
            crtaj(F, C[q], M)
        else:
            q = t - R
            kam = Kam(1700, 1050, 1300 - 60 * q, rot=1.5)
            F = mrak(kam.m(), t + 20, blur=10, gain=1.5, vatra=1.4)
            magla(F, t, (54, 46, 60), .45, (42, -8), 1.2, 1.6, 200, 760)
            j = 2 if t < 4.35 else 3                                             # maska se okrene ka nama
            s = 1.90 + .07 * q
            dr = (0, 2, 0, -2)[int(t * FPS / 2) % 4]                             # čovek drhti (ceo crtež)
            M = B(s, 800 if j == 2 else 800 + 24, 858, dx=dr)
            senka_pod(F, M, 800, 822, 620, 34, .7)
            crtaj(F, C[j], M)
            if i == round(4.15 * FPS):
                S.dog("okidac")
        svetlo(F, krug(W * .1, H * .25, 1000, 1.6), CRV, .20 * sirena(t))
        F = sjaj(F, 172, .36)
        F = potres(F, 1.6 + 26 * w, S.r)
        F = boje(F, (1.04, 1.0, 1.0), 1.0, 1.10)
        n = i - round(T * FPS)
        if n in (0, 1):
            F = udarni(F, n)
        S.add(F, vin=n not in (0, 1))
        if n == 0:
            S.dog("udarac")


# ---------- 02:00 čovek plače ----------
@scena("b02", 3.5)
def moli(S):
    c = list_("napadac_covek", 3, 2)
    zat = zatvori(c[4], 536, 725, 114, 43, [(474, 780), (499, 749), (536, 720), (576, 700), (614, 690)], uz=(70, 72), deb=6.4, ugao=-32.5, tup=3.6)
    osv = dict(boja=(.86, .74, .70), sat=.88, rub=[(CRV, (7, 4), .95), (HLAD, (-6, 3), .5)], dole=.86)
    C = {k: osvetli(x, **osv) for k, x in {3: c[3], 4: c[4], 5: c[5], 0: zat}.items()}
    p = list_("razbojnik", 3, 2)[2]
    cev = osvetli(ogledalo(isecak(p, [(700, 250), (960, 250), (960, 450), (700, 450)]), 820), (.5, .45, .45), rub=[((44, 56, 238), (5, 4), .9)])
    su = Suze([(300, 640, 760, 1.0, 1.1, 30), (590, 548, 700, 2.35, 1.0, 26)], vel=8)
    A = .32
    for i, t, u in S:
        kam = Kam(1200, 1180, 900 - 40 * u, rot=3)
        F = mrak(kam.m(), t + 25, blur=14, gain=1.4, vatra=1.4)
        v = usta3("covek", t - A, (.22, .75))
        if t < 2.05:
            q = 4 if v else (0 if t < A + 1.5 else 3)
        else:
            q = 5
        s = 2.32 + .10 * ease(u)
        d = (0, 3, 0, -3)[int(t * FPS / 2) % 4] * (1 if t < 2.05 else .35)
        M = B(s, 540, 590, Y=H * .56, dx=d, rot=-1.5)
        crtaj(F, C[q], M)
        su.crtaj(F, M, t)
        # cev pištolja uđe u kadar iz gornjeg desnog ugla, van fokusa
        k = iz(lin(t, 1.75, 2.0))
        if k:
            stavi(F, cev, np.array([[1, 0, 0], [0, 1, 0]], float), W + 260 - 420 * k, -190 + 330 * k, 3.0, (714, 312), rot=-38, blur=9)
        if i == round(2.02 * FPS):
            S.dog("okidac")
        svetlo(F, krug(W * .95, H * .1, 1000, 1.6), CRV, .22 * sirena(t))
        F = sjaj(F, 176, .30)
        F = potres(F, 1.4, S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.0, 1.08))


# ---------- 02:03,5 „ćuti dok pričam na mikrofon" ----------
@scena("b03", 9.5)
def mikrofon(S):
    c = list_("napadac_covek", 3, 2)
    poravnaj(c[:3], (150, 690, 420, 860))
    N = [osvetli(x, **CRNI) for x in c[:3]]
    L = leze_delovi(lambda x: tama(x, 1.0, (.54, .42, .40), .85, dole=.9))
    LD = [[ogledalo(x, 768) for x in r] for r in leze_delovi(lambda x: tama(x, 1.0, (.36, .28, .27), .75, strana=-1))]
    G, _ = banda()
    GB = osvetli(G[1], (.72, .62, .62), sat=.6, rub=[((40, 52, 230), (5, 4), .9), ((40, 52, 230), (-5, 4), .6)])
    T = (("krim2", .30), ("krim3", 2.25), ("krim4", 4.45), ("krim5", 6.65))
    va = Varnice(34, 12, (40, 130))
    for i, t, u in S:
        v = max(nivo(k, t - a) for k, a in T)
        if t < 4.1 or t >= 6.35:
            q = t if t < 4.1 else t - 6.35
            dr = t >= 6.35
            kam = Kam(1640 if not dr else 1330, 930, 1350 - 40 * q)
            F = mrak(kam.m(), t + 30, blur=13, gain=1.5, vatra=1.4)
            p = (W * .5, H * .35)
            svetlo(F, krug(p[0], p[1], 900, 1.7), (44, 36, 180), .30 + .25 * sirena(t))
            magla(F, t, (54, 46, 60), .45, (40, -8), 1.2, 1.6, 250, 900)
            if dr:
                j = 0 if q < .5 else 1 if q < 2.35 else 2                        # nagne glavu, pa se smeje
            else:
                j = 0 if t < 2.15 else 1 if t < 3.0 else 0
            s = (1.22 + .05 * q / 4) if not dr else (1.46 + .10 * ease(q / 3.1))
            y0 = 864 if not dr else 862
            a = min(v, 1.2)
            M = B(s, 520, y0, Y=H + (26 if not dr else 120), dx=(0, 3, 0, -3)[(i // 2) % 4] * a, dy=(0, -4)[(i // 2) % 2] * a + ((0, -9, -3, -9)[(i // 2) % 4] if j == 2 else 0))
            crtaj(F, N[j], M)
        else:
            q = t - 4.1                                                          # njegov glas ide preko razglasa, ljudi leže
            kam = Kam(1240 + 230 * q, 1250, 1750, rot=-1.0)
            M = kam.m()
            F = mrak(M, t + 30, blur=1.5, gain=1.35, vatra=1.3)
            stavi(F, GB, M, 1560, 1100, .42, (790, 812))
            magla(F, t, (52, 44, 58), .60, (40, -8), 1.2, 1.6, 160, 620)
            for g in range(3):
                stavi(F, LD[3][g], M, 2130, 1330, .84, (768, 810))
            for g in range(3):
                bx = (240, 660, 1190)[g]
                senka_pod(F, M, 1330 + (bx - 768) * 1.15, 1640 - 24, 340, 52, .5)
                d = (0, 1.5, 0, -1.5)[(int(t * FPS / 2) + g) % 4]                # drhte
                stavi(F, L[3][g], M, 1330 + d, 1640, 1.15, (768, 810))
            magla(F, t + 5, (50, 42, 54), .35, (-44, -8), 1.0, 1.6, 640, 1080)
        va.crtaj(F, t, jac=.7)
        F = sjaj(F, 168, .38)
        F = potres(F, 1.2 + 2.6 * min(v, 1.2), S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.0, 1.10))
        if i == round(8.75 * FPS):
            S.dog("smeh_krim")


# ---------- 02:13 kamera klizi preko ljudi do oca ----------
@scena("b04", 5.0)
def klizi(S):
    m = list_("majka_obara", 2, 2)[3]
    MA = osvetli(m, **SREDNJI)
    o = list_("otac_telefon", 3, 2)
    O = [osvetli(x, (.80, .68, .65), sat=.88, rub=[(CRV, (6, 4), .9), (HLAD, (-6, 3), .5)], dole=.84) for x in (zatvori(o[2], 490, 500, 72, 9, [(434, 499), (468, 497), (506, 499), (541, 505)], uz=(0, -16), deb=3.6, tup=3.0), o[1])]
    L = leze_delovi(lambda x: tama(x, 1.0, (.50, .39, .37), .85, dole=.9))
    crn = zaobli(silueta(list_("gomila_leze", 2, 2)[3], (12, 9, 10)), 46)
    for i, t, u in S:
        k = ease(lin(t, 0, 3.7))
        x = 3300 * k                                                             # koliko je kamera prešla
        kam = Kam(900 + 620 * k, 1100, 1650, rot=-.6 + .6 * k)
        F = mrak(kam.m(), t + 40, blur=6, gain=1.4, vatra=1.3)
        magla(F, t, (54, 46, 60), .55, (42, -8), 1.2, 1.6, 200, 700)
        I = np.array([[1, 0, 0], [0, 1, 0]], float)
        for g, bx in ((0, 240), (1, 660), (2, 1190)):                            # red ljudi iza
            stavi(F, L[3][g], I, 420 - x * .82, 800, .92, (768, 810), blur=2.5)
        M = B(1.02, 768, 818, X=2250 - x * .82, Y=880)
        for px, rx in ((330, 260), (560, 300), (840, 260), (1040, 300), (1260, 220)):
            senka_pod(F, M, px, 800, rx, 24, .5)
        crtaj(F, MA, M)
        q = 0 if t < 4.05 else 1
        s = 1.30 + .06 * ease(lin(t, 3.4, 5))
        M = B(s, 520, 735, X=W * .5 + 3300 * 1.06 - x * 1.06, Y=H + 8)
        senka_pod(F, M, 500, 728, 620, 30, .7)
        crtaj(F, O[q], M)
        stavi(F, crn, I, 1000 - x * 1.75, H + 905, 2.3, (768, 810), blur=13)     # neko leži tik ispred kamere
        F = sjaj(F, 172, .34)
        F = potres(F, 1.3, S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.0, 1.08))
        if i == round(4.05 * FPS):
            S.dog("telefon_tipka")


# ---------- 02:18 otac šapuće u telefon ----------
def crn_noge():
    G, _ = banda()
    return [silueta(isecak(x, [(440, 100), (660, 100), (660, 900), (440, 900)]), (9, 6, 7)) for x in G]


@scena("b05", 6.0)
def telefon(S):
    o = list_("otac_telefon", 3, 2)
    zat = zatvori(o[0], 548, 488, 40, 17, [(522, 498), (540, 494), (560, 489), (578, 483)], uz=(-46, -2), deb=3.8, ugao=-14)
    osv = dict(boja=(.82, .70, .66), sat=.9, rub=[(CRV, (7, 4), .95), (HLAD, (-6, 3), .5)], dole=.84)
    O = {k: osvetli(x, **osv) for k, x in {1: o[1], 0: o[0], 9: zat, 2: o[2]}.items()}
    crn = crn_noge()
    I = np.array([[1, 0, 0], [0, 1, 0]], float)
    A, P = 1.0, 3.3
    for i, t, u in S:
        kam = Kam(1500 - 60 * u, 1130, 1350 - 120 * u)
        F = mrak(kam.m(), t + 50, blur=10, gain=1.45, vatra=1.4)
        lezeci(F, kam.m(), t, None, ((2, 1090, 1190, .60), (1, 1950, 1195, .62)), 6)
        magla(F, t, (54, 46, 60), .4, (42, -8), 1.2, 1.6, 200, 800)
        if t < .75:
            q = 1
        elif t < P:
            q = 0 if usta3("otac3", t - A, (.25, .9)) else 9
        elif t < P + 1.0:
            q = 1                                                                # ukoči se: pogled ka čizmama
        else:
            q = 2                                                                # spusti telefon
        s = 1.62 + .10 * ease(u)
        d = (0, 1.2, 0, -1.2)[int(t * FPS / 3) % 4]
        M = B(s, 530 if q != 2 else 545, 735, Y=H + 118, dy=d + (6 if q == 2 and t < P + 1.1 else 0))
        crtaj(F, O[q], M)
        if t < P + 1.0:                                                          # mali ekran telefona svetli
            p = M @ np.array([285, 340, 1])
            svetlo(F, krug(p[0], p[1], 210, 1.8), (150, 220, 120), .24 + .05 * np.sin(t * 30))
        w = t - P + .25
        if 0 < w < 2.2:
            k = int(w * FPS / 5)
            stavi(F, crn[k % 4], I, 2500 - 1500 * w, H + 420 + (0, -14)[k % 2], 3.3, (550, 800), blur=15)
            m = np.clip(1.2 - np.abs(_dx4() - (2300 - 1500 * w)) / 460, 0, 1)
            F *= 1 - .45 * cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
            if int(w * FPS) % 10 == 0 and w < 1.8:
                S.dog("cizma", .9)
        F = sjaj(F, 176, .32)
        F = potres(F, 1.2, S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.02, 1.08))
        if i == round(.35 * FPS):
            S.dog("telefon_zvono")


# ---------- 02:24 otac pogleda decu, majka odmahne glavom ----------
@scena("b06", 5.0)
def zbogom(S):
    o = list_("otac_telefon", 3, 2)
    osv = dict(boja=(.84, .72, .68), sat=.92, rub=[(CRV, (7, 4), .95), (HLAD, (-6, 3), .5)], dole=.84)
    O = osvetli(o[2], **osv)
    c = list_("majka_sestra", 3, 2)
    m1 = zatvori(c[1], 620, 587, 53, 22, [(588, 603), (610, 594), (632, 585), (652, 575)], uz=(-40, -26), deb=4.4, ugao=-24)
    m2 = zatvori(c[2], 394, 599, 53, 23, [(362, 586), (382, 594), (404, 602), (426, 613)], uz=(44, -26), deb=4.4, ugao=24)
    MA = [osvetli(x, **LIK) for x in (m1, m2)]
    E = [osvetli(x, (.80, .68, .64), sat=.9, rub=[(CRV, (7, 4), .95), (HLAD, (-6, 3), .42)], dole=.78)
         for x in era_na_podu()[4:5]]
    su = Suze([(538, 470, 668, 3.05, 1.0, -46)])
    R1, R2 = 1.75, 3.55
    for i, t, u in S:
        j3 = (0, 1.4, 0, -1.4)[int(t * FPS / 3) % 4]
        if t < R1:
            kam = Kam(1480, 1130, 1250 - 40 * t)
            F = mrak(kam.m(), t + 60, blur=11, gain=1.45, vatra=1.4)
            M = B(1.78 + .06 * t, 545, 735, Y=H + 210, dy=j3)
            crtaj(F, O, M)
        elif t < R2:
            q = t - R1
            kam = Kam(1650, 930, 1350 - 40 * q)
            F = mrak(kam.m(), t + 60, blur=14, gain=1.5, vatra=1.4)
            f = int(q * FPS / 7)                                                 # „ne": desno, levo, desno, levo
            w = 0 if f in (0, 2) else 1
            na_ = (q * FPS / 7) % 1 < .29 and 0 < f < 4
            s = 1.36 + .02 * q
            M = B(s, (520, 505)[w], 862, Y=H + 12, dx=(18, -18)[w] * (1 if na_ else 0), dy=j3)
            crtaj(F, MA[w], M)
            if w and f >= 3:
                su.crtaj(F, M, t)
            if f in (1, 2, 3) and abs(q * FPS - f * 7) < .5:
                S.dog("tkanina", .4)
        else:
            q = t - R2
            kam = Kam(1536, 1035, 1450 - 50 * q)
            M0 = kam.m()
            F = mrak(M0, t + 60, blur=9, gain=1.45, vatra=1.4)
            lezeci(F, M0, t, None, ((2, 1010, 1190, .72), (0, 1240, 1120, .42), (1, 2060, 1185, .70)), 5)
            M = B(1.46 + .05 * q, 505, 800, Y=H - 40, dy=j3)
            senka_pod(F, M, 500, 806, 620, 34, .75)
            stavi(F, odraz(E[0], 802, .22, 130, 6), M, E[0].ox, 802)
            crtaj(F, E[0], M)
        svetlo(F, krug(W * .06, H * .3, 900, 1.6), CRV, .16 * sirena(t))
        F = sjaj(F, 176, .32)
        F = potres(F, 1.0, S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.04, 1.07))


# ---------- 02:29 otac ustaje i viče ----------
def okrenut_razbojnik(gain=1.0):
    """Napadač okrenut ulevo (ka ocu)."""
    k = dict(CRNI)
    k["boja"] = tuple(v * gain for v in (1.25, 1.1, 1.08))
    k["rub"] = [((44, 56, 238), (-6, 4), 1.0), ((214, 178, 146), (5, 3), .4)]
    return [osvetli(ogledalo(x, 512), **k) for x in list_("razbojnik", 3, 2)]


def otac_stoji():
    o = list_("otac_telefon", 3, 2)
    c = [Cel(x.a, x.ox, x.oy, x.k0) for x in o[3:]]
    poravnaj(c[:2], (330, 600, 640, 840))
    c.append(zatvori(c[2], 416, 311, 56, 26, [(376, 317), (400, 315), (430, 314), (456, 312)], uz=(-30, 44), deb=4.6, ugao=3, tup=3))
    return c


@scena("b07", 9.0)
def ustaje(S):
    osv = dict(boja=(.86, .74, .70), sat=.9, rub=[(CRV, (7, 4), 1.0), (HLAD, (-6, 3), .5)], dole=.80)
    O = [osvetli(x, **osv) for x in otac_stoji()]                                # 0 zatvorena, 1 viče, 2 pokazuje, 3 pokazuje zatvorena
    R = okrenut_razbojnik()
    V = [osvetli(x, **CRNI) for x in list_("vodja_megafon", 3, 2)[:4]]
    G, _ = banda()
    GB = osvetli(isecak(G[1], [(900, -40), (1450, -40), (1450, 900), (900, 900)]), (.75, .64, .64), sat=.6, rub=[((40, 52, 230), (-5, 4), .9)])
    crn = osvetli(zaobli(silueta(list_("gomila_leze", 2, 2)[3], (14, 10, 10)), 46), rub=[((46, 60, 236), (0, 6), .8)])
    I = np.array([[1, 0, 0], [0, 1, 0]], float)
    va = Varnice(36, 14, (40, 130))
    A1, A2, A3 = 1.95, 4.72, 7.55
    for i, t, u in S:
        sir = sirena(t)
        if t < 2.95:                                                             # ustaje iz gomile ljudi koji leže
            k = ease(lin(t, .15, 1.35))
            kam = Kam(1480, 1130 - 330 * k, 1900 - 80 * u, rot=1.5 - 3.0 * k)
            F = mrak(kam.m(), t + 70, blur=8, gain=1.45, vatra=1.4)
            svetlo(F, krug(W * .5, H * .45, 900, 1.6), (44, 36, 180), .20 + .2 * sir)
            v = usta3("otac4", t - A1, (.22, .8))
            q = 1 if v else 0
            kk = na(k, 1) if t > 1.35 else ease(lin(na(t, 2), .15, 1.35))        # ustajanje na dvojke
            s = 1.12 + .05 * ease(lin(t, 1.8, 2.9))
            M = B(s, 520, 862, Y=H + 14 + 760 * (1 - kk), dy=-3 * v)
            crtaj(F, O[q], M)
            for x0 in (380, 1560):
                stavi(F, crn, I, x0, H + 300, 1.15, (768, 810), blur=5)
            if i == round(.2 * FPS):
                S.dog("tkanina", 1)
        elif t < 4.55:                                                           # maske se okreću ka njemu, pištolj se diže
            q = t - 2.95
            kam = Kam(1700, 1000, 1750 - 60 * q, rot=2.0)
            F = mrak(kam.m(), t + 70, blur=7, gain=1.45, vatra=1.4)
            svetlo(F, krug(W * .6, H * .4, 1000, 1.6), (44, 36, 180), .26 + .25 * sir)
            stavi(F, GB, I, 1560, H + 40, 1.15, (1150, 790), blur=4)
            magla(F, t, (54, 46, 60), .55, (42, -8), 1.2, 1.6, 300, 1000)
            j = 0 if q < .42 else 1 if q < .59 else 2
            M = B(1.24, 512, 845, X=W * .56, Y=H + 30, dy=(0, -8, 3, 0)[min(int(max(q - .59, 0) * FPS / 2), 3)] if j == 2 else 0)
            crtaj(F, R[j], M)
            if i == round(3.4 * FPS):
                S.dog("okidac")
        elif t < 5.85:                                                           # „kukavico jedna"
            q = t - 4.55
            kam = Kam(1420, 820, 1500 - 50 * q, rot=-2.0)
            F = mrak(kam.m(), t + 70, blur=11, gain=1.5, vatra=1.4)
            svetlo(F, krug(W * .4, H * .4, 900, 1.6), (44, 36, 180), .20 + .2 * sir)
            v = usta3("otac5", t - A2, (.22, .8))
            p = (26, -10, 4, 0)[min(int(q * FPS / 2), 3)]
            M = B(1.36 + .03 * q, 520, 862, Y=H + 150, dx=-p, dy=-3 * v)
            crtaj(F, O[2 if v or t < A2 + .1 else 3], M)
        elif t < 7.25:                                                           # vođa spusti megafon i nakrivi glavu
            q = t - 5.85
            kam = Kam(1560, 900, 1500 - 40 * q, rot=-1.0)
            F = mrak(kam.m(), t + 70, blur=11, gain=1.45, vatra=1.4)
            svetlo(F, krug(W * .5, H * .4, 900, 1.6), (44, 36, 190), .28 + .25 * sir)
            magla(F, t, (54, 46, 60), .5, (42, -8), 1.2, 1.6, 300, 1000)
            M = B(1.50 + .06 * q, 510, 860, Y=H + 220, rot=0 if q < .5 else -5 * iz((q - .5) / .25))
            crtaj(F, V[0], M)
        else:                                                                    # poslednje reči, prekinute pucnjem
            q = t - 7.25
            kam = Kam(1480 - 20 * q, 800, 1250 - 90 * q)
            F = mrak(kam.m(), t + 70, blur=14, gain=1.5, vatra=1.4)
            svetlo(F, krug(W * .5, H * .45, 900, 1.6), (44, 36, 180), .20 + .2 * sir)
            v = usta3("otac6", t - A3, (.22, .8))
            s = 1.86 + .16 * ease(q / 1.75)
            M = B(s, 520, 330, Y=H * .60, dy=-4 * v)
            crtaj(F, O[1 if v else 0], M)
        va.crtaj(F, t, jac=.7)
        F = sjaj(F, 172, .34)
        F = potres(F, 1.4, S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.02, 1.09))


# ---------- 02:38 pucanj, kesa pada, mandarine se kotrljaju ----------
class Mandarina:
    """Kotrljanje: isti crtež se okreće oko sredine, senka i odsjaj ostaju pri tlu."""

    def __init__(self, x0, y0, vx, vy, r, t0, w):
        self.x0, self.y0, self.vx, self.vy, self.r, self.t0, self.w = x0, y0, vx, vy, r, t0, w

    def crtaj(self, F, M, c, t, tau=1.5):
        q = max(t - self.t0, 0)
        if t < self.t0:
            return F
        g = tau * (1 - np.exp(-q / tau))                                         # usporava
        x, y = self.x0 + self.vx * g, self.y0 + self.vy * g
        r = self.r * (1 + self.vy * g / 900)
        sk = abs(np.sin(min(q * 5, np.pi * 2))) * 26 * np.exp(-q * 3)            # par malih skokova
        senka_pod(F, M, x, y, r * 1.05, r * .24, .62)
        stavi(F, odraz(c, 756, .20, 260, 6), M, x, y, r / 350, (470, 756))
        stavi(F, c, M, x, y - r * .92 - sk, r / 350, (470, 455), rot=self.w * g)
        return F


@scena("b08", 3.0)
def kesa(S):
    R = okrenut_razbojnik()
    r = list_("rekviziti", 3, 2)
    osv = dict(boja=(.82, .74, .76), sat=.92, rub=[(CRV, (6, 4), .8), (HLAD, (-6, 3), .5)], dole=.8)
    KE = osvetli(r[3], **osv)
    MN = osvetli(r[4], **osv)
    ms = [Mandarina(1700, 1395, 330, 70, 58, .62, 250), Mandarina(1640, 1420, 520, 170, 66, .55, 330), Mandarina(1560, 1440, -260, 190, 62, .72, -270)]
    I = np.array([[1, 0, 0], [0, 1, 0]], float)
    for i, t, u in S:
        if i < 5:
            kam = Kam(1700, 1000, 1690, rot=2.0)
            F = mrak(kam.m(), t + 79, blur=7, gain=1.45, vatra=1.4)
            M = B(1.24, 512, 845, X=W * .56, Y=H + 30)
            crtaj(F, R[3], M)
            p = M @ np.array([1024 - 1000, 110, 1])
            k = (1.0, .9, .6, .35, .15)[i]
            F = F * (1 + 1.4 * k)
            blesak(F, p[0] - 20, p[1], k, (120, 200, 255), 1100)
            if i < 2:
                F = udarni(F, i)
            S.add(F, vin=i > 1)
            if i == 0:
                S.dog("pucanj_blizu")
            continue
        q = t - 5 / FPS
        kam = Kam(1690 + 40 * q, 1330 + 10 * q, 1420 - 70 * ease(q / 2.8), rot=1.2)
        M = kam.m()
        F = mrak(M, t + 80, blur=7, gain=1.5, vatra=1.2)
        lezeci(F, M, t, None, ((2, 1190, 1160, .52), (1, 2120, 1170, .55)), 5)
        magla(F, t, (54, 46, 60), .45, (20, -5), 1.0, 1.6, 60, 460)
        pad = lin(q, .06, .36)
        if q < .36:                                                              # kesa pada (ubrzava) i udari o pod
            y = 1400 - 760 * (1 - pad ** 2)
            stavi(F, KE, M, 1500, y, .78, (430, 700), rot=-24 * (1 - pad))
        else:
            d = (14, -6, 3, 0)[min(int((q - .36) * FPS / 2), 3)]
            senka_pod(F, M, 1520, 1398, 330, 34, .65)
            stavi(F, odraz(KE, 700, .16, 200, 6), M, 1500, 1400, .78, (430, 700))
            stavi(F, KE, M, 1500, 1400 + d, .78, (430, 700))
            for m in ms:
                m.crtaj(F, M, MN, t)
        if i == round((.36 + 5 / FPS) * FPS):
            S.dog("kesa")
        g = ease(lin(q, .1, 1.0))                                                # zvuk i boja se povlače
        F = sjaj(F, 172, .34)
        F = potres(F, 1.0 + 9 * max(1 - abs(q - .40) / .25, 0) * (q > .36), S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), 1.0 - .45 * g, 1.08))


# ---------- 02:41 „novi primer" ----------
@scena("b09", 4.0)
def primer(S):
    c = list_("vodja_megafon", 3, 2)
    V = [osvetli(x, **CRNI) for x in (c[4], c[5])]
    G, _ = banda()
    GB = [osvetli(isecak(G[k], [(150, -40), (690, -40), (690, 900), (150, 900)]), (.75, .64, .64), sat=.6, rub=[((40, 52, 230), (5, 4), .9)]) for k in (0, 1)]
    GD = [osvetli(isecak(G[k], [(890, -40), (1450, -40), (1450, 900), (890, 900)]), (.75, .64, .64), sat=.6, rub=[((40, 52, 230), (-5, 4), .9)]) for k in (0, 1)]
    E = [osvetli(x, (.80, .68, .64), sat=.9, rub=[(CRV, (7, 4), .95), (HLAD, (-6, 3), .42)], dole=.78)
         for x in era_na_podu()]
    su = Suze([(395, 560, 655, 3.35, .8, 10)])
    I = np.array([[1, 0, 0], [0, 1, 0]], float)
    va = Varnice(40, 17, (40, 130))
    A, R = .22, 2.35
    for i, t, u in S:
        if t < R:
            v = nivo("vodja3", t - A)
            kam = Kam(1536, 900 - 30 * t, 1850 - 90 * t, rot=-3.0)
            F = mrak(kam.m(), t + 90, blur=7, gain=1.4, vatra=1.4)
            svetlo(F, krug(W * .5, H * .4, 1000, 1.6), (44, 36, 190), .32 + .28 * sirena(t))
            smeh = t > A + 1.12
            h = (0, -9)[int(t * FPS / 3) % 2] if smeh else 0
            stavi(F, GB[0], I, 430, H + 90 + h * .6, 1.2, (450, 790), blur=4)
            stavi(F, GD[0], I, 1530, H + 90 - h * .4, 1.2, (1110, 790), blur=4)
            magla(F, t, (54, 46, 60), .5, (42, -8), 1.2, 1.6, 300, 1000)
            M = B(1.24 + .03 * t, 520, 860, Y=H + 20, dy=h + (0, 3)[(i // 2) % 2] * min(v, 1))
            crtaj(F, V[1 if smeh else 0], M)
            va.crtaj(F, t, jac=.8)
            F = sjaj(F, 168, .38)
            F = potres(F, 1.3 + 3 * min(v, 1.2), S.r)
            S.add(boje(F, (1.04, 1.0, 1.0), .9, 1.10))
        else:
            q = t - R
            kam = Kam(1536, 1035, 1300 - 60 * q)
            M0 = kam.m()
            F = mrak(M0, t + 90, blur=9, gain=1.45, vatra=1.4)
            lezeci(F, M0, t, None, ((2, 1010, 1190, .72), (0, 1240, 1120, .42), (1, 2060, 1185, .70)), 5)
            j = 0 if q < .5 else 3
            M = B(1.75 + .10 * q, 505, 520, Y=H * .53, dx=(0, 1.6, 0, -1.6)[int(t * FPS / 2) % 4])
            crtaj(F, E[j], M)
            su.crtaj(F, M, t)
            o = 14
            F = F * .76 + pomeri(F, o) * .12 + pomeri(F, -o) * .12
            F = sjaj(F, 176, .32)
            F = potres(F, .8, S.r)
            S.add(boje(F, (1.05, 1.0, 1.0), .62, 1.08))
            if i == round((R + .1) * FPS):
                S.dog("tisina")


# ---------- 02:45 majka beži sa decom (usporeno) ----------
@scena("b10", 7.0)
def bezi(S):
    m = list_("majka_obara", 2, 2)[0]
    MO = osvetli(m, **SREDNJI)
    T = [osvetli(x, (.80, .68, .65), sat=.9, rub=[(CRV, (5, 4), .95), (CRV, (-5, 4), .7)], dole=.86) for x in list_("majka_trci", 3, 2)]
    G, _ = banda()
    GB = [osvetli(x, (.8, .68, .68), sat=.6, rub=[((40, 52, 230), (5, 4), .9), ((40, 52, 230), (-5, 4), .7)]) for x in G]
    if "lezi" not in _banda:
        lezeci(np.zeros((H, W, 3), np.float32), Kam(1500, 900, 2000).m(), 0, None, ((0, 0, 0, .1),))
    LE = _banda["lezi"]
    va = Varnice(50, 23, (60, 190))
    R = 1.0
    prol = [(.0, -1, 0), (.55, 1, 1), (1.3, -1, 2), (1.9, 1, 0), (2.7, -1, 1), (3.3, 1, 2), (4.1, -1, 0), (4.7, 1, 1), (5.4, -1, 2)]
    for i, t, u in S:
        if t < R:                                                                # povuče decu i digne ih
            kam = Kam(1500, 1010 - 80 * ease(t), 1900 - 100 * t, rot=2.0 * np.sin(t * 6))
            F = mrak(kam.m(), t + 100, blur=7, gain=1.45, vatra=1.4)
            k = na(t, 2)
            M = B(1.42, 800, 862, Y=H + 60 + 330 * (1 - iz(k / .42)), dx=(0, 5, 0, -5)[int(t * FPS / 2) % 4])
            crtaj(F, MO, M)
            F = potres(sjaj(F, 172, .34), 5, S.r)
            S.add(boje(F, (1.04, 1.0, 1.0), .85, 1.08))
            if i == 2:
                S.dog("tkanina", 1)
            continue
        q = t - R
        k = q / 6.0
        rot = 1.8 * np.sin(q * 2.1) + .7 * np.sin(q * 5.3)
        kam = Kam(1520 + 46 * np.sin(q * 1.9), 965 + 22 * np.sin(q * 3.7), 1250 + 1150 * k ** .9, rot=rot)
        M = kam.m()
        F = mrak(M, t + 100, blur=5, gain=1.45, vatra=1.5)
        svetlo(F, krug(W * .5, H * .42, 1000, 1.5), (44, 36, 190), .22 + .25 * sirena(t))
        kb = int(q * FPS / 6)
        senka_pod(F, M, 1520, 1010, 300, 12, .5)
        stavi(F, GB[kb % 4], M, 1520, 1010 + 16 * k, .34, (790, 812), blur=2)
        magla(F, t, (54, 46, 60), .62, (26, -6), 1.1, 1.6, 240, 700)
        I = Kam(W / 2, H / 2, W, rot=rot * .7).m()
        for a, st, g in sorted(prol, key=lambda p: -(q - p[0])):                 # ležeći ljudi ostaju iza njih, sve manji
            w = q - a + .9
            if not 0 < w < 5:
                continue
            z_ = 1 / (.36 + .75 * w)
            x, y = W / 2 + st * 1020 * z_, H * .50 + 330 * z_
            stavi(F, LE[g], I, x, y, 1.05 * z_, ((662, 1020, 1335)[g], 700), blur=max(9 * (z_ - .75), 0) + 1.2)
        n = q * FPS / 5
        j = int(n) % 6
        s = 1.13 + .09 * np.sin(q * .9)
        x, y = W / 2 + 34 * np.sin(q * 1.3), H + 6
        Ms = spoj(I, B(s, 520, 800, X=x, Y=y))
        senka_pod(F, Ms, 520, 796, 430, 26, .55)
        crtaj(F, T[j], Ms)
        va.crtaj(F, t * .6, jac=.9)
        F = sjaj(F, 170, .38)
        F = potres(F, 4.5, S.r)
        S.add(boje(F, (1.05, 1.0, 1.0), .80, 1.10))
        if j % 3 == 0 and n % 1 < .2:
            S.dog("korak_spor", .8)


# ---------- 02:52 napadač se smeje i diže pištolj ----------
@scena("b11", 3.0)
def strelac(S):
    R = [osvetli(x, **CRNI) for x in list_("razbojnik", 3, 2)]
    I = np.array([[1, 0, 0], [0, 1, 0]], float)
    va = Varnice(40, 27, (40, 130))
    TP = 2.72
    for i, t, u in S:
        kam = Kam(1380 + 30 * u, 960, 1500 - 160 * u, rot=3.0)
        F = mrak(kam.m(), t + 110, blur=10, gain=1.45, vatra=1.4)
        svetlo(F, krug(W * .4, H * .4, 1000, 1.6), (44, 36, 190), .30 + .26 * sirena(t))
        magla(F, t, (54, 46, 60), .5, (42, -8), 1.2, 1.6, 300, 1000)
        if t < 1.45:
            j = 4 if (int(t * FPS / 4) % 2) else 0                               # trese se od smeha
            d = (0, -8)[int(t * FPS / 4) % 2]
        else:
            j = 1 if t < 1.62 else 2
            d = (0, -7, 3, 0)[min(int(max(t - 1.62, 0) * FPS / 2), 3)]
        k = ease(lin(t, 1.7, TP))
        s = 1.24 + .75 * k
        M = B(s, 520 + 230 * k, 862 - 480 * k, X=W * (.46 + .12 * k), Y=H + 20 - 480 * k, dy=d)
        crtaj(F, R[j], M)
        va.crtaj(F, t, jac=.7)
        p = M @ np.array([932, 303, 1])
        n = i - round(TP * FPS)
        if n >= 0:
            kk = (1.0, .85, .6, .4, .3, .2, .1)[min(n, 6)]
            F = F * (1 + 1.2 * kk)
            blesak(F, p[0] + 20, p[1], kk, (120, 200, 255), 1200)
        F = sjaj(F, 170, .38)
        F = potres(F, 1.6 + (18 if 0 <= n < 3 else 0), S.r)
        if n in (0, 1):
            F = udarni(F, n)
        S.add(F if n in (0, 1) else boje(F, (1.04, 1.0, 1.0), .85, 1.10), vin=n not in (0, 1))
        if n == 0:
            S.dog("pucanj_blizu")
        if i == round(1.62 * FPS):
            S.dog("okidac")
        if i == 0:
            S.dog("smeh_krim")


# ---------- 02:55 majka pada, zagrli ih ----------
@scena("b12", 6.0)
def pada(S):
    c = list_("majka_pada", 2, 2)
    osv = dict(boja=(.62, .53, .50), sat=.8, rub=[((238, 206, 176), (5, 6), .95), ((238, 206, 176), (-5, 6), .95)], dole=.82, gore=1.0)
    C = [osvetli(x, **osv) for x in c]
    sn = Sneg(70, 31, 3.4, 60, blur=1.2, jac=.75, vetar=-12)
    sn2 = Sneg(18, 32, 11, 95, blur=7, jac=.5, vetar=-20)
    X = 1536
    sid = ((800, 905), (780, 905), (880, 800), (690, 800))                       # sidro: gde majka dodiruje tlo
    for i, t, u in S:
        q = 0 if t < .34 else 1 if t < 1.55 else 2 if t < 3.7 else 3
        k = ease(lin(t, .3, 5.6))
        kam = Kam(X, 1010 + 60 * ease(lin(t, 1.2, 2.2)), 2050 - 560 * k, rot=(-2.4 + 2.4 * ease(lin(t, .3, 2.0))))
        M = kam.m()
        F = mrak(M, t + 120, blur=5, gain=1.25, vatra=.5)
        p = M @ np.array([1536, 860, 1])
        # svetlo sa izlaza do kog nisu stigli
        svetlo(F, krug(p[0], p[1], 760, 1.5), (236, 206, 176), .52)
        svetlo(F, snop(p[0], p[1], p[0], H + 300, 150, 620, .3), (180, 150, 128), .22)
        magla(F, t, (92, 78, 74), .60, (18, -5), 1.0, 1.7, 160, 720)
        sn.crtaj(F, t * .55)
        y = 1330
        s = .78
        ax, ay = sid[q]
        w = {0: 330, 1: 380, 2: 330, 3: 350}[q]
        senka_pod(F, M, X, y - 4, w * s * 1.3, 34, .6)
        sen = silueta(C[q], (0, 0, 0))                                           # duga senka ka nama
        Z = np.array([[s, 0, X - ax * s], [0, -s * .62, y + ay * s * .62]], np.float64)
        stavi(F, Cel(sen.a, sen.ox, sen.oy, sen.k0), spoj(M, Z), sen.ox, sen.oy, alfa=.34, blur=7, nacin="senka")
        dy = 0
        if q == 1:
            dy = (-16, -8, 0, 4, 6, 8)[min(int((t - .34) * FPS / 4), 5)]
        if q == 2 and t < 1.75:
            dy = 10
        stavi(F, C[q], M, X, y + dy, s, (ax, ay))
        for a, b, j0, j1 in ((1.55, .30, 1, 2), (3.7, .45, 2, 3)):               # prelaz crteža u usporenom snimku
            if a <= t < a + b:
                stavi(F, C[j0], M, X, y, s, sid[j0], alfa=.55 * (1 - (t - a) / b))
        sn2.crtaj(F, t * .55)
        n = i - round(.34 * FPS)
        if 0 <= n < 5:
            F += (150, 95, 55, 25, 10)[n]
        F = sjaj(F, 172, .44)
        F = potres(F, 1.2 + 10 * max(1 - max(t - .34, 0) / .5, 0) * (t >= .34), S.r)
        S.add(boje(F, (1.05, 1.0, .98), .62, 1.06))
        if n == 0:
            S.dog("muzika_stane")
        if i == round(1.6 * FPS):
            S.dog("telo", .7)


# ---------- 03:01 „Mama... seko..." ----------
@scena("b13", 6.0)
def mama(S):
    c = [Cel(x.a, x.ox, x.oy, x.k0) for x in list_("era_place", 3, 2)]
    zat = zatvori(c[2], 507, 577, 98, 46, [(438, 590), (468, 576), (507, 580), (546, 576), (576, 590)], uz=(0, -54), deb=6.0, tup=3)
    ox, oy = c[2].ox, c[2].oy
    poravnaj(c[:4], (330, 690, 700, 848))
    zat.ox, zat.oy = zat.ox + c[2].ox - ox, zat.oy + c[2].oy - oy
    osv = dict(boja=(.82, .70, .67), sat=.88, rub=[(CRV, (7, 4), .9), ((236, 206, 178), (-7, 3), .75)], dole=.80)
    C = {k: osvetli(x, **osv) for k, x in {0: c[0], 1: c[1], 2: c[2], 9: zat}.items()}
    su = Suze([(385, 500, 610, .95, .9, 14), (655, 500, 608, 1.35, .9, -10), (352, 480, 620, 2.4, .9, 22), (648, 480, 620, 3.2, .8, -16), (352, 480, 620, 4.1, .8, 22), (648, 480, 620, 4.9, .8, -16)])
    va = Varnice(26, 37, (20, 70))
    A1, A2 = 1.75, 3.35
    for i, t, u in S:
        kam = Kam(1500, 960, 1350 - 80 * u)
        F = mrak(kam.m(), t + 130, blur=14, gain=1.35, vatra=1.0)
        svetlo(F, krug(W * .16, H * .30, 1000, 1.5), (206, 176, 150), .30)
        v = max(nivo("era3", t - A1), nivo("era4", t - A2))
        if t < .8:
            q = 0
        elif t < A1 - .1:
            q = 1
        elif t < 4.75:
            q = 2 if v > .25 else 9
        else:
            q = 2 if int((t - 4.75) * FPS / 5) % 2 == 0 else 9                   # jecaji
        s = 1.42 + .10 * ease(u)
        a = 1.2 if q < 2 else 3.0
        M = B(s, 520, 850, Y=H + 90, dx=(0, a, 0, -a)[int(t * FPS / 2) % 4], dy=(0, -5)[q == 2])
        crtaj(F, C[q], M)
        su.crtaj(F, M, t)
        va.crtaj(F, t, jac=.6)
        F = sjaj(F, 176, .32)
        F = potres(F, 1.2, S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), .82, 1.07))
        if i == round(4.75 * FPS):
            S.dog("jecaj")


# ---------- 03:07 nepomična ruka ----------
@scena("b14", 5.0)
def ruka(S):
    r = list_("rekviziti", 3, 2)
    osv = dict(boja=(.74, .66, .68), sat=.86, rub=[(CRV, (6, 4), .6), ((236, 206, 178), (-6, 4), .7)], dole=.84)
    RU, SN, ZE = [osvetli(r[k], **osv) for k in (0, 1, 2)]
    pod_ = podloga("bg_mrak")
    tlo = Cel(cv2.GaussianBlur(cv2.resize(pod_.a[1180:1728, 300:2800], None, fx=1.4, fy=2.4, interpolation=cv2.INTER_CUBIC), (0, 0), 5))
    kr = Krhotine(-9, 0, 0, 1, 1)
    r_ = np.random.default_rng(5)
    kom = [(r_.uniform(300, 3300), r_.uniform(250, 1150), r_.uniform(5, 20), r_.uniform(0, 6.28), k % 3) for k in range(46)]
    pah = [(.6, 2590, 660), (1.5, 2430, 735), (2.6, 2660, 770), (3.3, 2520, 700)]          # pahulje koje padaju na dlan
    sn = Sneg(34, 41, 4.2, 70, blur=1.6, jac=.7, vetar=8)
    for i, t, u in S:
        k = ease(lin(t, .2, 4.3))
        kam = Kam(1010 + 1480 * k, 690 + 40 * k, 1500 - 170 * k, rot=-5 + 5 * k)
        M = kam.m()
        F = pozadina(tlo, M) * 1.75
        for x, y, vel, o, b in kom:                                              # crveno staklo i granje po podu
            P = np.array([(np.cos(o + a) * vel * g, np.sin(o + a) * vel * g * .7) for a, g in ((0, 1.2), (2.1, .8), (3.9, 1.0))]) + (x, y)
            P = np.round((M @ np.c_[P, np.ones(3)].T).T * 8).astype(np.int32)
            cv2.fillPoly(F, [P], ((58, 46, 150), (86, 78, 84), (44, 34, 104))[b], cv2.LINE_AA, 3)
        svetlo(F, krug(W * .15, H * .1, 1300, 1.5), CRV, .10 + .22 * sirena(t))
        svetlo(F, krug(W * .7, H * .35, 1200, 1.5), (206, 176, 150), .20)
        for c, x, y, s, sid, rot, sr in ((SN, 960, 700, .34, (460, 400), -14, (110, 26)), (ZE, 1660, 640, .80, (500, 420), 8, (330, 90)), (RU, 2560, 640, .92, (430, 460), 0, (330, 110))):
            stavi(F, silueta(c, (0, 0, 0)), M, x + 16 * s, y + 26 * s, s, sid, rot, alfa=.55, blur=8, nacin="senka")
            stavi(F, c, M, x, y, s, sid, rot)
        for t0, x, y in pah:
            q = t - t0
            if q > 0:
                f = min(q / .9, 1)
                p = M @ np.array([x + 40 * (1 - f) + 14 * np.sin(f * 5) * (1 - f), y - 620 * (1 - f), 1])
                cv2.circle(F, (int(p[0] * 8), int(p[1] * 8)), int((6 + 9 * (1 - f)) * 8), (238, 226, 220), -1, cv2.LINE_AA, 3)
        sn.crtaj(F, t * .7)
        F = sjaj(F, 180, .34)
        F = potres(F, .8, S.r)
        F = boje(F, (1.04, 1.0, 1.0), .72, 1.05)
        g = lin(t, 4.62, 5.0)
        if g > 0:
            A = u8(F * VIN)
            F = vhs(glic(A, A[::-1, ::-1], .25 + .5 * g, S.r), t, S.r, .4 + .8 * g)
            if i % 3 == 0:
                S.dog("glic", .6)
        S.add(F, vin=g == 0)
