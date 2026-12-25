"""Čin I, prvi deo (00:00–00:45): ulazak, atrijum, izlog, razglas, bekstvo."""
from motor import *

# ---------- porodica s leđa: svako ima svoje korake ----------
_ph = {}
# mnogouglovi donjih delova (koordinate polja) i ose: majka, dečak, devojčica, otac
DELOVI = {
    "m": ([(204, 377), (336, 377), (342, 425), (372, 640), (372, 770), (164, 770), (164, 640), (200, 432)], 269.5, (3, 1, 4, 5)),
    "b": ([(392, 505), (508, 505), (512, 770), (388, 770)], 450, (3, 1, 4, 5)),
    "g": ([(556, 579), (656, 579), (660, 770), (552, 770)], 606, (3, 0, 1, 4)),
    "o": ([(718, 386), (858, 386), (878, 770), (700, 770)], 788, (3, 0, 1, 4)),
}


def porodica_hod(faza, pomak=dict(m=4, b=2, g=6, o=0)):
    """Jedan od osam crteža hoda s leđa. Gornji deo je isti crtež, a noge svakog lika menjaju faze za sebe."""
    kl = tuple((faza + pomak[k]) % 8 for k in "mbgo")
    if kl not in _ph:
        cs = poravnaj(list_("hod_a", 3, 2), (690, 60, 840, 360)) if "cs" not in _ph else _ph["cs"]
        _ph["cs"] = cs
        L = []
        for k, f in zip("mbgo", kl):
            pol, osa, red = DELOVI[k]
            c = isecak(cs[red[f % 4]], pol)
            L.append(ogledalo(c, osa) if f >= 4 else c)
        gore = bez(cs[0], *[DELOVI[k][0] for k in "mbgo"])
        _ph[kl] = slozi(L + [gore])
    return _ph[kl]


def krilo_vrata():
    """Staklo automatskih vrata, 266x498 px sveta."""
    w, h = 266, 498
    a = np.zeros((h, w, 4), np.float32)
    a[..., 3] = .10
    for k, (x, j) in enumerate(((30, .16), (92, .10), (176, .13))):
        p = np.array([[x + 70, 0], [x + 112 - 12 * k, 0], [x - 40 - 12 * k, h], [x - 82, h]], np.int32)
        m = np.zeros((h, w), np.uint8)
        cv2.fillPoly(m, [p], 1, cv2.LINE_AA)
        a[..., 3] = np.maximum(a[..., 3], m * j)
    a[..., :3] = np.array((190, 226, 255), np.float32) * a[..., 3:]
    for x0, y0, x1, y1 in ((0, 0, 13, h), (w - 13, 0, w, h), (0, 0, w, 12), (0, h - 16, w, h), (0, 316, w, 326)):
        a[y0:y1, x0:x1] = (66, 46, 40, 1)
        a[y0:y1, x0 + 2:min(x0 + 5, x1)] = (120, 104, 96, 1)
    a[180:300, w - 30:w - 22] = (70, 58, 52, 1)
    a[..., 3] *= 255
    return Cel(u8(a))


@scena("a01", 6.5)
def ulaz(S):
    bg = podloga("st_ulaz")
    krilo = krilo_vrata()
    zena = [osvetli(c, (.52, .78, .98), gore=1.0, dole=.92) for c in list_("prolaznici", 4, 2)]
    sn = [Sneg(130, 1, 1.6, 62, .8, .75, 10), Sneg(70, 2, 3.0, 118, 1.2, .85, 18), Sneg(16, 3, 11, 250, 7, .42, 40)]
    lik = {}
    for i, t, u in S:
        # kamera: sa neba se spušta na ulaz, pa polako prilazi
        k = ease(lin(t, .2, 3.4))
        kam = Kam(1536 - 10 * k, 655 + 372 * k + 34 * ease(lin(t, 3.4, 6.5)), 2300 - 170 * k - 420 * ease(lin(t, 2.6, 6.5)))
        M = kam.m()
        F = pozadina(bg, M)
        treperi(F, "st_ulaz", M, t, 85, van=((1266, 660, 1800, 1180),))
        # ljudi prolaze iza vrata
        for (x0, vx, y, s, red, f) in ((1130, 128, 1128, .245, (0, 1, 2, 3), 0), (2010, -116, 1120, .225, (4, 5, 6, 7), 2)):
            c = pas(zena, red, t, 4, f)
            X = x0 + vx * t
            if 1240 < X < 1830:
                if vx < 0:
                    c = ogledalo(c, 400)
                senka_pod(F, M, X, y, 46, 7, .30)
                stavi(F, c, M, X, y, s, (400, 826))
        # vrata: dva krila klize u stranu kad porodica priđe
        o = ease(lin(t, 3.7, 4.7)) * 262
        if o < 258:
            c = Cel(krilo.a[:, int(o):], 0, 0)
            stavi(F, c, M, 1266, 681)
            c = Cel(krilo.a[:, ::-1][:, :266 - int(o)], 0, 0)
            stavi(F, c, M, 1533 + int(o), 681)
        sv = ease(lin(t, 3.8, 5.0))
        p = M @ np.array([1534, 1190, 1])
        svetlo(F, krug(p[0], p[1], 760 * kam.z / .83, 1.6), (60, 120, 170), .05 + .20 * sv)
        # porodica: hod na trojke, po perspektivi ulice
        z = 5.15 + 1.13 * t
        s, y = 6.65 / z, 1054 + 1596 / z
        x = 1536 - 210 / z * 2.2 * (1 - lin(t, 0, 6.5) * .6)
        f = int(t * FPS / 3) % 8
        if f not in lik:
            c = porodica_hod(f)
            c = osvetli(c, (.74, .66, .66), gore=1.02, dole=.80, rub=[((70, 170, 255), (5, 3), .75), ((70, 170, 255), (-5, 3), .75)])
            lik[f] = (c, odraz(c, 748, .50, 520, 7))
        c, od = lik[f]
        yb = (0, -2, -5, -3)[f % 4]
        for px, py, rx in ((269, 738, 74), (450, 730, 60), (606, 732, 56), (788, 742, 78)):
            senka_pod(F, M, x + (px - 512) * s, y + (py - 748) * s, rx * 1.35 * s, 15 * s, .55)
        stavi(F, od, M, x, y - yb * s, s, (512, 748))
        stavi(F, c, M, x, y + yb * s, s, (512, 748))
        for q in sn[:2]:
            q.crtaj(F, t, 1.0, dy=(kam.cy - 655) * -.62)
        sn[2].crtaj(F, t, dy=(kam.cy - 655) * -1.1)
        F = sjaj(F, 170, .34)
        S.add(boje(F, (1.03, 1.0, 1.0), 1.05, 1.03))
        if i % 12 == 0 and t < 6.3:
            S.dog("korak_sneg", .5 + .3 * (1 - u))
        if i == 90:
            S.dog("vrata")


# ---------- 00:06,5 porodica ide ka nama ----------
TOPLO = dict(boja=(.90, .97, 1.03), rub=[((90, 190, 255), (4, 4), .32), ((90, 190, 255), (-4, 4), .32)])


def prolaz(F, M, cs, t, x0, vx, y, s, red=(0, 1, 2, 3), faza=0, n=3, blur=0.0, alfa=1.0, sidro=(400, 826), sen=.3):
    """Prolaznik koji hoda u profilu: pomeraj po crtežu je jednak dužini koraka, pa stopala ne klize."""
    i = int(t * FPS / n + 1e-6)
    c = cs[red[(i + faza) % len(red)]]
    x = x0 + vx * i * n / FPS
    if vx < 0:
        c = ogledalo(c, sidro[0])
    if sen:
        senka_pod(F, M, x, y, 190 * s, 26 * s, sen)
    return stavi(F, c, M, x, y, s, sidro, blur=blur, alfa=alfa)


@scena("a02", 2.5)
def setnja(S):
    por = svi(list_("porodica_spreda", 2, 2), **TOPLO)
    kese = [  # kesa se njiše oko šake, pa je na svakom crtežu izdvojena posebno
        [(340, 452), (400, 452), (420, 478), (426, 495), (441, 640), (441, 666), (345, 666), (345, 650), (268, 642), (268, 610), (320, 475)],
        [(262, 470), (312, 470), (326, 500), (341, 580), (352, 655), (352, 692), (262, 692), (250, 682), (184, 668), (184, 640), (228, 500)],
        [(295, 450), (340, 450), (363, 472), (379, 540), (395, 625), (395, 667), (300, 667), (300, 653), (223, 642), (223, 618), (270, 470)]]
    ose = [(366, 455), (290, 474), (318, 452)]
    ljudi = svi(list_("prolaznici", 4, 2), (.80, .93, 1.02))
    pr = [bez(c, k) for c, k in zip(por, kese)]
    ke = [isecak(c, k) for c, k in zip(por, kese)]
    pod_ = mutna("bg_topli", 16)
    pr2 = Prah(40, 5)
    for i, t, u in S:
        kam = Kam(1536 + 26 * np.sin(t * .8), 905 - 10 * u, 1500 + 240 * t)      # kamera se povlači ispred njih
        M = kam.m()
        F = pozadina2(pod_, M)
        prolaz(F, M, ljudi, t, 760, 170, 1290, .55, blur=7, sen=.2)
        prolaz(F, M, ljudi, t, 2380, -190, 1330, .60, (4, 5, 6, 7), 1, blur=8, sen=.2)
        pr2.crtaj(F, t)
        # crtež se menja na korak: čuđenje, osmeh, pa dečak nešto ugleda
        q = 0 if t < .98 else 1 if t < 1.62 else 2
        f = int(t * FPS / 2) % 6                                                 # korak traje 12 slika, crtano na dvojke
        yb = (0, 5, 11, 13, 9, 3)[f]
        xb = (1, -1)[int(t * FPS / 12) % 2] * (0, 1.5, 3, 3, 2, 1)[f]
        s = 1.66 + .035 * t
        B = np.array([[s, 0, W / 2 - 768 * s + 20], [0, s, 16 - 34 * u]], np.float64)
        dx = {0: 0, 1: 16, 2: -8}[q]
        ug = 3.4 * np.sin(2 * np.pi * na(t, 2) - .6)
        stavi(F, ke[q], B, ose[q][0] + dx + xb, ose[q][1] - yb, 1, ose[q], rot=ug)
        stavi(F, pr[q], B, dx + xb, -yb, 1, (0, 0))
        F = sjaj(F, 165, .40)
        S.add(boje(F, (1.0, 1.0, 1.03), 1.06, 1.03))
        if i % 12 == 0:
            S.dog("korak", .5)


# ---------- 00:09 atrijum ----------
@scena("a03", 3.0)
def atrijum(S):
    bg, bg2 = podloga("st_atrijum"), podloga("bg_topli")
    ljudi = svi(list_("prolaznici", 4, 2), (.84, .94, 1.02), rub=[((90, 190, 255), (4, 3), .35)])
    lik = {}
    for i, t, u in S:
        if t < 1.25:                                                             # kamera klizi sa zvezde niz jelku
            k = ease(t / 1.25)
            kam = Kam(1530, 430 + 210 * k, 1500 + 90 * k)
            M = kam.m()
            F = pozadina(bg, M)
            treperi(F, "st_atrijum", M, t, 80)
            p = M @ np.array([1512, 92, 1])
            svetlo(F, krug(p[0], p[1], 260, 2.6), (90, 190, 255), .26 + .08 * np.sin(t * 9))
        else:                                                                    # isti prostor, živ: porodica ide ka jelci
            q = t - 1.25
            kam = Kam(1536 + 14 * q, 1050 - 34 * q, 2150 - 95 * q)
            M = kam.m()
            F = pozadina(bg2, M)
            treperi(F, "bg_topli", M, t, 70)
            prolaz(F, M, ljudi, q, 980, 150, 1130, visina(1130) / 800, n=3, sen=.25)
            prolaz(F, M, ljudi, q, 2150, -165, 1175, visina(1175) / 800, (4, 5, 6, 7), 2, sen=.25)
            y = 1590 - 62 * q
            s = visina(y) / 700
            f = int(q * FPS / 3) % 8
            if f not in lik:
                c = osvetli(porodica_hod(f), (.80, .86, .92), rub=[((90, 185, 255), (4, 3), .5), ((90, 185, 255), (-4, 3), .5)])
                lik[f] = (c, odraz(c, 744, .26, 420, 8))
            c, od = lik[f]
            yb = (0, -2, -5, -3)[f % 4]
            for px, py, rx in ((269, 738, 74), (450, 730, 60), (606, 732, 56), (788, 742, 78)):
                senka_pod(F, M, 1500 + (px - 512) * s, y + (py - 746) * s, rx * 1.35 * s, 15 * s, .38)
            stavi(F, od, M, 1500, y - yb * s, s, (512, 744))
            stavi(F, c, M, 1500, y + yb * s, s, (512, 744))
            prolaz(F, M, ljudi, q, 560, 330, 1880, visina(1880) / 800, faza=1, n=3, blur=9, sen=0)
            prolaz(F, M, ljudi, q, 2860, -330, 1900, visina(1900) / 800, (4, 5, 6, 7), 3, n=3, blur=10, sen=0)
            if i % 12 == 6:
                S.dog("korak", .4)
        F = sjaj(F, 170, .36)
        S.add(boje(F, (1.0, 1.0, 1.02), 1.05, 1.03))


# ---------- 00:12 deca trče ----------
@scena("a04", 2.5)
def trce(S):
    cs = list_("deca_trce", 2, 2)
    cs = poravnaj([cs[0], cs[1], cs[2], cs[3]], (980, 60, 1200, 300), dom=130)
    for c, y in zip(cs, (14, 15, 22, 2)):                                        # doskok na istu liniju, let kao što je nacrtano
        c.oy = y
    cs = svi(cs, (.92, .98, 1.04), rub=[((90, 190, 255), (5, 4), .45)])
    od = [odraz(c, 862, .24, 380, 9) for c in cs]
    ljudi = svi(list_("prolaznici", 4, 2), (.86, .95, 1.02))
    a = podloga("st_atrijum").a[760:1330]
    a = cv2.resize(a, None, fx=1.62, fy=1.35, interpolation=cv2.INTER_LINEAR)
    traka = cv2.blur(cv2.GaussianBlur(a, (0, 0), 5), (76, 1))
    traka = np.concatenate([traka, traka[:, ::-1]], 1)                           # neprekinut niz izloga
    pod_ = podloga("bg_topli").a[1240:1728]
    pod_ = cv2.blur(cv2.GaussianBlur(cv2.resize(pod_, None, fx=1.2, fy=.92), (0, 0), 6), (150, 1))
    pod_ = np.concatenate([pod_, pod_[:, ::-1]], 1)
    for i, t, u in S:
        v = 1500 * t - 260 * max(t - 1.7, 0) ** 2
        F = np.zeros((H, W, 3), np.float32)
        x = int(v * .80) % (traka.shape[1] - W)
        F[:770] = traka[:770, x:x + W]
        x = int(v * 1.25) % (pod_.shape[1] - W)
        g = pod_[:310, x:x + W].astype(np.float32)
        F[770:] = g[:310]
        F[762:778] = (F[762:778] + cv2.GaussianBlur(F[740:800], (0, 0), 8)[22:38]) / 2
        E = np.eye(3)[:2]
        for x0, y, s, bl, red, fz in ((700, 850, .60, 3, (0, 1, 2, 3), 0), (2300, 838, .57, 3, (4, 5, 6, 7), 1), (3500, 850, .60, 3, (0, 1, 2, 3), 2)):
            x = x0 - v * .92
            if -300 < x < W + 300:
                stavi(F, ljudi[red[(int(t * 8) + fz) % 4]], E, x, y, s, (400, 826), blur=bl)
        k = int(t * FPS / 3) % 4
        kx = W / 2 - 40 + 70 * np.sin(t * 1.3) + 420 * iz(lin(t, 0, .25)) - 420
        s = 1.06
        for px, rx in ((640, 120), (1130, 150)):
            senka_pod(F, E, kx + (px - 850) * s, 1002, rx * s, 18, .42 if k in (0, 2) else .26)
        stavi(F, od[k], E, kx, 1004, s, (850, 862))
        stavi(F, cs[k], E, kx, 1004, s, (850, 862))
        for x0, y, s2, red, fz in ((5200, 1360, 1.6, (4, 5, 6, 7), 2),):   # neko promakne ispred kamere
            x = x0 - v * 2.9
            if -700 < x < W + 700:
                c = silueta(ljudi[red[int(t * 8 + fz) % 4]], (22, 34, 52))
                stavi(F, c, E, x, y, s2, (400, 826), blur=18)
        F = sjaj(F, 168, .36)
        S.add(boje(F, (1.0, 1.0, 1.03), 1.08, 1.03))
        if i % 6 == 0:
            S.dog("trk_deca", .6)
        if i == 4:
            S.dog("smeh_dece")


# ---------- 00:14,5 izlog: lica se menjaju samo crtežom, ništa se ne krivi ----------
_glow = {}


def sija(F, M, x, y, r, boja=(70, 170, 255), jac=1.0):
    """Mekana svetla mrlja u svetu."""
    if "g" not in _glow:
        yy, xx = np.mgrid[-1:1:96j, -1:1:96j].astype(np.float32)
        _glow["g"] = np.clip(1 - np.hypot(xx, yy), 0, 1) ** 2.2
    kl = tuple(boja)
    if kl not in _glow:
        g = _glow["g"][..., None]
        _glow[kl] = Cel(u8(np.dstack([g * b for b in boja] + [g * 0])))
    return stavi(F, _glow[kl], M, x, y, r / 48, (48, 48), alfa=jac, nacin="dodaj")


SIJ = [(230, 95), (475, 148), (808, 70), (1070, 170), (1268, 168), (1455, 100), (1790, 152), (2238, 80), (2430, 155), (2630, 155), (2920, 55)]


@scena("a05", 5.5)
def izlog(S):
    d = list_("deca_izlog", 3, 2)
    gran = [(535, -30), (535, 290), (515, 385), (500, 480), (497, 610), (503, 900)]
    levo, desno = [(-60, -30)] + gran + [(-60, 900)], gran + [(1100, 900), (1100, -30)]
    zatv = zatvori(d[3], 634, 539, 46, 36, [(606, 531), (622, 541), (642, 544), (664, 536)], uz=(4, -62))
    zatv2 = zatvori(d[2], 688, 566, 52, 36, [(660, 558), (676, 568), (696, 569), (716, 558)], uz=(-46, -14))
    osv = dict(boja=(.90, .97, 1.03), dole=.94, gore=1.03)
    B = [osvetli(isecak(c, levo), **osv) for c in d]
    G = [osvetli(isecak(c, desno), **osv) for c in d + [zatv, zatv2]]
    izl = Cel(pm(cv2.imread(HD + "izlog_prednji.png", cv2.IMREAD_UNCHANGED)))
    izl = osvetli(izl, (.94, .98, 1.02))
    izl_m = Cel(cv2.GaussianBlur(cv2.resize(izl.a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), (0, 0), 4.2), 0, 0, 2.0)
    rod = svi([isecak(list_("porodica_spreda", 2, 2)[3], [(765, -20), (1536, -20), (1536, 900), (765, 900)])], (.84, .93, 1.0))[0]
    ljudi = svi(list_("prolaznici", 4, 2), (.80, .92, 1.0))
    pod_ = mutna("bg_topli", 18)
    r = np.random.default_rng(4)
    gx, gf, gv = r.uniform(-130, 130, 26), r.uniform(0, 1, 26), r.uniform(.25, .5, 26)
    SK = 1.52
    for i, t, u in S:
        k = ease(lin(t, .25, 1.5))
        kam = Kam(2230 - 770 * k + 20 * lin(t, 1.5, 5.5), 1100 - 150 * k + 34 * ease(lin(t, 1.5, 5.5)), 1500 + 900 * k - 330 * ease(lin(t, 1.4, 5.5)))
        M = kam.m()
        F = pozadina2(pod_, kam.m(.8, (1536, 1000)))
        Mb = kam.m(.85, (1536, 1000))
        prolaz(F, Mb, ljudi, t, 300, 170, 1560, .92, blur=9, sen=0)
        prolaz(F, Mb, ljudi, t, 2900, -180, 1600, .95, (4, 5, 6, 7), 1, blur=9, sen=0)
        # roditelji prilaze, van fokusa
        q = lin(t, 2.2, 4.6)
        if t > 1.6:
            f = int(t * FPS / 2) % 6
            stavi(F, rod, Mb, 1980 - 210 * iz(q), 1905 - (0, 3, 8, 10, 7, 2)[f] * (q < 1) + 40 * q, 1.28 + .24 * q, (1030, 830), blur=8 - 2 * q)
        fok = ease(lin(t, .55, 1.25))
        x0, y0 = 1330, 1762
        # deca iskaču u kadar, prvo on pa ona (četiri položaja na dvojke)
        for L, t0, qb in ((B, .29, None), (G, .67, None)):
            j = int((t - t0) * FPS / 2)
            if t < t0:
                continue
            dy = (520, 170, -34, -12, 0)[min(j, 4)]
            if L is B:
                c = 0 if t < 1.5 else 1 if t < 2.0 else 3 if t < 3.0 else 4 if t < 3.62 else 2 if t < 4.7 else 1
            else:
                if t < 1.5:
                    c = 0
                elif t < 2.0:
                    c = 1
                elif t < 2.95:
                    c = 3 if usta3("sestra1", t - 2.05, (.30, .9)) else 6
                elif t < 3.5:
                    c = 4
                elif t < 4.35:
                    c = 2 if usta3("sestra2", t - 3.5, (.30, .9)) else 7
                else:
                    c = 2 if t < 4.8 else 1
            stavi(F, L[c], M, x0, y0 + dy, SK, (500, 870), blur=9 * (1 - fok))
            if j == 2 and int(t * FPS) % 2 == 0:
                S.dog("dlan", .7)
        # zamagljeno staklo od daha
        for (mx, my), t1 in (((1026, 1218), .95), ((1619, 1338), 1.25)):
            a = lin(t, t1, t1 + .3) * (1 - lin(t, t1 + .7, t1 + 1.9))
            if a > 0:
                stavi(F, Cel(_magla(), 0, 0, 2.0), M, mx, my, 1.0, (128, 96), alfa=.42 * a)
        # odsjaj na staklu
        for bx, bw, bj in ((-330, 210, .040), (-70, 60, .034), (1500, 180, .040)):
            x = bx + (kam.cx - 1536) * -.45 + W * .1
            p = np.array([[x + 520, 0], [x + 520 + bw, 0], [x - 120 + bw, H], [x - 120, H]])
            m = np.zeros((H // 4, W // 4), np.uint8)
            cv2.fillConvexPoly(m, np.round(p / 4 * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
            m = cv2.GaussianBlur(m, (0, 0), 3)
            F += cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255 * np.array((235, 240, 250), np.float32) * bj
        # prednji plan: igračke, na početku u fokusu
        Mf = kam.m(1.14, (1536, 1080))
        if fok < 1:
            stavi(F, izl, Mf, 0, 0, 1, (0, 0), alfa=1)
        if fok > 0:
            stavi(F, izl_m, Mf, 0, 0, 1, (0, 0), alfa=fok)
        for n, (x, y) in enumerate(SIJ):
            sija(F, Mf, x, y, 95, (60, 160, 250), .55 + .35 * np.sin(t * 2.6 + n * 1.9))
        for a, b, v in zip(gx, gf, gv):                                          # sneg u staklenoj kugli
            yy = ((b + v * t) % 1) * 300 - 160
            if a * a + yy * yy < 150 ** 2 and yy < 95:
                sija(F, Mf, 1975 + a + 6 * np.sin(t * 2 + b * 9), 1395 + yy, 15, (250, 246, 240), .8 * (1 - .5 * fok))
        F = sjaj(F, 168, .36)
        S.add(boje(F, (1.0, 1.0, 1.03), 1.07, 1.03))


_mg = {}


def _magla():
    if "m" not in _mg:
        yy, xx = np.mgrid[-1:1:96j, -1:1:128j].astype(np.float32)
        r = np.hypot(xx, yy) + .10 * cv2.resize(DIM[:96, :128], (128, 96))
        a = np.clip((.92 - r) / .5, 0, 1) ** .8
        _mg["m"] = u8(np.dstack([a * 246, a * 242, a * 238, a * 255]))
    return _mg["m"]


# ---------- 00:20 roditelji ----------
@scena("a06", 5.0)
def roditelji(S):
    c = list_("otac_majka", 3, 2)
    poravnaj(c[:4], (150, 520, 480, 800))
    mama = [(590, 100), (900, 100), (1040, 900), (470, 900), (490, 560), (555, 482), (598, 440), (585, 300)]
    osv = dict(boja=(.90, .97, 1.03), rub=[((90, 190, 255), (4, 4), .30), ((90, 190, 255), (-4, 4), .30)], dole=.95)
    C = svi(c, **osv)
    MM = {q: isecak(C[q], mama) for q in (0, 3)}
    ljudi = svi(list_("prolaznici", 4, 2), (.80, .92, 1.0))
    pod_ = mutna("bg_topli", 17)
    pr = Prah(46, 12)
    T0 = .95
    for i, t, u in S:
        kam = Kam(1640 - 40 * u, 880, 1330 - 90 * ease(u))
        M = kam.m()
        F = pozadina2(pod_, M)
        treperi(F, "bg_topli", M, t, 26)
        prolaz(F, M, ljudi, t, 900, 120, 1290, .62, blur=8, sen=0)
        prolaz(F, M, ljudi, t, 2420, -150, 1340, .68, (4, 5, 6, 7), 1, blur=9, sen=0)
        pr.crtaj(F, t)
        if t > 3.55:
            q, m = 4, None
        elif T0 <= t < T0 + traje("otac1"):
            q, m = usta3("otac1", t - T0), 3 if 2.2 < t < 2.36 else 0
        else:
            q, m = (3 if .5 < t < .64 or 3.2 < t < 3.33 else 0), 0
        s = 1.36 + .05 * ease(u)
        x, y = W / 2 - 490 * s, H - 850 * s + 26
        B = np.array([[s, 0, x], [0, s, y]], np.float64)
        stavi(F, C[q], B, C[q].ox, C[q].oy)
        if m is not None:
            stavi(F, MM[m], B, MM[m].ox, MM[m].oy)
        F = sjaj(F, 166, .40)
        S.add(boje(F, (1.0, 1.0, 1.03), 1.06, 1.03))


# ---------- 00:25 razglas ----------
@scena("a07", 4.0)
def razglas(S):
    bg = podloga("st_zvucnik")
    C = Cel(np.dstack([bg.a, np.full(bg.a.shape[:2], 255, np.uint8)]))
    yy, xx = np.mgrid[0:1728, 0:3072].astype(np.float32)
    e = np.hypot((xx - 1553) / 424, (yy - 556) / 408)
    m = np.clip((1 - e) * 200, 0, 1)
    levak = Cel(pm(np.dstack([bg.a, u8(m * 255)]))[130:985, 1110:1990], 1110, 130)
    e = np.hypot(xx - 1540, yy - 574)
    kapa = Cel(pm(np.dstack([bg.a, u8(np.clip((76 - e), 0, 1) * 255)]))[480:670, 1440:1640], 1440, 480)
    r = np.random.default_rng(2)
    T0 = .55
    SIJ2 = [(657, 1322), (862, 1183), (1078, 1183), (1608, 1318), (1868, 1588)]
    for i, t, u in S:
        v = nivo("razglas", t - T0) if t > T0 else (.8 if .12 < t < .42 and (i // 2) % 2 else 0)
        kam = Kam(1620 - 110 * ease(u), 800 - 60 * ease(u), 2500 - 640 * ease(u), rot=-1.4 + 1.8 * u)
        M = kam.m()
        F = pozadina(bg, M)
        treperi(F, "st_zvucnik", M, t, 60, seme=5, van=((560, 1080, 1960, 1700), (1900, 0, 3072, 700)))
        # membrana i levak podrhtavaju u ritmu glasa (celi crteži, na dvojke)
        q = min(v, 1.3)
        a = (1 if (i // 2) % 2 else -1)
        stavi(F, levak, M, 1553 + a * q * 1.2, 556 - a * q * .8, 1 + .010 * q, (1553, 556))
        stavi(F, kapa, M, 1540 + a * q * 1.2, 574 - a * q * .8, 1 + .055 * q, (1540, 574))
        for n, (x, y) in enumerate(SIJ2):
            d = 1 if n != 3 else (0 if (i // 3) % 5 == 0 else 1)
            sija(F, M, x, y, 150, (60, 165, 250), (.5 + .28 * np.sin(t * 2.7 + n * 1.7)) * d)
        F = sjaj(F, 172, .32)
        F = potres(F, .8 + 1.6 * q, S.r) if q > .3 else F
        S.add(boje(F, (1.02, 1.0, 1.0), 1.03, 1.03))
        if i == 2:
            S.dog("razglas_klik")


# ---------- 00:29 ljudi zastaju i gledaju gore ----------
@scena("a08", 3.5)
def zastali(S):
    c = list_("gomila", 2, 2)
    c = svi(c, (.86, .95, 1.02), rub=[((90, 190, 255), (4, 4), .34), ((90, 190, 255), (-4, 4), .34)])
    gr = [-60, 268, 446, 682, 872, 1077, 1268, 1700]                             # granice između ljudi
    pr = [[isecak(x, [(gr[k], -60), (gr[k + 1], -60), (gr[k + 1], 920), (gr[k], 920)]) for x in c[:3]] for k in range(7)]
    t1 = [.95, .55, .75, .35, .62, .85, .45]                                     # svako reaguje u svom trenutku
    t2 = [1.9, 1.5, 1.3, 1.65, 1.45, 1.75, 1.2]
    pod_ = mutna("bg_topli", 7)
    ljudi = svi(list_("prolaznici", 4, 2), (.82, .93, 1.0))
    rupe = [(2.30, .09, .35), (2.85, .13, .22), (3.38, .12, .16)]
    for i, t, u in S:
        L = flik(t, rupe)
        kam = Kam(1470 + 120 * ease(u), 1010 - 30 * ease(u), 2120 - 160 * ease(u))
        M = kam.m()
        F = pozadina2(pod_, M)
        treperi(F, "bg_topli", M, t, 40)
        kr = min(t, .8)                                                          # prolaznici usporavaju i stanu
        prolaz(F, M, ljudi, kr, 1000, 150, 1240, visina(1240) / 800, blur=4, sen=.2)
        prolaz(F, M, ljudi, kr, 2260, -160, 1290, visina(1290) / 800, (4, 5, 6, 7), 2, blur=4, sen=.2)
        s, x0, y0 = 1.17, 610, 1600
        for k in range(7):
            q = 0 if t < t1[k] else 1 if t < t2[k] else 2
            senka_pod(F, M, x0 + ((gr[k] + gr[k + 1]) / 2 if 0 < k < 6 else (160 if k == 0 else 1380)) * s, y0 + 842 * s - 838 * s, 120 * s, 18 * s, .35)
            stavi(F, pr[k][q], M, x0, y0, s, (0, 838))
        S_ = F * L if L < 1 else F
        F = S_ + (np.array((26, 14, 12), np.float32) * (1 - L))
        F = sjaj(F, 170, .34)
        S.add(boje(F, (1.0, 1.0, 1.02), 1.04, 1.03))
        if any(abs(t - a) < .5 / FPS for a, _, _ in rupe):
            S.dog("treper", .7)


# ---------- 00:32,5 deca i roditelji: nešto nije u redu ----------
@scena("a09", 2.5)
def nemir(S):
    d = list_("deca_izlog", 3, 2)
    osv = dict(boja=(.90, .95, 1.0), dole=.94)
    D5, D4 = osvetli(d[5], **osv), osvetli(d[4], **osv)
    r = list_("otac_majka", 3, 2)
    R5, R0 = svi([r[5], r[0]], (.90, .95, 1.0), rub=[((90, 190, 255), (4, 4), .30)])
    izl = osvetli(Cel(pm(cv2.imread(HD + "izlog_prednji.png", cv2.IMREAD_UNCHANGED))), (.92, .95, 1.0))
    izl_m = Cel(cv2.GaussianBlur(cv2.resize(izl.a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), (0, 0), 5), 0, 0, 2.0)
    pod_ = mutna("bg_topli", 18)
    rupe = [(.45, .08, .4), (1.0, .10, .3), (1.55, .08, .35), (2.13, .12, .2)]
    for i, t, u in S:
        L = flik(t, rupe)
        if t < 1.25:
            kam = Kam(1420, 985 - 20 * t, 1900 - 160 * t)
            M = kam.m()
            F = pozadina2(pod_, kam.m(.8, (1536, 1000)))
            stavi(F, D4 if t < .25 else D5, M, 1330, 1762, 1.52, (500, 870))
            Mf = kam.m(1.14, (1536, 1080))
            stavi(F, izl_m, Mf, 0, 0, 1, (0, 0))
            for n, (x, y) in enumerate(SIJ):
                sija(F, Mf, x, y, 95, (60, 160, 250), .7 * L)
        else:
            q = t - 1.25
            kam = Kam(1600, 860, 1250 - 60 * q)
            M = kam.m()
            F = pozadina2(pod_, M)
            s = 1.40 + .04 * q
            B = np.array([[s, 0, W / 2 - 490 * s], [0, s, H - 850 * s + 26]], np.float64)
            c = R0 if q < .17 else R5
            stavi(F, c, B, c.ox, c.oy)
        F = F * L + np.array((26, 14, 12), np.float32) * (1 - L)
        F = sjaj(F, 168, .36)
        S.add(boje(F, (1.0, 1.0, 1.02), 1.02, 1.04))
        if any(abs(t - a) < .5 / FPS for a, _, _ in rupe):
            S.dog("treper", .8)


# ---------- 00:35 otac grabi decu ----------
def trka(F, M, cs, t, x0, vx, y, s, faza=0, n=2, blur=0.0, sen=.3, alfa=1.0):
    """Gomila u trku (četiri faze), klizi za dužinu koraka."""
    i = int(t * FPS / n + 1e-6)
    x = x0 + vx * i * n / FPS
    if sen:
        for k in (170, 430, 600, 840, 1060, 1330):
            senka_pod(F, M, x + (k - 768) * s, y, 110 * s, 14 * s, sen)
    return stavi(F, cs[(i + faza) % 4], M, x, y, s, (768, 760), blur=blur, alfa=alfa)


@scena("a10", 5.5)
def grabi(S):
    c = list_("otac_hvata", 2, 2)
    c = [vezi(c[0], (572, 421), .30, 73, obris=5, senka=.2, ispred=saka(c[0], 500, 404, 574, 472, 551)),
         vezi(c[1], (447, 421), .30, 73, obris=5, senka=.2, ispred=saka(c[1], 378, 404, 452, 472, 428)), c[2], c[3]]
    zec_p = [(190, 528), (398, 528), (398, 800), (190, 800)]
    osv = dict(boja=(.86, .92, .98), rub=[((90, 180, 255), (4, 4), .36), ((90, 180, 255), (-4, 4), .36)], dole=.92)
    C = svi([c[0], c[1], bez(c[2], zec_p), c[3]], **osv)
    zec = osvetli(list_("rekviziti", 3, 2)[2], **osv)                             # isti zec kao na kraju čina (crvena mašna)
    P = svi(list_("panika", 2, 2), (.74, .82, .88))
    P1 = [isecak(p, [(-40, 0), (345, 0), (300, 900), (-40, 900)]) for p in P]
    P2 = [isecak(p, [(980, 0), (1600, 0), (1600, 900), (960, 900)]) for p in P]
    pod_ = mutna("bg_topli", 9)
    A, B_, C_ = .35, 2.25, 3.80
    da, db, dc = traje("otac2a"), traje("otac2b"), traje("otac2c")
    rupe = [(.5, .08, .4), (1.2, .06, .5), (1.95, .12, .3), (2.9, .07, .45), (3.5, .1, .3), (4.17, .08, .4), (4.75, .14, .22), (5.30, .2, .12)]
    for i, t, u in S:
        L = flik(t, rupe)
        k = ease(lin(t, 0, 2.2))
        kam = Kam(1500 + 16 * np.sin(t * 5), 1262 + 14 * k + 8 * np.sin(t * 7.3), 1720 - 150 * k + 120 * ease(lin(t, 3.6, 4.4)))
        M = kam.m()
        F = pozadina2(pod_, M)
        trka(F, M, P, t, 3300, -760, 1330, visina(1330) / 640, blur=5, sen=.2)
        trka(F, M, P, t, 5300, -820, 1420, visina(1420) / 640, 2, blur=5, sen=.2)
        s, y = 1.02, 1690
        if t < A + .02:
            q = 0
        elif t < A + da:
            q = 1 if usta3("otac2a", t - A, (.28, .9)) else 0
        elif t < B_ - .08:
            q = 0
        elif t < C_:
            q = 2
        else:
            q = 3
        x = 1500
        raz = 0
        if q == 3:                                                               # trgne ih i odnese iz kadra: dva crteža zamaha, pa razmaz
            g = t - C_
            j = int(g * FPS / 2)
            dx = (0, 18, 74, 210, 460, 850, 1400, 2100, 2900)
            x += dx[min(j, 8)]
            y -= (0, 4, 18, 10, 26, 12, 24, 8, 0)[min(j, 8)]
            raz = (0, 0, 24, 60, 120, 190, 260, 300, 300)[min(j, 8)]
            for px in (290, 700, 1190):
                senka_pod(F, M, x + (px - 760) * s, 1690, 150 * s, 20 * s, .38)
        else:
            for px in (500, 740, 1140):
                senka_pod(F, M, x + (px - 760) * s, y - 4, (110 if px != 740 else 210) * s, 22 * s, .42)
        d = (0, 1.2, 0, -1.2)[(i // 3) % 4] if q < 2 else 0                      # stisak: jedva primetno cimanje
        if raz:                                                                  # razmaz u pravcu trčanja
            for z, al in ((-1.0, .16), (-.72, .24), (-.45, .36), (-.2, .55)):
                stavi(F, C[q], M, x + z * raz * 1.5, y, s, (760, 800), alfa=al, blur=2 + raz / 26)
        if raz < 200:
            stavi(F, C[q], M, x + d, y, s, (760, 800), blur=raz / 60, alfa=1 - .35 * min(raz / 190, 1))
        if q >= 2:                                                               # zec pada: ceo crtež se okreće dok leti, pa legne
            g = na(t - (B_ - .08), 2)
            h = min(g / .42, 1)
            zy = 1548 + 100 * h ** 2 - (16 * np.sin(np.pi * lin(g, .42, .62)) if g > .42 else 0)
            zx, zr, zk = 1500 + (290 - 760) * s - 26 * h, 24 - 74 * h - 14 * lin(g, .42, .6), 1 - .46 * ease(lin(g, .30, .46))
            senka_pod(F, M, zx, 1690, 120 * (.5 + .5 * h), 15, .45 * h)
            cz, sz = np.cos(np.deg2rad(zr)) * .36, np.sin(np.deg2rad(zr)) * .36
            T = np.array([[cz, -sz, zx - cz * 500 + sz * 420], [sz * zk, cz * zk, zy - sz * zk * 500 - cz * zk * 420]])
            stavi(F, zec, spoj(M, T), zec.ox, zec.oy)
            if i == int((B_ - .08 + .42) * FPS):
                S.dog("plis", .6)
        if t < .8:                                                               # neko protrči tik ispred kamere
            trka(F, M, P1, t, 3300, -3600, 2190, 2.3, 1, blur=16, sen=0)
        if 4.0 < t:
            trka(F, M, P2, t - 4.0, 2900, -3000, 2190, 2.3, 1, blur=16, sen=0)
        F = F * L + np.array((24, 13, 12), np.float32) * (1 - L)
        F = sjaj(F, 170, .32)
        F = potres(F, 1.6, S.r)
        S.add(boje(F, (1.01, 1.0, 1.0), 1.0, 1.05))
        if any(abs(t - a) < .5 / FPS for a, _, _ in rupe):
            S.dog("treper", .8)
        if i == int(C_ * FPS):
            S.dog("trzaj")
        if i % 5 == 0:
            S.dog("trk", .5)


# ---------- 00:40,5 zec ostaje na podu ----------
RUKA = np.float32([(-40, -40), (737, -40), (768, 111), (805, 123), (1014, 135), (1106, 154), (1189, 209), (1198, 270), (1244, 264), (1352, 326), (1536, 362),
                   (1659, 415), (1720, 501), (1812, 584), (1816, 644), (1860, 672), (1970, 692), (2002, 694), (2060, 672), (2148, 676), (2156, 688), (2144, 706),
                   (2090, 720), (2150, 742), (2184, 752), (2180, 772), (2160, 780), (2092, 770), (2128, 832), (2172, 864), (2156, 884), (2132, 882), (2060, 856),
                   (1992, 848), (1976, 868), (2020, 928), (2066, 1000), (2048, 1018), (2024, 1010), (1970, 950), (1916, 906), (1870, 902), (1856, 922),
                   (1840, 986), (1808, 1034), (1784, 1042), (1762, 1032), (1784, 960), (1786, 908), (1764, 850), (1745, 808), (1705, 823), (1536, 768), (1352, 716),
                   (1229, 639), (1177, 633), (1137, 654), (1014, 664), (783, 664), (722, 608), (614, 584), (584, 547), (476, 599), (-40, 385)])
KAPUT = np.float32([(-40, 600), (45, 716), (184, 1038), (307, 1376), (322, 1453), (461, 1591), (640, 1800), (-40, 1800)])


def slojevi_ruke():
    """Naslikan kadar razdvojen na ruku, zeca i čist pod ispod njih."""
    if "ruka" in _kes2:
        return _kes2["ruka"]
    a = podloga("st_ruka_zeka").a
    k = 2
    s = cv2.resize(a, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)
    h, w = s.shape[:2]
    # ruka: mnogougao, a ivicu dotera GrabCut u uskom pojasu
    def maska(polis, bg=None):
        m = np.zeros((h, w), np.uint8)
        for p in polis:
            cv2.fillPoly(m, [np.round(p / k * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        m = (m > 127).astype(np.uint8)
        g = np.where(cv2.erode(m, np.ones((17, 17), np.uint8)), 1, np.where(cv2.dilate(m, np.ones((13, 13), np.uint8)), np.where(m, 3, 2), 0)).astype(np.uint8)
        g[:, :3] = np.where(m[:, :3], 1, g[:, :3])
        cv2.grabCut(s, g, None, np.zeros((1, 65)), np.zeros((1, 65)), 2, cv2.GC_INIT_WITH_MASK)
        q = ((g == 1) | (g == 3)).astype(np.uint8)
        return cv2.medianBlur(q, 5)
    mr = maska([RUKA, KAPUT])
    yy, xx = np.mgrid[0:h, 0:w]
    f = s.astype(np.int16)
    sat = f.max(-1) - f.min(-1)
    kut = (xx > 925) & (yy > 365) & ~((xx < 1100) & (yy < 505)) & ~((xx < 1200) & (yy < 500))
    g = np.zeros((h, w), np.uint8)
    g[kut] = 2
    g[kut & (sat < 52) & (f.max(-1) > 120)] = 3
    g[(np.hypot(xx - 1235, yy - 640) < 75) | (np.hypot(xx - 1100, yy - 680) < 40)] = 1
    cv2.grabCut(s, g, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
    mz = cv2.morphologyEx(((g == 1) | (g == 3)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    _, l, st, _ = cv2.connectedComponentsWithStats(mz)
    mz = cv2.dilate((l == 1 + np.argmax(st[1:, 4])).astype(np.uint8), np.ones((3, 3), np.uint8))
    rupa = cv2.dilate(mr, np.ones((41, 41), np.uint8)) | cv2.dilate(mz, np.ones((15, 15), np.uint8))
    n = 8
    mali = cv2.resize(s, (w // n, h // n), interpolation=cv2.INTER_AREA)
    pun = cv2.inpaint(mali, cv2.resize(rupa, (w // n, h // n), interpolation=cv2.INTER_NEAREST), 7, cv2.INPAINT_TELEA)
    pun = cv2.GaussianBlur(cv2.resize(pun, (w, h), interpolation=cv2.INTER_CUBIC), (0, 0), 8).astype(np.float32)
    tr = cv2.GaussianBlur(s[560:850, 210:760].astype(np.float32), (0, 0), 3)      # iste zlatne trake kao na ostatku poda
    tr = np.concatenate([tr, tr[:, ::-1], tr], 1)
    tr = cv2.resize(tr, (w, h), interpolation=cv2.INTER_LINEAR)
    tr = tr - cv2.GaussianBlur(tr, (0, 0), 90)
    al = cv2.GaussianBlur(rupa.astype(np.float32), (0, 0), 6)[..., None]
    pod_ = u8(s * (1 - al) + (pun + tr * .6) * al)
    def sloj(m):
        A = cv2.resize(cv2.GaussianBlur(m.astype(np.float32), (0, 0), .9), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR)
        return Cel(pm(np.dstack([a, u8(np.clip((A - .2) / .6, 0, 1) * 255)])))
    zec = vezi(sloj(mz), (2472, 1287), 1.08, 9, osa=(385, 360), okreni=True, boja=(.94, .95, 1.0))
    _kes2["ruka"] = (Cel(pod_, 0, 0, 2.0), sloj(mr), zec)
    return _kes2["ruka"]


_kes2 = {}


@scena("a11", 2.0)
def zec_na_podu(S):
    pod_, ruka, zec = slojevi_ruke()
    P = list_("panika", 2, 2)
    noge_ = [silueta(isecak(p, [(-40, 470), (1600, 470), (1600, 900), (-40, 900)]), (26, 30, 44)) for p in P]
    rupe = [(.35, .06, .4), (.90, .1, .25), (1.45, .55, .10)]
    for i, t, u in S:
        L = flik(t, rupe)
        pov = lin(t, .42, .86)
        j = int(pov * 6)                                                         # ruka biva povučena: šest položaja na dvojke
        dx, dy = ((0, 0), (-60, -26), (-230, -110), (-620, -290), (-1230, -540), (-2100, -900), (-3000, -1300))[j]
        if j == 0:
            d = int(t * FPS / 3) % 3
            dx, dy = (0, 9, 4)[d], (0, 5, 8)[d]
        kam = Kam(1930 + 210 * ease(lin(t, .4, 1.7)), 1120 + 70 * ease(lin(t, .4, 1.7)), 2060 - 330 * ease(lin(t, .3, 2.0)), rot=-2.2 + 3.0 * ease(u))
        M = kam.m()
        F = pozadina2(pod_, M)
        stavi(F, Cel(zec.a, 0, 0), M, 24, 34, 1, (0, 0), alfa=.34, blur=16, nacin="senka")
        stavi(F, zec, M, 0, 0, 1, (0, 0))
        stavi(F, ruka, M, dx + 30, dy + 46, 1, (0, 0), alfa=.30, blur=22, nacin="senka")
        stavi(F, ruka, M, dx, dy, 1, (0, 0), blur=(0, 0, 3, 8, 12, 14, 14)[j])
        trka(F, M, noge_, t, 5650, -2300, 1100, 3.4, 1, n=2, blur=13, sen=0)      # nečije noge protrče
        F = F * L + np.array((26, 14, 12), np.float32) * (1 - L)
        F = sjaj(F, 176, .28)
        F = potres(F, 2.0, S.r)
        S.add(boje(F, (1.02, 1.0, .99), .96, 1.05))
        if any(abs(t - a) < .5 / FPS for a, _, _ in rupe):
            S.dog("treper", .8)
        if i == int(.42 * FPS):
            S.dog("trzaj")


# ---------- 00:42,5 porodica beži ----------
_bg = {}
BDEL = {
    "m": ([(200, 341), (337, 341), (346, 640), (346, 840), (50, 840), (50, 470), (150, 400)], 270),
    "b": ([(376, 503), (536, 503), (548, 840), (366, 840)], 457),
    "g": ([(566, 588), (762, 588), (762, 840), (560, 840)], 655),
    "o": ([(784, 374), (952, 374), (952, 840), (772, 840)], 866),
}


def porodica_beg(faza, osvrt=False):
    """Šest crteža trka s leđa; svako ima svoju nogu u vazduhu."""
    kl = (faza % 6, osvrt)
    if kl in _bg:
        return _bg[kl]
    if "cs" not in _bg:
        _bg["cs"] = poravnaj(list_("beg_ledja", 3, 2), (790, 50, 960, 340), dom=130)
    cs = _bg["cs"]
    red = (2, 0, 1)
    pom = dict(m=0, b=3, g=0, o=3)
    L = []
    for k in "mbgo":
        f = (faza + pom[k]) % 6
        pol, osa = BDEL[k]
        q = red[f % 3] + (3 if osvrt and k == "b" else 0)
        c = isecak(cs[q], pol)
        L.append(ogledalo(c, osa) if f >= 3 else c)
    gore = bez(cs[3 if osvrt else 0], *[BDEL[k][0] for k in "mbgo"])
    _bg[kl] = slozi(L + [gore])
    return _bg[kl]


@scena("a12", 2.5)
def bekstvo(S):
    bg = podloga("bg_topli")
    osv = dict(boja=(.72, .74, .78), rub=[((90, 180, 255), (5, 3), .55), ((90, 180, 255), (-5, 3), .55)], dole=.86)
    lik = {}
    P = svi(list_("panika", 2, 2), (.62, .68, .74))
    rupe = [(.25, .07, .4), (.80, .08, .35), (1.40, .12, .22), (2.05, .45, .08)]
    for i, t, u in S:
        L = flik(t, rupe)
        z = 3.9 + 2.7 * t
        y = 870 + 1.5 * 2660 / z
        s = 2660 / z * 1.75 / 745
        kam = Kam(1536 + 24 * np.sin(t * 6), 1130 - 120 * ease(u), 2250 - 520 * ease(u), rot=.8 * np.sin(t * 5))
        M = kam.m()
        F = pozadina(bg, M)
        treperi(F, "bg_topli", M, t, 50 * L)
        trka(F, M, P, t, 3500, -700, 1180, visina(1180) / 640, sen=.22)
        trka(F, M, P, t, 2100, -620, 1120, visina(1120) / 640, 2, sen=.22)
        f = int(t * FPS / 2) % 6
        o = t > .95
        if (f, o) not in lik:
            c = osvetli(porodica_beg(f, o), **osv)
            lik[(f, o)] = (c, odraz(c, 795, .24, 420, 8))
        c, od = lik[(f, o)]
        yb = (0, -8, -30, 0, -8, -30)[f]
        x = 1500 + 40 * u
        for px, rx in ((255, 90), (457, 70), (655, 66), (866, 95)):
            senka_pod(F, M, x + (px - 520) * s, y - 6 * s, rx * 1.3 * s * (1 + yb / 90), 16 * s, .42)
        stavi(F, od, M, x, y - yb * s, s, (520, 795))
        stavi(F, c, M, x, y + yb * s, s, (520, 795))
        F = F * L + np.array((24, 13, 12), np.float32) * (1 - L)
        F = sjaj(F, 170, .34)
        F = potres(F, 3.4, S.r)
        S.add(boje(F, (1.02, 1.0, .99), .98, 1.06))
        if any(abs(t - a) < .5 / FPS for a, _, _ in rupe):
            S.dog("treper", .9)
        if i % 6 == 0:
            S.dog("trk", .8)
