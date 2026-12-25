"""Čin I · 03:12–04:30 — traka puca, sirene, harpuni i helikopter, „Vratite se!", inspektor. Na kraju naslov."""
from motor import *
from PIL import Image, ImageDraw, ImageFont
from s1 import sija, TOPLO
from s2 import CRV, HLAD, mrak, magla, Iskre, blesak, Krhotine, banda, lezeci, Suze
from s3 import LIK, SREDNJI, CRNI, B, crtaj, sirena

PLV = (238, 206, 176)                                                            # hladno svetlo kroz rupu u krovu
I0 = np.array([[1, 0, 0], [0, 1, 0]], float)
TIHO = dict(boja=(.88, .77, .72), sat=.86, rub=[(PLV, (-6, 5), .85), (CRV, (6, 3), .50)], dole=.84)
FJ = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def tekst(txt, font, vel, razmak=0):
    """Natpis kao maska 0-1."""
    f = ImageFont.truetype(font, vel)
    w = int(sum(f.getlength(c) + razmak for c in txt)) + 20
    im = Image.new("L", (w, int(vel * 1.5)), 0)
    d, x = ImageDraw.Draw(im), 6.0
    for c in txt:
        d.text((x, vel * .15), c, 255, font=f)
        x += f.getlength(c) + razmak
    return np.asarray(im, np.float32) / 255


def upisi(F, m, x, y, boja, alfa=1.0):
    h, w = m.shape
    x, y = int(x), int(y)
    if x < 0 or y < 0 or x + w > W or y + h > H:
        return F
    k = m[..., None] * alfa
    F[y:y + h, x:x + w] = F[y:y + h, x:x + w] * (1 - k) + np.array(boja, np.float32) * k
    return F


class Vrtlog:
    """Sneg u dubinu: iz jedne tačke ka nama (smer=1) ili od nas ka toj tački (smer=-1)."""

    def __init__(self, n, seme, brz=(.16, .34), vel=(1.1, 2.8), uvij=.6, r0=40, r1=1500, sp=1.0):
        r = np.random.default_rng(seme)
        self.a, self.f, self.v, self.s = r.uniform(0, 6.283, n), r.uniform(0, 1, n), r.uniform(*brz, n), r.uniform(*vel, n)
        self.u, self.r0, self.r1, self.sp = uvij, r0, r1, sp

    def crtaj(self, F, t, x, y, smer=1, jac=.85, boja=(250, 240, 236)):
        q = (self.f + self.v * t) % 1
        p = q if smer > 0 else 1 - q
        r = self.r0 + (self.r1 - self.r0) * p ** 2.0
        a = self.a + self.u * p
        X, Y, s = x + np.cos(a) * r, y + np.sin(a) * r * self.sp, self.s * (.55 + 3.4 * p ** 2)
        al = np.clip(q * 7, 0, 1) * np.clip((1 - q) * 9, 0, 1) * 255
        A, C = np.zeros((H, W), np.uint8), np.zeros((H // 4, W // 4), np.uint8)
        for a_, b, c, d in zip(X, Y, s, al):
            if not (-60 < a_ < W + 60 and -60 < b < H + 60):
                continue
            if c < 4.5:
                cv2.circle(A, (int(a_ * 8), int(b * 8)), max(int(c * 8), 7), int(d), -1, cv2.LINE_AA, 3)
            else:
                cv2.circle(C, (int(a_ * 2), int(b * 2)), int(c * 2), int(d * .7), -1, cv2.LINE_AA, 3)
        C = cv2.resize(cv2.GaussianBlur(C, (0, 0), 1.5), (W, H), interpolation=cv2.INTER_LINEAR)
        m = np.maximum(A, C).astype(np.float32)[..., None] * (jac / 255)
        F *= 1 - m
        F += m * np.array(boja, np.float32)
        return F


def uze(F, a, b, da, db, boja=(74, 66, 66), sv=(168, 150, 140), tr=0.0):
    """Uže od a (daleko) do b (blizu); tr je treperenje posle zatezanja (px)."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    n = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1)
    u = np.linspace(0, 1, 13)[:, None]
    p = a + d * u + n * np.sin(u * np.pi) * tr
    w = (da + (db - da) * u) / 2
    P = np.round(np.vstack([p + n * w, (p - n * w)[::-1]]) * 8).astype(np.int32)
    cv2.fillPoly(F, [P], boja, cv2.LINE_AA, 3)
    P = np.round(np.vstack([p + n * w * .75, (p + n * w * .2)[::-1]]) * 8).astype(np.int32)
    cv2.fillPoly(F, [P], sv, cv2.LINE_AA, 3)
    return F


def lampa(F, x, y, dx, dy, w, jac, t, s=1.0):
    """Baterijska lampa: snop kroz dim i jako jezgro."""
    d = .45 + .75 * dim(t, (20, -6), 1.4, 1.3)[::4, ::4][:H // 4, :W // 4]
    svetlo(F, snop(x, y, x + dx, y + dy, 8 * s, w) * d, (232, 222, 204), jac)
    svetlo(F, krug(x, y, 120 * s, 2.4), (240, 236, 226), .9 * jac + .25)
    return F


def linije(F, x, y, n, r, r0=(520, 760), boja=(236, 214, 196), jac=.5):
    """Crtane linije ka jednoj tački (krik)."""
    m = np.zeros((H, W), np.uint8)
    for a in r.uniform(0, 6.283, n):
        q, w = r.uniform(*r0), r.uniform(.004, .016)
        P = [(x + np.cos(a) * q, y + np.sin(a) * q * .8)] + [(x + np.cos(a + e) * 1700, y + np.sin(a + e) * 1700) for e in (-w, w)]
        cv2.fillPoly(m, [np.round(np.array(P) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
    m = m.astype(np.float32)[..., None] / 255 * jac
    F *= 1 - m
    F += m * np.array(boja, np.float32)
    return F


# ---------- 03:12 traka se vraća, porodica nestaje ----------
def snimak(ime, n):
    """n slika ranije snimljene scene, unazad (iz gotovog kadra, a u probi iz poslednje probe)."""
    p = D + f"role/{ime}.mkv"
    if os.path.exists(p):
        N = json.load(open(D + f"role/{ime}.json"))["n"]
        k = max((N - 6) // n, 1)
        a = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", f"select=not(mod(n\\,{k})),scale=960:540", "-fps_mode", "passthrough", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], capture_output=True).stdout
        a = np.frombuffer(a, np.uint8).reshape(-1, 540, 960, 3)[:n][::-1]
        return [cv2.resize(x, (W, H), interpolation=cv2.INTER_LINEAR) for x in a]
    L = [cv2.imread(D + f"proba/{ime}_{j}.png") for j in (3, 2, 1)]
    L = [x for x in L if x is not None] or [np.zeros((H, W, 3), np.uint8)]
    return [L[min(j * len(L) // n, len(L) - 1)] for j in range(n)]


def crveni_sum(F, r, jac):
    """Crveni šum preko slike (bez paljenja celog kadra)."""
    n = cv2.resize(r.random((H // 4, W // 6)).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
    p = cv2.resize(r.random((27, 1)).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
    k = np.clip((n - (1 - .75 * jac)) * 3, 0, 1) * (.35 + .65 * p)
    F *= (1 - .5 * jac)
    F += k[..., None] * np.array((36, 26, 190), np.float32) * jac
    return F


NIZ = [("b14", 11), ("b13", 9), ("b12", 9), ("b10", 9), ("b07", 8), ("a22", 7), ("a16", 7), ("a10", 6), ("a05", 5), ("a03", 4)]


@scena("c01", 9.0)
def traka(S):
    R0, R1 = .5, 3.6
    L = []
    for ime, n in NIZ:
        L += snimak(ime, n)
    c = list_("porodica_spreda", 2, 2)[1]
    P = {"otac": [(150, -20), (600, -20), (600, 430), (592, 472), (575, 490), (548, 506), (522, 500), (520, 900), (150, 900)],
         "majka": [(968, 40), (1290, 40), (1290, 900), (985, 900), (985, 545), (1008, 520), (972, 508), (964, 450)],
         "seka": [(592, 320), (775, 320), (775, 470), (762, 572), (752, 604), (752, 900), (560, 900), (560, 560), (536, 512), (548, 506), (592, 482)]}
    PR = {k: osvetli(isecak(c, v), **TOPLO) for k, v in P.items()}
    DE = osvetli(bez(c, *P.values()), **TOPLO)
    DEt = osvetli(bez(c, *P.values()), (.62, .52, .50), sat=.6, rub=[(PLV, (0, 6), .7)], dole=.8)
    nest = (("otac", 4.55), ("majka", 5.12), ("seka", 5.72))
    top_, hla = mutna("bg_topli", 9), mutna("bg_mrak", 9)
    o = podloga("st_oko")
    rew, pau = tekst("REW ◀◀", FM, 44, 3), tekst("PAUSE ❚❚", FM, 44, 3)
    K0 = 6.45
    for i, t, u in S:
        if t < R1:                                                               # šum, pa premotavanje unazad
            j = min(int(max(t - R0, 0) * FPS), len(L) - 1)
            F = L[j].astype(np.float32).copy()
            if t < R0:
                F = crveni_sum(F, S.r, .35 + .65 * np.sin(np.pi * min(t / R0, 1)))
            A = u8(F)
            gr = 0 if t < R0 else 1
            F = vhs(tear(A, 46, 4, 90, S.r), t * (1 + 2 * gr), S.r, .9, prat=(t * 1.7) % 1.2)
            for k in range(3):                                                   # pruge brzog premotavanja
                y = int(((.17 + .33 * k - t * .9) % 1.0) * H)
                h = S.r.integers(14, 40)
                n = (S.r.random((h, W // 6)) * 190).astype(np.uint8)
                a, b = max(y, 0), min(y + h, H)
                if b > a:
                    F[a:b] = F[a:b] * .35 + cv2.resize(n[:b - a], (W, b - a), interpolation=cv2.INTER_NEAREST)[..., None] * .75
            if t >= R0:
                upisi(F, rew, 96, 72, (236, 240, 236), .92)
                sek = max(7800 - int((t - R0) * 2380), 24)
                upisi(F, tekst(f"{sek // 3600:d}:{sek // 60 % 60:02d}:{sek % 60:02d}", FM, 44, 3), W - 380, 72, (236, 240, 236), .92)
            S.add(F)
            if i == 0:
                S.dog("traka_puca")
            if i == round(R0 * FPS):
                S.dog("premotavanje")
        elif t < K0:                                                             # zaustavljena slika: jedan po jedan nestaju
            q = t - R1
            g = sum(ease(lin(t, a, a + .30)) for _, a in nest) / 3
            kam = Kam(1536, 1010, 1900 - 80 * ease(q / 2.8))
            M = kam.m()
            F = pozadina2(top_, M) * (1 - g) + pozadina2(hla, M) * 1.3 * g
            X, Y, s = 1536 - (725 - 768) * .95, 1470, .95
            senka_pod(F, M, X + (870 - 768) * s, Y, 100, 14, .4)
            for ime, a in nest:
                w = t - a
                dx = {"otac": 440, "majka": 1100, "seka": 660}[ime]
                if w < 0:
                    senka_pod(F, M, X + (dx - 768) * s, Y, 120, 15, .4)
                    stavi(F, PR[ime], M, X, Y, s, (768, 832))
                elif w < .30:                                                    # osoba postane šum, pa se skupi u crtu
                    m = np.zeros((H, W, 3), np.float32)
                    stavi(m, silueta(PR[ime], (255, 255, 255)), M, X, Y, s, (768, 832))
                    n = cv2.resize(S.r.random((H // 4, W // 7)).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)[..., None]
                    sum_ = n * np.array((60, 40, 235), np.float32) + (n > .86) * 120
                    if w > .15:
                        ys = np.where(m[..., 0].max(1) > 20)[0]
                        yc = (ys[0] + ys[-1]) / 2 if len(ys) else H / 2
                        kk = max(1 - (w - .15) / .15, .02)
                        T = np.array([[1, 0, 0], [0, kk, yc * (1 - kk)]])
                        m = cv2.warpAffine(m, T, (W, H))
                        sum_ = sum_ * .5 + 130
                    F = F * (1 - m / 255) + sum_ * m / 255
            stavi(F, DE, M, X, Y, s, (768, 832), alfa=1.0)
            if g > 0:
                stavi(F, DEt, M, X, Y, s, (768, 832), alfa=g)
            z = max([1 - (t - a) / .22 for _, a in nest if 0 <= t - a < .22] + [0])
            A = u8(F * VIN)
            if z:
                A = u8(tear(A, int(60 + 120 * z), 5, 60, S.r))
            F = vhs(A, t, S.r, .45 + .5 * z, prat=.86 + .01 * np.sin(t * 40))
            upisi(F, pau, 96, 72, (236, 240, 236), .92 if int(t * 2.4) % 2 == 0 else .25)
            S.add(F, vin=False)
            if i == round(R1 * FPS):
                S.dog("pauza")
            for _, a in nest:
                if i == round(a * FPS):
                    S.dog("nestaje")
        else:                                                                    # oko: vidi sirene
            q = t - K0
            k = ease(q / 2.55)
            kam = Kam(1535, 868, 2350 - 900 * k ** 1.2, rot=-2 + 2 * k)
            M = kam.m()
            F = pozadina(o, M)
            F = boje(F, (1.12, .86, .74), .55 + .1 * k, 1.05) * (.42 + .40 * lin(q, 0, .5))
            for f, (x0, bo) in enumerate((((-300, 900)), ((W + 300, 700)))):     # crveno i belo svetlo klizi preko lica
                pass
            p1, p2 = sirena(t * .92), sirena(t * .92, 2.1)
            svetlo(F, krug(W * (1.15 - .9 * ((t * .86) % 1)), H * .4, 760, 1.4), (40, 30, 225), .55 * p1)
            svetlo(F, krug(-W * .1, H * .3, 1000, 1.4), PLV, .16 + .22 * p2)
            pc = M @ np.array([1535, 870, 1])
            for x_, b_, p_ in ((-62, (70, 60, 250), p1), (58, (250, 226, 206), p2)):
                sk = kam.m()[0, 0]
                cv2.ellipse(F, (int(pc[0] + x_ * sk), int(pc[1] - 104 * sk)), (int(34 * sk), int(20 * sk)), -8, 0, 360, tuple(v * (.35 + .65 * p_) for v in b_), -1, cv2.LINE_AA)
            F = sjaj(F, 172, .34)
            z = max(1 - q / .35, 0)
            F = boje(F, (1.03, 1.0, 1.0), 1.0, 1.08)
            if z:
                A = u8(F * VIN)
                F = vhs(glic(A, A, .5 * z, S.r), t, S.r, z)
            S.add(potres(F, 1.0, S.r), vin=z == 0)
            if i == round(K0 * FPS):
                S.dog("glic", .7)
                S.dog("sirene_ulaz")


# ---------- 03:21 spolja: sneg, sirene ----------
ROT = [(240, 1080, 0.0, 1.0), (577, 1093, 1.1, .8), (2554, 1104, 2.0, .8), (2961, 1099, 3.0, 1.0)]
FAR = [(403, 1250), (560, 1241), (751, 1204), (823, 1204), (2290, 1213), (2408, 1210)]
VID = ((540, 598, 298), (457, 543, 305), (428, 503, 318), (412, 480, 314))        # sredina kacige i lampa po fazama trka


def _pramen():
    a = cv2.resize(DIM[:256, :256], (256, 256)).astype(np.float32)
    yy, xx = np.mgrid[-1:1:256j, -1:1:256j]
    k = np.clip(1 - np.hypot(xx, yy), 0, 1) ** 1.1 * np.clip((a - a.min()) / (a.max() - a.min()) * 1.5 - .1, 0, 1)
    b = np.zeros((256, 256, 4), np.uint8)
    b[..., :3] = u8(np.clip(k, 0, 1)[..., None] * np.array((122, 104, 100), np.float32))
    b[..., 3] = u8(np.clip(k, 0, 1) * 255)
    return Cel(b)


@scena("c02", 7.0)
def spolja(S):
    bg = podloga("bg_policija")
    P = [osvetli(x, (.70, .60, .55), sat=.8, rub=[(CRV, (-6, 3), .9), (PLV, (3, 5), .5)], dole=.85) for x in list_("policija_harpun", 4, 2)[:4]]
    Pm = [ogledalo(x, 384) for x in P]
    pr = _pramen()
    r = np.random.default_rng(8)
    dimovi = [(k * .42, r.uniform(-60, 60), r.uniform(.8, 1.3), r.uniform(0, 360)) for k in range(24)]
    s1_, s2_, s3_ = Sneg(150, 51, 1.7, 46, jac=.75, vetar=18), Sneg(60, 52, 3.6, 92, blur=1.2, jac=.8, vetar=30), Sneg(16, 53, 11, 170, blur=8, jac=.5, vetar=52)
    ljudi = [(2.3 + .34 * k, k % 2, 1300 + 34 * ((k * 7) % 4), k) for k in range(13)]
    for i, t, u in S:
        k = ease(lin(t, .5, 3.4))
        kam = Kam(1640 - 104 * k, 470 + 422 * k, 1480 + 1430 * k - 260 * ease(lin(t, 3.4, 7.4)), rot=0)
        M = kam.m()
        F = pozadina(bg, M)
        for x, y, f, j in ROT:
            a = t * 6.3 + f
            p = max(np.cos(a), 0) ** 3
            sija(F, M, x, y, 150, (110, 90, 255), (.25 + .9 * p) * j)
            sija(F, M, x, y + 40, 620, (44, 30, 235), (.10 + .55 * p) * j)
            if np.cos(a) > 0:                                                    # svetlo prelazi preko zgrade i snega
                sija(F, M, x + 1150 * np.sin(a), y - 260, 760, (40, 28, 210), .20 * p * j)
                sija(F, M, x + 700 * np.sin(a), y + 330, 620, (50, 36, 220), .26 * p * j)
        for x, y in FAR:
            sija(F, M, x, y, 150, (150, 214, 250), .55 + .06 * np.sin(t * 17 + x))
        treperi(F, "bg_policija", M, t, 40)
        for t0, dx, v, o in dimovi:                                              # dim izlazi iz rupe u kupoli
            w = (t + 6 - t0) % 10.0
            if w < 5.5:
                stavi(F, pr, M, 1640 + dx + 34 * w + 10 * w * w, 250 - 128 * w * v ** .5, (.55 + .62 * w) * v, (128, 128), rot=o + 14 * w, alfa=.62 * min(w * 3, 1) * (1 - w / 5.5))
        s1_.crtaj(F, t, zum=1 + .1 * (1 - k), dy=-420 * k)
        for t0, d, y0, f in ljudi:                                               # policajci trče ka vratima
            w = t - t0
            if not 0 < w < 1.75:
                continue
            q = na(w, 2)
            e = q / 1.7
            y, s = y0 - (y0 - 1226) * e, .36 - .11 * e
            x = (820 + 660 * e) if d == 0 else (2270 - 650 * e)
            j = (int(w * FPS / 2) + f) % 4
            al = min((1.72 - w) * 6, 1)
            senka_pod(F, M, x, y, 60 * s * 2, 9, .5 * al)
            stavi(F, (P if d == 0 else Pm)[j], M, x, y, s, (VID[j][0] if d == 0 else 768 - VID[j][0], 735), alfa=al)
        s2_.crtaj(F, t, zum=1 + .2 * (1 - k), dy=-600 * k)
        s3_.crtaj(F, t, zum=1 + .3 * (1 - k), dy=-900 * k)
        F = sjaj(F, 186, .36)
        S.add(boje(potres(F, .6, S.r), (1.03, 1.0, 1.0), 1.05, 1.06))
        if i == 0:
            S.dog("sirene")
        if i in (round(2.3 * FPS), round(4.3 * FPS)):
            S.dog("trk_policija")


# ---------- 03:28 upad policije ----------
@scena("c03", 7.0)
def upad(S):
    osv = dict(boja=(.80, .69, .65), sat=.86, rub=[(CRV, (-6, 3), .85), (PLV, (6, 3), .75)], dole=.84)
    P = [osvetli(x, **osv) for x in list_("policija_harpun", 4, 2)[:4]]
    crn = [silueta(x, (12, 9, 8)) for x in P]
    V = list_("vodja_megafon", 3, 2)[0]
    meg = [(-60, 560), (330, 560), (330, 900), (-60, 900)]
    Vt, Vs = osvetli(V, **CRNI), osvetli(bez(V, meg), (2.1, 1.9, 1.75), sat=.8, rub=[((250, 236, 220), (-9, 3), 1.0), (CRV, (6, 3), .8)], dole=.85)
    G, _ = banda()
    pol = ([(150, -40), (690, -40), (690, 900), (150, 900)], [(890, -40), (1450, -40), (1450, 900), (890, 900)])
    Gt = [osvetli(isecak(G[0], p), (.75, .64, .64), sat=.6, rub=[((40, 52, 230), (5, 4), .9)]) for p in pol]
    Gs = [osvetli(isecak(G[0], p), (1.5, 1.35, 1.25), sat=.6, rub=[((250, 236, 220), (-8, 3), 1.0)]) for p in pol]
    N = [osvetli(x, (.74, .64, .60), sat=.84, rub=[(PLV, (-5, 4), .7), (CRV, (5, 4), .7)], dole=.85) for x in list_("era_policija", 3, 2)[3:5]]
    e_ = list_("era_policija", 3, 2)
    Nz = [osvetli(x, (.58, .50, .47), sat=.8, rub=[(PLV, (-5, 4), .5), (CRV, (5, 4), .7)], dole=.85) for x in (e_[4], ogledalo(e_[3], 512))]
    lj = [(-.15, 1210), (.22, 1330), (.62, 1225), (.95, 1395), (1.3, 1250), (1.72, 1340), (2.1, 1220), (2.35, 1420)]
    va = Varnice(36, 61, (40, 130))
    for i, t, u in S:
        if t < 3.3:                                                              # vod sa štitovima trči kroz dim
            kam = Kam(1420 + 60 * t, 1010, 2050 - 40 * t, rot=.8 * np.sin(t * 9) * .5)
            M = kam.m()
            F = mrak(M, t + 140, blur=3, gain=1.35, vatra=.9)
            magla(F, t, (74, 64, 66), .55, (46, -8), 1.2, 1.6, 240, 760)
            for t0, y in sorted(lj, key=lambda p: p[1]):
                w = na(t - t0, 2)
                if w < 0:
                    continue
                m = (y - 870) * 1.1667 / 1.75                                    # px po metru na toj dubini
                s = (y - 870) * 1.1667 / 722
                x = 330 + 60 * t0 - 300 * s + 5.6 * m * w
                if x > 2700:
                    continue
                j = int((t - t0) * FPS / 2) % 4
                h, lx, ly = VID[j]
                senka_pod(F, M, x, y, 210 * s, 20 * s, .5)
                stavi(F, P[j], M, x, y, s, (h, 735))
                p = M @ np.array([x + (lx - h) * s, y + (ly - 735) * s, 1])
                sk = M[0, 0] * s
                lampa(F, p[0], p[1], 1500 * sk, (40 + 60 * np.sin(t * 7 + t0 * 9)) * sk, 190 * sk, .42, t, sk)
            for t0 in (.42, 1.95):                                               # jedan sasvim blizu kamere
                w = na(t - t0, 2)
                if 0 <= w < .75:
                    j = int(w * FPS / 2) % 4
                    stavi(F, crn[j], I0, -900 + 4300 * w, H + 620, 2.5, (VID[j][0], 735), blur=14)
            if i in (0, round(1.3 * FPS)):
                S.dog("trk_policija")
        elif t < 5.0:                                                            # snopovi hvataju maske
            q = t - 3.3
            kam = Kam(1560, 930, 1650 - 70 * q, rot=-1.5)
            F = mrak(kam.m(), t + 140, blur=8, gain=1.35, vatra=1.1)
            magla(F, t, (74, 64, 66), .60, (42, -8), 1.2, 1.6, 260, 900)
            f1, f2 = .5 + .5 * np.sin(q * 3.6 - 1.2), .5 + .5 * np.sin(q * 3.1 + 1.0)
            for g0, g1, x, a in ((Gt[0], Gs[0], 420, 450), (Gt[1], Gs[1], 1560, 1110)):
                stavi(F, g0, I0, x, H + 90, 1.2, (a, 790), blur=3)
                stavi(F, g1, I0, x, H + 90, 1.2, (a, 790), blur=3, alfa=.75 * (f2 if x < 900 else f1))
            M = B(1.40 + .06 * q, 510, 860, Y=H + 110, rot=-2.5 * iz(lin(q, .35, .6)))
            crtaj(F, Vt, M)
            crtaj(F, Vs, M, alfa=.35 + .6 * f1)
            lampa(F, -160, 760, 2300, -420 + 520 * f1, 330, .42, t, 1.6)
            lampa(F, -160, 940, 2300, -700 + 460 * f2, 300, .34, t + 3, 1.6)
        else:                                                                    # kordon naspram nas
            q = t - 5.0
            kam = Kam(1300, 1000, 1900 - 90 * q)
            F = mrak(kam.m(), t + 150, blur=7, gain=1.4, vatra=.8)
            magla(F, t, (74, 64, 66), .62, (-40, -8), 1.2, 1.6, 240, 800)
            j = 0 if q < .55 else 1
            for x, s, bl, m_ in ((350, .78, 3.2, 0), (1640, .78, 3.2, 2), (985, 1.06, 0, 1)):
                c = N[j] if m_ == 1 else Nz[m_ // 2]
                d = 5 * abs(np.sin(na(q, 3) * 7 + x)) * (q < .6)
                stavi(F, c, I0, x, H * .98 + (90 if m_ == 1 else 0) - d, s * (1 + .02 * q), (580, 830) if m_ < 2 else (444, 830), blur=bl)
            magla(F, t + 5, (84, 74, 76), .42, (50, -4), 1.4, 1.6, 620, 1080)
            for x, y, f in (((985 + (235 - 580) * 1.06, H * .98 + 90 + (415 - 830) * 1.06, 0), (985 + (645 - 580) * 1.06, H * .98 + 90 + (445 - 830) * 1.06, 1)) if j == 0 else
                            ((985 + (480 - 580) * 1.06, H * .98 + 90 + (430 - 830) * 1.06, 0), (985 + (850 - 580) * 1.06, H * .98 + 90 + (478 - 830) * 1.06, 1))):
                lampa(F, x, y, 260 * np.sin(q * 2 + f * 2), 760, 420, .30, t + f, 1.7)
            for x, a, b in ((350, 480 - 580, 430), (350, 850 - 580, 478), (1640, 1024 - 235 - 444, 415), (1640, 1024 - 645 - 444, 445)):
                svetlo(F, krug(x + a * .78, H * .98 + (b - 830) * .78, 110, 2.2), (240, 236, 226), .8)
        va.crtaj(F, t, jac=.6)
        F = sjaj(F, 172, .38)
        F = potres(F, 3.2 if t < 3.3 else 1.3, S.r)
        z = max(0, 1 - abs(t - 6.93) / .16)                                      # kamera se naglo digne ka krovu
        if z > 0:
            F = cv2.blur(F, (1, int(3 + 150 * z) | 1))
        S.add(boje(F, (1.04, 1.0, 1.0), .92, 1.08))
        if i == round(6.7 * FPS):
            S.dog("svist")


# ---------- 03:35 harpuni ----------
UD = [(1166, 566, 760, 0.0), (1905, 612, 2250, .13), (1478, 742, 1380, .28)]       # mesto udara, dno užeta, kašnjenje


@scena("c04", 5.0)
def harpuni(S):
    C = [osvetli(x, **CRNI) for x in list_("policija_harpun", 4, 2)[4:7]]
    sid = ((400, 830), (412, 830), (380, 830))
    ek = [(470, 1.16, .17, H + 250), (1470, 1.16, .33, H + 250), (965, 1.44, 0.0, H + 400)]
    va = Varnice(40, 71, (50, 150))
    PU = 1.42
    dm = _pramen()
    kv = podloga("bg_krov")
    isk = [Iskre(3.30 + d, x, y, 26, 300 + k, brz=(200, 900), ugao=(20, 160), zivot=(.2, .7), tez=900) for k, (x, y, _, d) in enumerate(UD)]
    kr = [Krhotine(3.30 + d, x, y, 16, 310 + k, brz=(120, 620), ugao=(30, 150), vel=(9, 34), boja=(236, 200, 160), tez=1700) for k, (x, y, _, d) in enumerate(UD)]
    vr = Vrtlog(90, 72, brz=(.3, .6))
    for i, t, u in S:
        if t < 3.05:
            g = ease(lin(t, 1.9, 3.0))
            kam = Kam(1536, 560 - 130 * g, 1650, rot=-3 + 2 * u)
            F = mrak(kam.m(), t + 160, blur=6, gain=1.45, vatra=1.2)
            svetlo(F, krug(W * .5, -80, 900, 1.5), PLV, .22)
            magla(F, t, (62, 54, 64), .55, (30, -16), 1.2, 1.6, 300, 1080)
            for x, s, d, y in ek:
                w = t - PU - d
                j = 0 if t < .42 + d * .8 else 1 if w < 0 else 2
                rec = (0, 22, 14, 6, 2, 0)[min(int(max(w, 0) * FPS / 1.5) + (w >= 0), 5)]
                Y = y + 620 * g * s
                stavi(F, C[j], I0, x, Y + rec, s, sid[j], blur=0 if s > 1.3 else 1.6)
                if w >= 0:
                    px, py = x + (345 - 380) * s, Y + rec + (45 - 830) * s
                    kx = px + (965 - px) * .30
                    k = min(w / .10, 1)
                    uze(F, (px + (kx - px) * k, py - (py + 260) * k), (px, py), 3.0, 4.5 * s, tr=14 * np.sin(w * 60) * np.exp(-w * 5))
                    if w < .16:
                        blesak(F, px, py, 1 - w / .16, (150, 214, 250), 420)
                    for n in range(4):
                        if w < 1.1:
                            stavi(F, dm, I0, px + (n - 1.5) * 34 * (1 + w), py - 30 - 60 * w * (1 + n * .3), .5 + 1.0 * w, (128, 128), rot=n * 80 + 40 * w, alfa=.6 * (1 - w / 1.1))
                    if 0 <= i - round((PU + d) * FPS) < 1:
                        S.dog("harpun")
            va.crtaj(F, t, jac=.7)
            F = sjaj(F, 172, .36)
            F = potres(F, 1.4 + 9 * max(1 - abs(t - PU - .2) / .35, 0) * (t > PU), S.r)
            if i == round(.42 * FPS):
                S.dog("repetiranje", .7)
        else:                                                                    # kuke se zabadaju u ivicu kupole
            q = t - 3.05
            kam = Kam(1560, 660 - 40 * q, 1900 - 90 * q, rot=2 - 2 * q)
            M = kam.m()
            F = pozadina(kv, M) * 1.12
            pc = M @ np.array([1560, 420, 1])
            svetlo(F, krug(pc[0], pc[1], 900, 1.4), PLV, .10 + .25 * ease(lin(t, 4.0, 5.0)))
            for (x, y, xd, d), a, b in zip(UD, isk, kr):
                w = t - 3.30 - d
                k = np.clip((w + .22) / .22, 0, 1)
                p0, p1 = M @ np.array([xd, 1960, 1]), M @ np.array([x, y, 1])
                if k > 0:
                    vrh = p0 + (p1 - p0) * k
                    uze(F, vrh, p0, 3.5, 13, tr=22 * np.sin(w * 46) * np.exp(-max(w, 0) * 3.4) if w > 0 else 0)
                    e = (p1 - p0) / np.hypot(*(p1 - p0))
                    P = np.array([vrh + e * 30, vrh + np.array([-e[1], e[0]]) * 11 - e * 6, vrh + np.array([e[1], -e[0]]) * 11 - e * 6])
                    cv2.fillPoly(F, [np.round(P * 8).astype(np.int32)], (120, 108, 104), cv2.LINE_AA, 3)
                if w >= 0:
                    a.crtaj(F, M, t)
                    b.crtaj(F, M, t)
                if i == round((3.30 + d) * FPS):
                    S.dog("kuka")
            vr.crtaj(F, t, pc[0], pc[1], jac=.8)
            F = sjaj(F, 180, .36)
            F = potres(F, 1.5 + 7 * max(1 - abs(t - 3.45) / .3, 0), S.r)
        S.add(boje(F, (1.04, 1.0, 1.0), .95, 1.08))


# ---------- 03:40 helikopter nad rupom ----------
TELO = [(60, 290), (90, 255), (140, 233), (175, 210), (205, 194), (235, 184), (270, 179), (330, 180), (352, 178), (365, 170), (385, 173), (402, 183), (418, 186), (416, 172),
        (440, 166), (515, 168), (524, 184), (512, 204), (500, 214), (530, 226), (570, 251), (610, 278), (640, 303), (652, 325), (650, 345), (668, 365), (684, 400), (704, 438), (830, 541),
        (862, 470), (878, 400), (935, 400), (965, 560), (905, 622), (884, 692), (780, 692), (780, 622), (600, 604), (560, 590), (532, 584), (420, 584), (408, 612), (380, 612), (380, 600),
        (100, 520), (100, 420), (60, 350)]
_heli = {}


def heli():
    if not _heli:
        c = list_("rekviziti", 3, 2)[5]
        t = isecak(c, TELO)
        _heli["t"] = osvetli(t, (.92, .80, .78), sat=.7, rub=[(PLV, (4, -4), .8), (CRV, (-3, 5), .55)], dole=.8)
        k = podloga("bg_krov").a[..., :3].astype(np.float32)
        g = cv2.GaussianBlur(k, (0, 0), 5)
        z = g[430, 1560]
        m = (np.abs(g - z).max(-1) < 30).astype(np.uint8)
        yy, xx = np.mgrid[:k.shape[0], :k.shape[1]]
        el = ((xx - 1550) / 735.0) ** 2 + ((yy - 420) / 625.0) ** 2 < 1
        m[~el] = 0
        _, L = cv2.connectedComponents(m)
        m = (L == L[430, 1560]).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))
        st = (g.max(-1) > 74) & el
        a = np.maximum(m.astype(np.float32), st * .42)
        a = cv2.GaussianBlur(a, (0, 0), 1.6)
        b = np.zeros(k.shape[:2] + (4,), np.uint8)
        b[..., :3] = u8(a * 255)[..., None]
        b[..., 3] = 255
        _heli["m"] = Cel(b)
    return _heli["t"], _heli["m"]


def crtaj_heli(F, M, x, y, s, i, rot=0.0, blur=0.0, maska=True):
    """Telo je crtež, elisa se crta posebno (tri kraka, na svaku sliku drugi ugao)."""
    t, m = heli()
    G = F.copy()
    stavi(G, t, M, x, y, s, (455, 380), rot, blur=blur)
    T = spoj(M, B(s, 455, 380, X=x, Y=y, rot=rot))
    A = np.zeros((H, W), np.uint8)
    yy = np.linspace(0, 6.283, 60)
    ang = np.deg2rad(8)

    def tac(r, a):
        p = np.array([470 * r * np.cos(a), 122 * r * np.sin(a)])
        return T @ np.array([462 + p[0] * np.cos(ang) - p[1] * np.sin(ang), 182 + p[0] * np.sin(ang) + p[1] * np.cos(ang), 1])
    P = np.round(np.array([tac(1, a) for a in yy]) * 8).astype(np.int32)
    cv2.fillPoly(A, [P], 40, cv2.LINE_AA, 3)
    for k in range(3):
        a = i * 1.15 + k * 2.0944
        P = [tac(.02, a)] + [tac(1, a + e) for e in np.linspace(-.20, .10, 6)]
        C = np.zeros((H, W), np.uint8)
        cv2.fillPoly(C, [np.round(np.array(P) * 8).astype(np.int32)], 120, cv2.LINE_AA, 3)
        A = cv2.max(A, C)
    A = cv2.GaussianBlur(A, (0, 0), 2 + blur).astype(np.float32)[..., None] / 255
    G = G * (1 - A) + A * np.array((116, 98, 92), np.float32)
    if maska:
        Z = pozadina(m, M)[..., :1] / 255
        F += (G - F) * Z
    else:
        F[:] = G
    return T


def penje(F, c, M, a, b, p, s0=1.7, s1=.15, nj=0.0, alfa=1.0, blur=0.0):
    """Čovek na užetu od b (blizu nas) do a (rupa); p ide od 0 do 1, veličina opada kao u pravoj perspektivi."""
    s = 1 / (1 / s0 + p * (1 / s1 - 1 / s0))
    e = (s - s1) / (s0 - s1)
    x, y = a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e
    rot = -np.rad2deg(np.arcsin((b[0] - a[0]) / np.hypot(b[0] - a[0], b[1] - a[1]))) * .8 + nj
    stavi(F, c, M, x, y, s, (300, 14), rot, alfa=alfa, blur=blur)


@scena("c05", 9.0)
def krov(S):
    c7 = osvetli(list_("policija_harpun", 4, 2)[7], (1.25, 1.1, 1.05), sat=.7, rub=[(PLV, (4, -5), 1.0), (CRV, (-5, 4), .7)], dole=.85)
    kv = podloga("bg_krov")
    vr, vr2 = Vrtlog(170, 81, brz=(.30, .62), uvij=1.1), Vrtlog(26, 82, brz=(.5, .8), vel=(2.5, 5), uvij=1.1)
    lj = [(0, .2, 5.6), (1, .9, 5.4), (2, 1.5, 5.6), (3, 2.6, 5.4), (4, 3.4, 5.4)]
    for i, t, u in S:
        k = ease(u)
        kam = Kam(1560, 800 - 230 * k, 2420 - 760 * k, rot=5 - 8 * k)
        M = kam.m()
        F = pozadina(kv, M) * 1.10
        g = ease(lin(t, 0, 1.9))
        hx, hy = 2320 - 760 * g + 16 * np.sin(t * 1.3), 60 + 280 * g + 10 * np.sin(t * 1.9)
        T = crtaj_heli(F, M, hx, hy, .92, i, rot=8 * (1 - g) + 1.5 * np.sin(t * 1.1))
        iT = cv2.invertAffineTransform(M)
        r1, r2 = [iT @ np.append(T @ np.array([a, b, 1]), 1) for a, b in ((397, 600), (546, 580))]
        an = [(UD[0][0], UD[0][1], 420, 2100), (UD[1][0], UD[1][1], 2700, 2100), (UD[2][0], UD[2][1], 1330, 2250), (r1[0], r1[1], 1010, 2300), (r2[0], r2[1], 2120, 2250)]
        # reflektor
        pb = T @ np.array([300, 470, 1])
        fl = 1 + .05 * np.sin(t * 15)
        svetlo(F, krug(pb[0], pb[1], 190, 2.0), (250, 240, 226), (.25 + .75 * g))
        svetlo(F, snop(pb[0], pb[1], W * .5 + 420 * np.sin(t * .8), H * 1.35, 26, 560) * fl, (226, 200, 176), .30 * g)
        magla(F, t, (92, 74, 66), .34, (0, 26), 1.3, 1.4, 240, 1080)
        for n, (x, y, xb, yb) in enumerate(an):
            if n > 2 and t < 1.9 + .3 * (n - 3):
                continue
            pad = ease(lin(t, 1.9 + .3 * (n - 3), 2.7 + .3 * (n - 3))) if n > 2 else 1
            p0, p1 = M @ np.array([x, y, 1]), M @ np.array([x + (xb - x) * pad, y + (yb - y) * pad, 1])
            uze(F, p0, p1, 3, 12 * pad + 2, tr=6 * np.sin(t * 5 + n))
        for n, t0, d in sorted(lj, key=lambda q: q[1]):
            p = (t - t0) / d
            if 0 < p < 1.0:
                x, y, xb, yb = an[n]
                penje(F, c7, M, (x, y), (xb, yb), p, nj=3 * np.sin(t * 2.2 + n * 2), alfa=min((1 - p) * 9, 1), blur=max(3 * (1 - p * 6), 0))
        pc = M @ np.array([1560, 420, 1])
        vr.crtaj(F, t, pc[0], pc[1], jac=.85)
        vr2.crtaj(F, t, pc[0], pc[1], jac=.5)
        for f, x0 in enumerate((-100, W + 100)):                                 # lampe policije odozdo
            svetlo(F, snop(x0, H + 200, W * .5 + 500 * np.sin(t * 1.1 + f * 2.4), 60, 30, 170), (220, 210, 196), .13)
        F = sjaj(F, 182, .40)
        F = potres(F, 2.2, S.r)
        S.add(boje(F, (1.05, 1.0, .98), .98, 1.07))
        if i == 0:
            S.dog("helikopter")
        if i == round(1.0 * FPS):
            S.dog("cekrk")


# ---------- odozgo: Erā u krugu svetla ----------
def odozgo(M, t, i, sv=1.0, el=1.0, gain=1.15):
    """Pod gledan sa krova; senke elise prelaze preko kruga (sporo, bez treperenja)."""
    F = pozadina(podloga("bg_odozgo"), M) * gain
    p = M @ np.array([1520, 960, 1])
    k = M[0, 0]
    if el > 0:
        A = np.zeros((H // 4, W // 4), np.uint8)
        for n in range(2):
            a = t * 3.6 + n * np.pi
            P = [(p[0] / 4, p[1] / 4)] + [(p[0] / 4 + np.cos(a + e) * 330 * k, p[1] / 4 + np.sin(a + e) * 200 * k) for e in (-.13, .13)]
            cv2.fillPoly(A, [np.round(np.array(P) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
        A = cv2.resize(cv2.GaussianBlur(A, (0, 0), 5), (W, H)).astype(np.float32)[..., None] / 255
        F *= 1 - .30 * el * A
    svetlo(F, krug(p[0], p[1], 620 * k, 1.2), PLV, .16 * sv)
    return F, p


@scena("c06", 4.0)
def pogled(S):
    c7 = osvetli(list_("policija_harpun", 4, 2)[7], (1.45, 1.28, 1.2), sat=.7, rub=[(PLV, (6, -6), 1.0), (CRV, (-6, 4), .9)], dole=.85)
    er = osvetli(list_("era_policija", 3, 2)[0], (.95, .84, .78), sat=.85, rub=[(PLV, (0, -6), .9)], dole=.8)
    kv = podloga("bg_krov")
    vr, vr2 = Vrtlog(120, 85, brz=(.34, .66), uvij=1.1), Vrtlog(110, 86, brz=(.10, .20), uvij=.35, r1=1300)
    for i, t, u in S:
        if t < 1.95:                                                             # vođa na užetu gleda dole
            q = t / 1.95
            kam = Kam(1700, 520 - 30 * q, 1350 - 60 * q, rot=-6 + 3 * q)
            M = kam.m()
            F = pozadina(kv, M, 4) * 1.10
            crtaj_heli(F, M, 1500, 250, 1.05, i, rot=1.5 * np.sin(t * 1.1), blur=3)
            pc = M @ np.array([1500, 330, 1])
            svetlo(F, krug(pc[0], pc[1], 700, 1.4), (240, 220, 200), .42)
            s = 1.62 - .22 * q
            X, Y = W * .56, 40 - 90 * q
            uze(F, (X - 30, -60), (X, Y + 10), 9, 12)
            uze(F, (X - 90 * s, H + 100), (X, Y + 120), 14, 11)
            stavi(F, c7, I0, X, Y, s, (300, 14), rot=2.4 * np.sin(t * 2.4) - 3)
            vr.crtaj(F, t, pc[0], pc[1], jac=.85)
            F = potres(sjaj(F, 184, .40), 2.0, S.r)
        else:                                                                    # visoki kadar: dečak u krugu
            q = t - 1.95
            kam = Kam(1520, 965, 1250 + 160 * q, rot=-4 + 1.6 * q)
            M = kam.m()
            F, p = odozgo(M, t, i)
            senka_pod(F, M, 1520, 1072, 120, 40, .55)
            stavi(F, er, M, 1520, 1090, .40, (740, 700))
            vr2.crtaj(F, t, p[0], p[1], smer=-1, jac=.85)
            uze(F, (W * .71, H * .62), (W * .93, -60), 4, 26)                    # užad promiču blizu kamere
            uze(F, (W * .30, H * .66), (W * .05, -60), 4, 22)
            F = potres(sjaj(F, 190, .34), 1.2, S.r)
        S.add(boje(F, (1.05, 1.0, .98), .92, 1.06))
        if i == round(1.95 * FPS):
            S.dog("helikopter_dalje")


# ---------- 03:53 „NE! VRATITE SE!" ----------
@scena("c07", 12.0)
def vratite(S):
    c = [Cel(x.a, x.ox, x.oy, x.k0) for x in list_("era_place", 3, 2)]
    poravnaj(c, (330, 690, 700, 848), ref=3)
    osv = dict(boja=(.90, .79, .73), sat=.86, rub=[(PLV, (-6, -4), .9), (PLV, (6, -4), .7)], dole=.78, gore=1.06)
    C = [osvetli(x, **osv) for x in c]
    e = list_("era_policija", 3, 2)
    osv = dict(boja=(.95, .84, .78), sat=.86, rub=[(PLV, (0, -6), .9)], dole=.80)
    kl, kr = osvetli(e[0], **osv), osvetli(e[2], **osv)
    su = Suze([(382, 500, 620, .5, 1.0, 12), (655, 500, 616, 1.0, 1.0, -10), (382, 480, 620, 1.7, .8, 14)])
    vr, vr2 = Vrtlog(120, 91, brz=(.09, .19), uvij=.35, r1=1300), Sneg(46, 92, 3.0, 96, blur=1.0, jac=.8, vetar=60)
    A5, A6 = 2.72, 4.62
    for i, t, u in S:
        el = 1 - ease(lin(t, 6.0, 8.6))                                          # helikopter odlazi
        if t < 4.25:
            krik = t >= A5 - .06
            kam = Kam(1536, 940, 1300 - 40 * t)
            F = mrak(kam.m(), t + 180, blur=16, gain=1.25, vatra=.6, jac=.5)
            sen = .5 + .5 * np.sin(t * 7.2)
            svetlo(F, krug(W * .5, -120, 1250, 1.3), PLV, .42 - .08 * sen)
            if krik:
                w = t - A5
                linije(F, W * .5, H * .52, 46, np.random.default_rng(900 + i // 2), jac=.42 * max(1 - w / 1.4, .25))
            q = 3 if t < 1.95 else 0 if t < A5 - .06 else 4 if t < A5 + 1.0 else 5
            s = (1.50 + .06 * t) if not krik else 1.78 + .05 * (t - A5)
            M = B(s, 520, 850, Y=H + (110 if not krik else 230), dx=(0, 2, 0, -2)[int(t * FPS / 2) % 4] * (2.5 if krik else 1), dy=(0, -4)[(i // 2) % 2] * krik)
            crtaj(F, C[q], M)
            if not krik:
                su.crtaj(F, M, t)
            vr2.crtaj(F, t)
            F *= 1 - .07 * sen
            F = potres(sjaj(F, 184, .34), 1.0 if not krik else 7 * max(1 - (t - A5) / 1.3, .25), S.r)
        else:
            q = t - 4.25
            dal = ease(lin(t, 5.7, 12.0))
            kam = Kam(1520, 965 + 20 * dal, 1010 + 200 * ease(lin(t, 4.25, 5.7)) + 1500 * dal, rot=-5 + 7 * ease(q / 7.8))
            M = kam.m()
            F, p = odozgo(M, t, i, sv=1 - .5 * dal, el=el, gain=1.18 - .16 * dal)
            pada_ = t > 7.35
            senka_pod(F, M, 1520, 1078, 130, 44, .55)
            if not pada_:
                d = (0, -3)[(i // 2) % 2] if t < A6 + 1.25 else 0
                stavi(F, kr, M, 1520, 1100 + d, .44, (285, 740))
            else:
                w = t - 7.35
                stavi(F, kl, M, 1520, 1092 - (26, 10, 0)[min(int(w * FPS / 2), 2)], .40, (740, 700))
            vr.crtaj(F, t, p[0], p[1], smer=-1, jac=.85)
            if t > 10.3:                                                         # prve lampe stižu do njega
                a = ease(lin(t, 10.3, 11.6))
                for x0, y0, dx, dy in ((-120, H * .86, 960, -260), (W + 120, H * .92, -960, -300)):
                    svetlo(F, snop(x0 / 1.0, y0, x0 + dx * (.6 + .55 * a), y0 + dy * (.6 + .55 * a), 10, 74), (232, 226, 214), .62 * a)
            F = potres(sjaj(F, 190, .32), 3.0 * max(1 - q / 1.6, 0) + .6, S.r)
        S.add(boje(F, (1.05, 1.0, .98), .92 - .22 * ease(lin(t, 6.5, 11)), 1.06))
        if i == 0:
            S.dog("helikopter_blizu")
        if i == round(5.9 * FPS):
            S.dog("tisina_sneg")
        if i == round(7.4 * FPS):
            S.dog("tkanina", .5)


# ---------- 04:05 policajci nalaze Erā ----------
@scena("c08", 5.0)
def nalaze(S):
    e = list_("era_policija", 3, 2)
    P = [osvetli(x, (.80, .70, .66), sat=.86, rub=[(PLV, (-5, 4), .75), (CRV, (5, 4), .6)], dole=.86) for x in e[3:6]]
    er = osvetli(e[0], (.46, .40, .38), sat=.7, rub=[((246, 232, 214), (-7, -5), 1.0), ((246, 232, 214), (7, -5), 1.0)], dole=.7)
    LA = (((235, 415), (645, 445)), ((480, 430), (850, 478)), ((515, 445),))
    sn, sn2 = Sneg(60, 95, 2.6, 60, blur=.8, jac=.75, vetar=8), Sneg(14, 96, 10, 90, blur=7, jac=.45, vetar=10)
    for i, t, u in S:
        j = 0 if t < 1.35 else 1 if t < 2.75 else 2
        kam = Kam(1420, 1000, 1900 - 120 * u)
        F = mrak(kam.m(), t + 190, blur=8, gain=1.30, vatra=.45, jac=.7)
        svetlo(F, krug(W * .5, -60, 1100, 1.4), PLV, .24)
        magla(F, t, (92, 78, 72), .42, (18, -6), 1.2, 1.6, 280, 900)
        s = .98 + (.10 * t if t < 1.35 else .135 + .012 * (t - 1.35))
        bob = 7 * abs(np.sin(na(t, 3) * 5.2)) if t < 1.35 else (0, -8, -3, 0)[min(int((t - 1.35) * FPS / 2), 3)] if t < 2.75 else 0
        X, Y = W * .53, H * .985
        for x in ((390, 790) if j < 2 else (260, 660)):
            senka_pod(F, I0, X + (x - 580) * s, Y + 4, 130 * s, 16, .5)
        stavi(F, P[j], I0, X, Y - bob, s, (580, 830))
        for n, (x, y) in enumerate(LA[j]):
            px, py = X + (x - 580) * s, Y - bob + (y - 830) * s
            lampa(F, px, py, (W * .47 - px) * .9 + 120 * np.sin(t * 2.4 + n * 2) * (j == 0), 640, 300, .34 if j < 2 else .16, t + n, 1.5)
        k = ease(u)
        stavi(F, er, I0, W * .47, H + 520 - 30 * k, 1.62 + .05 * k, (740, 700), blur=3.2)
        sn.crtaj(F, t)
        sn2.crtaj(F, t)
        F = sjaj(F, 176, .40)
        S.add(boje(potres(F, 1.0, S.r), (1.05, 1.0, .98), .86, 1.05))
        if i == round(1.35 * FPS):
            S.dog("lampa_nadje")
        if i == round(2.9 * FPS):
            S.dog("radio")


# ---------- 04:10 inspektor ----------
def inspektor():
    """Crteži zagrljaja; na tri lista je na bradi ostala siva mrlja, ovde je prebojena kožom."""
    c = [Cel(x.a, x.ox, x.oy, x.k0) for x in list_("inspektor_grli", 3, 2)]
    c[3] = oboji(c[3], [(503, 262), (512, 258), (530, 260), (533, 266), (528, 271.5), (521, 274), (513, 272), (505, 268)], (500, 252))
    c[4] = oboji(c[4], [(508, 262), (513, 254), (520, 247), (527, 249), (531, 254.5), (539, 258), (544, 259), (542.5, 266), (537, 271.5), (529, 273.5), (520, 270.8), (512, 267)], (500, 246))
    c[5] = oboji(c[5], [(560, 261), (568, 252), (575, 251), (579, 255), (586, 257.5), (595, 257.5), (592.5, 263), (587, 268.5), (578, 274), (570, 270.5), (563, 266.5)], (556, 252))
    return c


def tiha_pozadina(t, cx, cy, sir, blur=12, sn=None, gain=1.30):
    F = mrak(Kam(cx, cy, sir).m(), t, blur=blur, gain=gain, vatra=.4, jac=.65)
    svetlo(F, krug(W * .5, -80, 1200, 1.4), PLV, .26)
    magla(F, t, (96, 82, 76), .30, (14, -5), 1.2, 1.6, 200, 900)
    return F


@scena("c09", 8.0)
def zagrljaj(S):
    c = inspektor()
    zat = zatvori(c[1], 617, 238, 30, 16, [(600, 240), (616, 238), (634, 234)], uz=(6, 34), deb=3.6, ugao=-10)
    C = [osvetli(x, **TIHO) for x in c]
    Z1 = osvetli(zat, **TIHO)
    P = [osvetli(x, (.52, .45, .43), sat=.7, rub=[(CRV, (5, 4), .7)]) for x in list_("era_policija", 3, 2)[3:4]][0]
    sn, sn2 = Sneg(56, 101, 2.6, 52, blur=.8, jac=.75, vetar=8), Sneg(12, 102, 10, 80, blur=7, jac=.45, vetar=10)
    A1, A2, R = 1.02, 4.42, 3.95
    for i, t, u in S:
        F = tiha_pozadina(t + 200, 1450, 990, 1900 - 60 * u if t < R else 1500 - 40 * u)
        if t < R:
            stavi(F, P, I0, 330, H * .93, .60, (580, 830), blur=5)
            s = 1.42 + .05 * ease(t / R)
            M = B(s, 1024, 812, X=W + 4, Y=H + 6)
            if t < .85:
                crtaj(F, C[0], M)
            elif t < 3.32:
                v = usta3("insp1", t - A1)
                crtaj(F, C[1] if v else Z1, M)
            else:                                                                # dečak mu padne u zagrljaj
                w = t - 3.32
                crtaj(F, C[2], spoj(M, np.array([[1, 0, 24.0], [0, 1, 0]])), alfa=1)
        else:
            q = t - R
            if t < 6.15:                                                         # blizu: dva lica
                v = usta3("insp2", t - A2)
                s = 2.10 + .05 * q
                M = B(s, 560, 330, X=W * .52, Y=H * .56, dy=2 * np.sin(t * 1.9))
                crtaj(F, C[4 if v else 3], M)
            else:                                                                # ruka se uhvati za kaput
                w = t - 6.15
                s = 1.95 + .10 * ease(w / 1.85)
                M = B(s, 560, 430, X=W * .54, Y=H * .54, dy=2 * np.sin(t * 1.9))
                crtaj(F, C[5], M)
        sn.crtaj(F, t)
        sn2.crtaj(F, t)
        F = sjaj(F, 180, .36)
        S.add(boje(potres(F, .7, S.r), (1.04, 1.0, .99), .88, 1.04))
        if i == round(3.32 * FPS):
            S.dog("zagrljaj")
        if i == round(6.2 * FPS):
            S.dog("stisak")


# ---------- 04:18 policajka ----------
@scena("c10", 6.0)
def tri(S):
    c = list_("policajka", 3, 2, seci=True)
    zat = zatvori(c[1], 571, 448, 38, 21, [(548, 453), (570, 450), (592, 443)], uz=(-34, 30), deb=3.4, ugao=-14)
    osv = dict(boja=(.86, .75, .70), sat=.86, rub=[(PLV, (-6, 5), .8), (CRV, (6, 3), .55)], dole=.82)
    C = [osvetli(x, **osv) for x in c[:3]]
    Z = osvetli(zat, **osv)
    sn, sn2 = Sneg(50, 105, 2.6, 52, blur=.8, jac=.75, vetar=8), Sneg(12, 106, 10, 80, blur=7, jac=.45, vetar=10)
    A1, A2 = .72, 3.86
    for i, t, u in S:
        F = tiha_pozadina(t + 210, 1700, 960, 1500 - 60 * u, blur=15)
        v = usta3("polic1", t - A1) or usta3("polic2", t - A2)
        if t < .55:
            q = C[0]
        elif t > A2 + 1.80:
            q = C[2]
        else:
            q = C[1] if v else Z
        s = 1.36 + .07 * ease(u)
        crtaj(F, q, B(s, 520, 862, X=W * .47, Y=H + 70, dy=2 * np.sin(t * 1.7)))
        sn.crtaj(F, t)
        sn2.crtaj(F, t)
        F = sjaj(F, 180, .36)
        S.add(boje(potres(F, .7, S.r), (1.04, 1.0, .99), .86, 1.04))
        if i == 3:
            S.dog("papir")


# ---------- 04:24 „Bože..." ----------
@scena("c11", 3.5)
def boze(S):
    c = list_("policajka", 3, 2, seci=True)
    osv = dict(boja=(.86, .75, .70), sat=.86, rub=[(PLV, (-6, 5), .8), (CRV, (6, 3), .55)], dole=.82)
    zat = zatvori(c[5], 533, 466, 44, 17, [(500, 470), (532, 467), (566, 463)], uz=(0, 36), deb=3.4, ugao=-3)
    C = [osvetli(ogledalo(x, 512), **osv) for x in c[3:]]
    Z = osvetli(ogledalo(zat, 512), **osv)
    PK = osvetli(c[2], (.60, .52, .49), sat=.75, rub=[(CRV, (6, 3), .6), (PLV, (-6, 4), .5)])
    sn, sn2 = Sneg(50, 107, 2.6, 52, blur=.8, jac=.75, vetar=8), Sneg(12, 108, 10, 80, blur=7, jac=.45, vetar=10)
    A = 1.45
    for i, t, u in S:
        F = tiha_pozadina(t + 216, 1350, 960, 1500 - 60 * u, blur=15)
        stavi(F, PK, I0, 260, H + 60, .95, (520, 862), blur=5)
        v = usta3("insp3", t - A)
        q = C[0] if t < .62 else C[1] if t < A - .12 else (C[2] if v else Z)
        s = 1.37 + .05 * ease(u)
        crtaj(F, q, B(s, 512, 862, X=W * .60, Y=H + 70, dy=2 * np.sin(t * 1.6)))
        sn.crtaj(F, t)
        sn2.crtaj(F, t)
        F = sjaj(F, 180, .36)
        S.add(boje(potres(F, .7, S.r), (1.04, 1.0, .99), .84, 1.04))


# ---------- 04:27.5 belo svetlo ----------
@scena("c12", 2.5)
def belo(S):
    C = osvetli(inspektor()[3], **TIHO)
    sn = Sneg(50, 109, 2.6, 46, blur=.8, jac=.75, vetar=8)
    for i, t, u in S:
        F = tiha_pozadina(t + 220, 1500, 960, 1300, blur=15)
        k = ease(u)
        M = B(2.7 + .9 * k, 548, 366, X=W * .50, Y=H * .55)
        crtaj(F, C, M)
        sn.crtaj(F, t)
        g = lin(t, .35, 2.2)
        svetlo(F, krug(W * .62, -100, 500 + 2300 * g, 1.1), (246, 246, 250), 1.6 * g)
        F = sjaj(F, 180 - 90 * g, .36 + .9 * g)
        F = boje(F, (1.03, 1.0, 1.0), .84 * (1 - g) + .3 * g, 1.04)
        w = ease(lin(t, 1.25, 2.3))
        F = F * (1 - w) + np.array((250, 251, 252), np.float32) * w
        S.add(F, vin=t < .5)
        if i == round(.35 * FPS):
            S.dog("belo")


# ---------- naslov ----------
@scena("c13", 4.0)
def naslov(S):
    zn = "運命じゃなかった"
    f = ImageFont.truetype(FJ, 168)
    raz = 26
    sir = [f.getlength(z) + raz for z in zn]
    x0 = (W - sum(sir) + raz) / 2
    m1, m2, m3 = tekst("Unmei ja nakatta", FS, 40, 12), tekst("„Što nije bilo suđeno“", FS, 46, 3), tekst("第一話", FJ, 46, 14)
    for i, t, u in S:
        F = np.full((H, W, 3), 0, np.float32) + np.array((250, 251, 252), np.float32)
        F -= dim(t * .5, (8, -3), 1.6, 1.2)[..., None] * 10
        A = np.zeros((H, W), np.float32)
        for k, z in enumerate(zn):
            a = ease(lin(t, .25 + .11 * k, .55 + .11 * k))
            if a <= 0:
                continue
            im = Image.new("L", (240, 260), 0)
            ImageDraw.Draw(im).text((20, 20), z, 255, font=f)
            g = np.asarray(im, np.float32) / 255
            if a < 1:
                g = cv2.GaussianBlur(g, (0, 0), .01 + 9 * (1 - a))
            x, y = int(x0 + sum(sir[:k]) - 20), int(H * .40 - 100)
            A[y:y + 260, x:x + 240] = np.maximum(A[y:y + 260, x:x + 240], g[:, :min(240, W - x)] * a)
        F = F * (1 - A[..., None]) + A[..., None] * np.array((34, 22, 26), np.float32)
        for m, y, a in ((m3, H * .22, lin(t, .3, .9)), (m1, H * .575, lin(t, 1.35, 1.9)), (m2, H * .655, lin(t, 1.6, 2.2))):
            upisi(F, m, (W - m.shape[1]) / 2, y, (52, 40, 44) if m is not m2 else (40, 28, 150), a)
        z = max(0, 1 - abs(t - 2.62) / .14)                                      # „greška” prođe kroz naslov
        v = lin(t, 3.62, 3.92)
        if z > 0:
            G = u8(F)
            F = glic(G, G, .35 * z, S.r).astype(np.float32)
            if i == round(2.55 * FPS):
                S.dog("glic", .8)
        F *= 1 - ease(v)
        S.add(F, vin=False)
        if i == round(.25 * FPS):
            S.dog("naslov")
