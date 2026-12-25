#!/usr/bin/env python3
"""ERĀ · Epizoda 1 · Čin I — glasovi, muzika, efekti i miks (48 kHz stereo).

Ulazi: role/*.json (događaji koje je svaka scena upisala dok se crtala), glas/*.wav, muz/*.wav, sfx/*.mp3
Izlaz: miks.wav, titl.ass
Pokretanje: cin1_zvuk.py                 sve (trake se prave paralelno)
            cin1_zvuk.py efekti1,glasovi samo te trake, pa miks
            cin1_zvuk.py miks            samo završnica
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from zalat import *                                                              # noqa: F401,F403

os.makedirs("zv", exist_ok=True)
MEK_REZ = .012

# ime, scena, pomak, dB, pan, odjek, obrada
GLAS = [
    ("sestra1", "a05", 2.05, 1.0, .12, .10, "blizu"), ("sestra2", "a05", 3.50, 1.0, .12, .10, "blizu"),
    ("otac1", "a06", .95, 1.0, -.08, .12, "blizu"),
    ("razglas", "a07", .55, 1.5, 0, .42, "razglas"),
    ("otac2a", "a10", .35, 3.0, 0, .16, "blizu"), ("otac2b", "a10", 2.25, 2.5, 0, .16, "blizu"), ("otac2c", "a10", 3.80, 3.5, .1, .20, "blizu"),
    ("vodja1", "a18", 1.35, 2.5, 0, .46, "megafon"), ("vodja2", "a18", 5.55, 3.0, 0, .50, "megafon"),
    ("majka1", "a20", 1.92, 2.0, -.06, .14, "blizu"), ("majka2", "a21", .32, 2.0, -.06, .14, "blizu"),
    ("era1", "a24", 1.00, 2.0, 0, .10, "misao"), ("era2", "a25", 3.14, 2.0, 0, .10, "misao"),
    ("krim1", "b01", .52, 2.0, .10, .20, "blizu"), ("covek", "b02", .32, 1.5, -.05, .10, "blizu"),
    ("krim2", "b03", .30, 2.0, 0, .34, "mikrofon"), ("krim3", "b03", 2.25, 2.0, 0, .34, "mikrofon"),
    ("krim4", "b03", 4.45, 2.0, 0, .34, "mikrofon"), ("krim5", "b03", 6.65, 2.0, 0, .34, "mikrofon"),
    ("otac3", "b05", 1.00, 0.0, -.05, .05, "sapat"),
    ("otac4", "b07", 1.95, 3.0, 0, .26, "blizu"), ("otac5", "b07", 4.72, 4.5, 0, .26, "blizu"), ("otac6", "b07", 7.55, 4.5, 0, .26, "blizu"),
    ("vodja3", "b09", .16, 2.5, 0, .44, "megafon"),
    ("era3", "b13", 1.75, 1.0, 0, .16, "blizu"), ("era4", "b13", 3.35, 2.5, 0, .16, "blizu"),
    ("era5", "c07", 2.72, 4.0, 0, .34, "krik"), ("era6", "c07", 4.62, 4.0, 0, .40, "krik"),
    ("insp1", "c09", 1.02, 1.0, .05, .10, "blizu"), ("insp2", "c09", 4.42, 1.0, .05, .10, "blizu"),
    ("polic1", "c10", .72, .5, -.08, .10, "blizu"), ("polic2", "c10", 3.86, .5, -.08, .10, "blizu"),
    ("insp3", "c11", 1.45, 2.0, .05, .12, "blizu"),
]
# titl: glasovi koje pokriva, japanski, srpski (reči iz scenarija)
TITL = [
    (("sestra1", "sestra2"), "うさぎさん！かわいい！", "Zeko! Sladak je!"),
    (("otac1",), "さあ、もう少ししたら、帰ろうか。", "Hajde, još malo pa idemo kući."),
    (("razglas",), "お客様は、直ちに館外へ避難してください。", "Molim sve posjetioce da odmah napuste tržni centar!"),
    (("otac2a",), "エラ！ミカ！置いていけ！", "Era, sestro, ostavite to!"),
    (("otac2b", "otac2c"), "また今度、来よう。早く！", "Doći ćemo drugi put, odmah!"),
    (("vodja1",), "死にたくなければ、床に伏せろ。", "Ako niko neće da strada — lezite na pod!"),
    (("vodja2",), "動いたやつは、死ぬ。", "Ko se pomjeri, biće mrtav!"),
    (("majka1",), "頭を、上げちゃだめ！", "Ne dižite glave!"),
    (("majka2",), "絶対に、だめ！", "Ni slučajno!"),
    (("era1",), "これは、本当じゃない。", "Ovo nije stvarno..."),
    (("era2",), "目が、覚めるんだ。", "probudiću se..."),
    (("krim1",), "動くなと言っただろう！", "Jesam li rekao da se ne pomjeraš?!"),
    (("covek",), "お願いです、私は——", "Molim vas, ja—"),
    (("krim2",), "黙れ、マイクで話してるんだ！", "Alo, ćuti dok pričam na mikrofon!"),
    (("krim3",), "全員、伏せろと言ったはずだ。", "Rekao sam svima da ležite!"),
    (("krim4",), "最初の、お利口さんだ。", "Imamo prvog pametnjakovića —"),
    (("krim5",), "お前ら全員の、見せしめになる。", "služiće kao primjer svima vama!"),
    (("otac3",), "もしもし、警察ですか……", "Halo... policija?"),
    (("otac4",), "黒いお前！", "Ti u crnom..."),
    (("otac5",), "卑怯者！", "kukavico jedna,"),
    (("otac6",), "武器がなきゃ、何も——", "zar ti treba oružje da—"),
    (("vodja3",), "新しい見せしめだ！ハハ！", "Ipak imamo novi primjer! Haha!"),
    ("smeh2", "ハハハハ！", "Hahahah!"),
    (("era3",), "ママ……", "Mama..."),
    (("era4",), "ミカ……", "seko..."),
    (("era5",), "嫌だ！", "NE!"),
    (("era6",), "戻ってこい！", "VRATITE SE!"),
    (("insp1",), "もう大丈夫だ、坊や。", "Smiri se, sine,"),
    (("insp2",), "もう、安全だ。", "na sigurnom si..."),
    (("polic1",), "亡くなったのは、三人だけです。", "Samo su tri osobe preminule."),
    (("polic2",), "この子の、家族です。", "On je iz te porodice."),
    (("insp3",), "なんてことだ……", "Bože..."),
]
TV = {"vodja3": 1.16}                                                            # ubrzanje, da smeh krene kad i maska
REZOVI = {"otac6": "b08", "covek": None}


def _voc(q):
    ime, sc, p, db, pan, h, ob = q
    a = gl(ime)
    if ime in TV:
        a = rms_to(brzina(a, TV[ime]), -20)
    d = len(a) / SR
    a = dict(blizu=lambda: zgusni(a, 2.2), sapat=lambda: zgusni(filt(a, 170, 9000), 2.6), krik=lambda: zgusni(a, 2.4), razglas=lambda: razglas(a),
             megafon=lambda: megafon(a), mikrofon=lambda: mikrofon(a), misao=lambda: misao(a))[ob]()
    if ob == "blizu":
        a = soba(a, .10, .013)
    return ime, P0[sc] + p, d, a, db, pan, h


def glasovi():
    B = Traka()
    V = {}
    for q in GLAS:
        ime, t, d, a, db, pan, h = _voc(q)
        do = P0["b08"] + .004 if ime == "otac6" else P0["b02"] + 2.0 if ime == "covek" else None
        B.put(a, t, db, .006, .05 if do is None else .006, pan, do, h)
        V[ime] = (t, d if do is None else min(d, do - t))
    B.cuvaj("glasovi")
    # titl
    red = []
    for kl, jp, sr in TITL:
        if kl == "smeh2":
            a, b = P0["b11"] + .02, P0["b11"] + 1.55
        else:
            a, b = V[kl[0]][0], max(V[k][0] + V[k][1] for k in kl)
        red.append([a - .08, b + (.34 if kl != ("vodja3",) else 1.1), jp, sr])
    for q, r in enumerate(red[:-1]):
        r[1] = min(r[1], red[q + 1][0] - .04)
    for r, rez in ((red[1], P0["a07"] - .3), (red[20], P0["b08"]), (red[12], P0["b02"] + 2.3)):
        r[1] = min(r[1], rez)
    red.insert(0, [.8, 4.2, "十二年前。クリスマス・イブ。", "Prije dvanaest godina. Božićno veče."])
    json.dump(red, open("zv/titl.json", "w"), ensure_ascii=False, indent=0)
    vr = lambda x: f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
    gore = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, Strikeout, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: SR,DejaVu Sans,49,&H00F4F8FA,&H00FFFFFF,&H00100C0A,&H96000000,0,0,0,0,100,100,0,0,1,3.6,1.2,2,120,120,62,1\n"
            "Style: JP,IPAPGothic,37,&H00C8E2EA,&H00FFFFFF,&H00100C0A,&H96000000,0,0,0,0,100,100,1,0,1,3.0,1.0,2,120,120,126,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    with open("titl.ass", "w") as f:
        f.write(gore)
        for a, b, jp, sr in red:
            f.write(f"Dialogue: 0,{vr(a)},{vr(b)},JP,,0,0,0,,{{\\fad(60,70)}}{jp}\nDialogue: 0,{vr(a)},{vr(b)},SR,,0,0,0,,{{\\fad(60,70)}}{sr}\n")
    return "glasovi"


# ==================== muzika ====================
def muz(ime, od=0.0, traje=None):
    a = rms_to(ucitaj(f"muz/{ime}.wav"), -20)
    a = a[int(od * SR):]
    return a if traje is None else a[:int(traje * SR)]


def muzika():
    B = Traka()
    p = P0
    # napolju: samo prva dva takta „Tihe noći"; kad se vrata otvore, ceo orkestar iz tržnog centra
    m, b, _ = kutija(.295, do=8)
    B.put(filt(m + b * .8, 200, 5200), .22, -5.5, .02, .8, do=5.2, hala=.22)
    B.put(praporci(7.5, .295), .3, 2, .8, 1.0)
    v = muz("bozic_valcer", 0, 13.0)
    iz = env([(0, 1), (2.0, 1), (3.6, 0), (13, 0)], len(v) / SR)
    t0 = 1.75
    B.put(filt(v, 0, 420) * iz * 1.1 + v * (1 - iz) * env([(0, 0), (2.0, 0), (3.6, 1), (99, 1)], len(v) / SR), t0, -2.0, .9, .9, do=p["a05"] + .5)
    # izlog: ista melodija, sad iz muzičke kutije u izlogu; gasi se kad se uključi razglas
    m, b, g = kutija(.295, pad=.085)
    a = m + b + g
    a = a[:int((p["a07"] + .10 - (p["a05"] + .02)) * SR) + SR]
    k = np.ones(len(a))
    s0 = int((p["a07"] - .62 - p["a05"]) * SR)
    s1 = int((p["a07"] + .10 - p["a05"]) * SR)
    k[s0:s1] = np.linspace(1, .28, s1 - s0) * (1 + .04 * np.sin(np.arange(s1 - s0) / SR * 44))
    k[s1:] = .28
    B.put(brzina(a, k), p["a05"] + .02, -3.0, .05, .03, do=p["a07"] + .09, hala=.20)
    # nešto nije u redu
    B.put(filt(muz("dron_puls", 1.0, 19), 0, 900), 27.0, -4, 2.0, .04, do=45.0)
    B.put(uz("rast1"), 45.0 - 5.30, -7, .3, .02, do=45.0, hala=.2)
    B.put(uz("dron"), 45.6, -12, .5, 1.5, hala=.3)
    # banda: razdešena uspavanka
    u = muz("ubice", 0, 22.8)
    B.put(u * env([(0, .3), (2.5, .8), (4.5, 1.15), (8.8, 1.15), (9.4, .75), (18.5, .8), (22.8, .55)], len(u) / SR), 55.05, .5, .5, 2.6)
    B.put(tone(9.0, 41.2, None, ((1, 1), (1.012, .8), (2, .4), (3.02, .2))) * env([(0, .1), (4.6, .6), (9, .8)], 9.0), 55, -21, .3, .4)
    # majka
    q = muz("tuga2", 0.5, 17.6)
    B.put(q * env([(0, .9), (6, 1.3), (12, 1.6), (17.6, 1.5)], len(q) / SR), 77.6, 6.5, 1.2, .5, do=95.1, hala=.1)
    B.put(filt(muz("dron_puls", 14, 11), 0, 230), 93.4, -5, 1.6, .02, do=104.0)
    # želja: melodija se vrati čista i blizu, pa je crveno pojede
    m, b, g = kutija(.295, pad=.10)
    a = (m + b + g)[:int(8 * SR)]
    k = np.concatenate([np.linspace(.82, 1.0, int(.9 * SR)), np.ones(int(4.1 * SR)), np.linspace(1, .90, int(2.6 * SR))])
    a = brzina(a, k)
    B.put(a, 104.03, .5, .03, .004, do=109.05, hala=.26)
    kr = a[int(5.0 * SR):int(5.2 * SR)]
    for z, t in enumerate(np.arange(109.05, 110.98, .2)):
        x = brzina(kr, max(1 - .075 * z, .3))[:int(.2 * SR)]
        B.put(np.tanh(np.round(x * (6 + 2 * z) * 6) / 6) * .16, t, 0, .001, .002, do=111.0)
    B.put(uz("rast2"), 113.55 - 3.72, -9, .02, .02, do=113.55, hala=.15)
    B.put(tone(3.9, 36.7, None, ((1, 1), (1.02, .8), (2, .3))) * env([(0, .2), (2.5, .8), (3.9, .3)], 3.9), 111.05, -20, .1, .3)
    # primer: puls pod pretnjom
    q = muz("pretnja", 0, 34.0)
    B.put(q * env([(0, .4), (1.0, .9), (18, .9), (21, .55), (23, .42), (29, .42), (30.5, .62), (34, .3)], len(q) / SR), 115.0, -2.5, .1, .8, hala=.08)
    # otac ustaje: gudači rastu i pucanj ih preseče
    q = muz("tuga", 7.35, 9.3)
    B.put(q * env([(0, .8), (4, 1.1), (8.5, 1.25), (8.9, .8), (9.3, .8)], len(q) / SR), 148.7, .5, .9, .003, do=158.0, hala=.12)
    B.put(filt(muz("dron_puls", 30, 5), 0, 420), 160.2, -4, .9, .5, do=165.2)
    # majka beži: usporeno, samo gudači i srce
    q = muz("tuga2", 55.6, 9.4)
    B.put(q * env([(0, .7), (3, 1.1), (9, 1.35)], len(q) / SR), 165.32, -1.0, .6, .003, do=174.708, hala=.16)
    # tišina, pa ostatak iste muzike i kutija kojoj popušta opruga
    q = muz("tuga", 19.2, 24.0)
    B.put(q * env([(0, 0), (1.5, 1.0), (5, 1.3), (9, 1.6), (13, 2.0), (17, 2.4)], len(q) / SR), 175.6, -1.5, .4, .02, do=191.99, hala=.15)
    m, _, _ = kutija(.42, pomak=-6, do=9, spori=.075)
    B.put(m, 180.9, -4.5, .02, .02, do=191.99, hala=.5)
    # snimak na pauzi: jedan akord zaleđen u tri sloja; sa svakim nestankom ode po jedan
    R1, sl = p["c01"] + 3.6, [t for t, _ in ev("c01", "nestaje")] or [196.55, 197.12, 197.72]
    x = np.arange(int(4 * SR)) / SR
    tr = (.70 + .30 * np.sign(np.sin(2 * np.pi * 9.7 * x)) * .5 + .15 * np.sin(2 * np.pi * 3.1 * x))[:, None].astype(np.float32)
    for (nn, jac), do in zip((((48, 55), .55), ((64, 67), .40), ((76, 84), .34)), sl):
        z = sum(gudac(n, 4.0, 7, .05, .05) for n in nn)[:, None].repeat(2, 1) * jac + (np.stack([zubac(nn[0], 4.0)] * 2, -1)[:len(x)] * .3)
        B.put(filt(z[:len(x)] * tr, 90, 4200), R1, -13, .04, .02, do=do, hala=.10)
    # policija
    q = muz("akcija", 0, 32.6)
    B.put(q * env([(0, 1.1), (6.8, 1.0), (7.2, 1.1), (18, 1.0), (19.2, .85), (32, .9)], len(q) / SR), 201.0, -1.5, .01, .25, do=233.05)
    # „vratite se"
    q = muz("epika", 0, 6.2)
    B.put(q, 232.95, .5, .05, .5, do=239.1, hala=.45)
    # klavir: počne kad ostane sam u krugu svetla, poslednji akord padne na belo svetlo
    q = muz("klavir2", 0, 29.0)
    B.put(q * env([(0, .9), (3, 1.0), (8, .80), (20, .72), (24.6, .80), (26, 1.35), (29, 1.4)], len(q) / SR), 241.55, -1.5, .02, .5, do=270.0, hala=.24)
    b_ = sum(gudac(n, 3.4, 8, 1.9, .1) for n in (53, 60, 65, 69, 72, 77, 81))[:, None].repeat(2, 1)
    B.put(rms_to(b_, -20) * env([(0, .1), (2.3, 1.6), (3.4, 1.8)], 3.4), 267.6, -3, .3, .004, do=270.0, hala=.3)
    # naslov
    t = (ev("c13", "naslov") or [(270.25, 1)])[0][0]
    B.put(zubac(E, 2.6), t, -3, .002, .3, hala=.4)
    B.put(brzina(np.stack([zubac(E, 2.6)] * 2, -1), .945), t + 2.75, -7, .002, .3, hala=.5)
    B.cuvaj("muzika")
    return "muzika"


# ==================== ljudi i prostor ====================
def _gomila(spisak, dur, gust, br=1.0, hi=2300, lo=170):
    P = [filt(gl(x), lo, hi) for x in spisak]
    a = np.zeros((int((dur + 3) * SR), 2), np.float32)
    for _ in range(int(dur * gust)):
        z = brzina(P[int(rng.integers(len(P)))], br * rng.uniform(.88, 1.14)) * rng.uniform(.35, 1)
        pan = rng.uniform(-.85, .85)
        s = int(rng.uniform(0, dur + .6) * SR)
        z = z[:len(a) - s]
        a[s:s + len(z)] += z * np.array([1 - max(pan, 0), 1 + min(pan, 0)], np.float32)
    a = a[int(.6 * SR):int((.6 + dur) * SR)]
    return a / (np.sqrt((a ** 2).mean()) + 1e-9) * .1


def gomila():
    B = Traka()
    p = P0
    mir = [f"x_zamor{i:02d}" for i in range(12)]
    pan = [f"x_panika{i:02d}" for i in range(10)]
    # napolju
    v = uz("vetar")
    B.put(filt(v, 60, 1100), 0, -14, .8, 2.0, do=6.4)
    B.put(sum_(7.0, 90, 380) * .1, 0, -20, .5, 1.5)
    # tržni centar
    z = _gomila(mir, 33, 9)
    z = np.concatenate([filt(z[:int(2.2 * SR)], 0, 480) * .8, z[int(2.2 * SR):]])
    z = z * env([(0, .3), (2.2, .45), (3.4, 1.0), (12.4, 1.0), (13.2, .55), (23, .55), (23.6, .42), (27, .38), (29, .70), (33, 1.0)], 33)
    B.put(z, 1.6, -9.5, .5, .8, hala=.55)
    B.put(sum_(43, 70, 420) * .1, 2.6, -27, 1.5, .1, do=45.0)                      # vazduh velike hale
    for t, j in ev("a04", "smeh_dece"):
        for q, (ime, dt, db, pn) in enumerate((("x_smeh_seka", .05, -4, .25), ("x_smeh_era", .55, -6, -.15), ("x_smeh_seka", 1.35, -7, .35))):
            B.put(gl(ime), t + dt, db, .005, .1, pn, hala=.25)
    B.put(gl("x_smeh_mama"), 10.1, -9, .01, .1, -.25, hala=.3)
    # strah raste
    z = _gomila(pan, 12.5, 11, 1.0, 3200)
    z = z * env([(0, .10), (2.5, .35), (5.5, .55), (8.5, .8), (12.5, 1.1)], 12.5)
    B.put(z, 32.6, -5.5, .8, .15, do=45.12, hala=.7)
    B.put(filt(gl("x_krik1"), 300, 3200), 41.0, -11, pan=.5, hala=.9)
    B.put(filt(gl("x_krik0"), 300, 3200), 43.6, -10, pan=-.5, hala=.9)
    # mrak, pucnji, krici
    z = _gomila(pan, 10.5, 9, 1.05, 2100) * env([(0, .9), (.6, .35), (1.4, .3), (2.2, .9), (5, 1.0), (8.2, 1.0), (9.0, .5), (10.5, .2)], 10.5)
    B.put(z, 45.0, -9, .05, 1.0, hala=.8)
    sh = [t for s in ("a13", "a14") for t, _ in ev(s, "pucanj")]
    for q, t in enumerate(sh[:7]):
        if q % 2 == 0:
            B.put(filt(gl(f"x_krik{q // 2 % 3}"), 300, 3400), t + .22 + .05 * q, -9 - q % 3, pan=(-.6, .5, -.2, .7)[q // 2 % 4], hala=.9)
    # pod maskama: samo tiho cviljenje po podu
    z = _gomila(pan, 24, 3.2, .92, 900) * env([(0, .4), (6, .22), (17, .25), (17.2, 1.3), (19.5, 1.0), (22.0, .55), (24, .4)], 24)
    B.put(z, 55.0, -13, 1.0, 1.5, hala=.8)
    for t, _ in ev("a18", "gomila_pad"):
        for q in range(5):
            B.put(filt(gl(("x_krik0", "x_panika01", "x_krik2", "x_panika04", "x_panika07")[q]), 260, 3400), t + .10 + .16 * q, -8 - q, pan=(-.6, .4, .7, -.3, .1)[q], hala=.7)
    # dahtanje i plač uz majku
    B.put(dah(9.0, 1.15), 82.2, -15, .4, .6, do=91.0)
    for t, db in ((84.9, -9), (90.4, -10), (93.2, -12)):
        B.put(filt(gl("x_jecaj_seka"), 220, 6500), t, db, .05, .3, .22, do=95.0, hala=.16)
    B.put(dah(9.2, 1.0) * env([(0, .6), (9, 1.0)], 9.2), 95.0, -11, .3, .02, do=103.95)
    B.put(dah(4.0, .8), 111.2, -13, .5, .3)
    # tihi jecaji po podu dok banda govori
    z = _gomila(["x_jecaj_seka", "x_jecaj_era", "covek"], 43, .55, .92, 1100)
    B.put(z, 115, -19, 1.5, 1.0, do=158.0, hala=.9)
    # pucanj u oca: svi vrisnu, pa ništa
    z = _gomila(pan + ["x_krik0", "x_krik1", "x_krik2"], 3.0, 14, 1.0, 2600) * env([(0, 0), (.18, 1), (.9, .8), (3.0, .05)], 3.0)
    B.put(z, 158.05, -7, .02, .5, hala=.8)
    B.put(dah(2.4, 1.35), 163.4, -12, .15, .2, do=165.05)
    # usporeno bežanje: krici rastegnuti kao traka
    z = _gomila(pan + ["x_krik0", "x_krik2"], 10.0, 7, .50, 900) * env([(0, .5), (6, 1.0), (10, .9)], 10.0)
    B.put(z, 165.0, -15, .6, .02, do=174.75, hala=.9)
    B.put(filt(dah(9.6, .62, .9), 0, 2400), 165.1, -11, .4, .02, do=174.7)
    B.put(gl("x_seka_place"), 169.6, -8, .02, .2, .2, do=171.5, hala=.4)
    # posle: samo dete
    for t, _ in ev("b13", "jecaj"):
        B.put(gl("x_jecaj_era"), t + .08, -3.5, .03, .4, 0, hala=.22)
    B.put(dah(2.4, 1.0), 181.1, -13, .3, .3, do=182.7)
    B.put(gl("x_jecaj_era") * .9, 188.2, -10, .1, .8, 0, do=191.9, hala=.4)
    # napolju pred zgradom
    B.put(filt(v, 60, 1500), 201.0, -13, .05, .4, do=208.0)
    B.put(_gomila(pan[5:], 7.0, 3.0, .95, 1500), 201.2, -17, .3, .4, pan=.1)
    for ime, t, db, pn in (("x_panika09", 203.5, -7, .3), ("x_panika02", 205.6, -9, -.4), ("x_panika09", 208.7, -6, -.2), ("x_panika02", 210.0, -8, .4), ("x_panika09", 212.9, -9, .1)):
        B.put(filt(gl(ime), 260, 4200), t, db, .01, .1, pn, hala=.35 if t > 208 else .06)
    # rupa u krovu: vetar i sneg
    B.put(filt(v, 60, 1300), 220.0, -17, 1.0, 1.0, do=238.6)
    B.put(filt(v[int(4 * SR):], 90, 1500), 238.0, -14, 1.6, 2.0, do=250.0, hala=.3)
    B.put(sum_(34, 60, 300) * .1, 236.0, -25, 2.0, .3, do=270.0)
    B.put(dah(4.6, .72) * env([(0, .5), (2, 1), (4.6, .7)], 4.6), 239.3, -15, .5, .8)
    B.put(gl("x_jecaj_era"), 252.4, -10, .1, .5, -.05, hala=.12, do=255.6)
    B.put(gl("x_jecaj_era"), 262.0, -15, .3, .8, -.05, hala=.14, do=265.0)
    B.cuvaj("gomila")
    return "gomila"


# ==================== efekti ====================
def efekti1():
    B, S = Traka(), Traka()                                                      # B: prostor (može da se priguši), S: uvek čisto
    p = P0
    # koraci porodice
    for q, (t, j) in enumerate(ev("a01", "korak_sneg")):
        for k, (dt, db, pn) in enumerate(((0, 0, -.2), (.11, -3, .22), (.23, -5, .05), (.35, -4, -.05))):
            B.put(korak_sneg(), t + dt + rng.uniform(-.015, .015), db - 9 + 6 * (j - .65), pan=pn)
    for t, _ in ev("a01", "vrata"):
        w = sum_(1.5, 160, 1700) * env([(0, 0), (.35, 1), (1.1, .5), (1.5, 0)], 1.5) * .1
        B.put(w, t - .1, -5, hala=.2)
        B.put(udarac(92, .3, .8, 13), t + .02, -17, hala=.3)
        B.put(zvono((1318, 1975, 2637), 1.2, 3.2) * .1, t + .16, -4, hala=.5)
    for s in ("a02", "a03"):
        for t, j in ev(s, "korak"):
            for dt, db, v in ((0, 0, 1.0), (.13, -3, 1.2), (.27, -5, .85), (.38, -4, 1.35)):
                B.put(korak_mermer(v), t + dt + rng.uniform(-.02, .02), db - 12, pan=rng.uniform(-.4, .4), hala=.35)
    for t, j in ev("a04", "trk_deca"):
        for dt, db in ((0, 0), (.11, -2)):
            B.put(korak_mermer(1.6), t + dt, db - 9, pan=rng.uniform(-.3, .3), hala=.35)
    for t, j in ev("a05", "dlan"):
        B.put(udarac(210, .22, .5, 24) + zvono((640, 1410), .22, 22)[:int(.22 * SR)] * .25, t, -13, pan=.2)
    # razglas
    for t, _ in ev("a07", "razglas_klik"):
        B.put(udarac(120, .3, .8, 16), t, -9, hala=.4)
        B.put(uz("krc"), t + .02, -9, .002, .1, hala=.3, do=t + .5)
        B.put(tone(.34, 1900, 2650, ((1, .7), (2.01, .2))) * env([(0, 0), (.06, 1), (.22, .8), (.34, 0)], .34), t + .06, -21, hala=.4)
    B.put(zujanje(8.4), 25.1, -21, .05, .3)
    for s in ("a08", "a09", "a10", "a11", "a12"):
        for t, j in ev(s, "treper"):
            B.put(treper(j), t, -9 if s in ("a08", "a09") else -12, pan=rng.uniform(-.5, .5), hala=.4)
            B.put(klik_(.05, 300, 3500, 90), t, -13, pan=rng.uniform(-.4, .4), hala=.5)
    for s in ("a10", "a11"):
        for t, _ in ev(s, "trzaj"):
            B.put(uz("vuc3"), t - .30, -10)
            B.put(uz("platno")[int(.55 * SR):], t - .10, -11, .02)
    for t, _ in ev("a10", "plis"):
        B.put(filt(brzina(uz("tup"), 1.35), 50, 900), t, -11, hala=.25)
    for s in ("a10", "a12"):
        for t, j in ev(s, "trk"):
            for _ in range(4):
                B.put(korak_mermer(rng.uniform(.75, 1.4)), t + rng.uniform(-.1, .1), rng.uniform(-19, -10) + 4 * j, pan=rng.uniform(-.8, .8), hala=.4)
    for t in np.arange(33.2, 45.1, .085):
        B.put(korak_mermer(rng.uniform(.7, 1.3)), t + rng.uniform(-.04, .04), -25 + 9 * (t - 33) / 12, pan=rng.uniform(-.9, .9), hala=.5)
    # mrak
    for q, (t, _) in enumerate(ev("a13", "prekidac")):
        z = udarac(62 - 6 * min(q, 3), .5, 1.4, 11)
        z[:int(.02 * SR)] += rng.normal(0, .5, (int(.02 * SR), 2)).astype(np.float32)
        B.put(z, t, -3 + min(q, 2), pan=(-.4, .4, 0, .2)[q % 4], hala=.9)
        B.put(uz("meh_klik"), t, -11, pan=(-.4, .4, 0, .2)[q % 4], hala=.6)
    for s in ("a13", "a14"):
        for q, (t, j) in enumerate(ev(s, "pucanj")):
            pn = (-.45, .4, -.1, .6, .15)[q % 5]
            d = 1800 if s == "a13" else 5200
            B.put(filt(uz("pucanj"), 60, d) * .8 + np.pad(filt(pucanj_s(), 60, d), ((0, max(len(uz("pucanj")) - len(pucanj_s()), 0)), (0, 0)))[:len(uz("pucanj"))] * .6, t, -10 if s == "a13" else -5.5, .0005, .3, pan=pn, hala=.85)
            B.put(uz("boom"), t, -19 if s == "a13" else -14, .001, 1.5, do=t + 2.5)
    for t, _ in ev("a14", "varnice"):
        B.put(uz("prask"), t, -7, hala=.4)
        B.put(uz("struja")[int(5.0 * SR):int(6.4 * SR)], t, -12, .01, .4, hala=.3)
    for t, _ in ev("a14", "lampa_pad"):
        B.put(uz("metal_udar"), t - .56, -8, hala=.6)
        B.put(uz("staklo2"), t + .02, -5, pan=.2, hala=.6)
        B.put(staklo(1.4, 40), t + .05, -9, hala=.5)
    # eksplozija ulaza
    for t, _ in ev("a15", "eksplozija"):
        B.put(uz("vuc1")[::-1], t - 1.42, -13, .2, .01, do=t)
        for ime, dt, db in (("udar_eho", -.35, 0), ("udar_dub", -.50, -2), ("staklo_udar", -.50, -3), ("urusavanje", .05, -3), ("tutnjava", 0, -7), ("boom", 0, -3)):
            B.put(uz(ime), t + dt, db, .001, .6, hala=.5)
        B.put(staklo(2.6, 130), t + .10, -6, hala=.6)
        B.put(tone(1.6, 52, 24) * env([(0, 1), (1.6, 0)], 1.6) * .8, t, -3)
        for k in range(26):
            B.put(filt(brzina(uz("tup"), rng.uniform(1.1, 2.2)), 120, 3000), t + .7 + rng.gamma(2, .55), rng.uniform(-26, -14), pan=rng.uniform(-.9, .9), hala=.6)
    for t in np.sort(rng.uniform(54, 233, 210)):                                 # vatra pucketa
        if not (103.9 < t < 111 or 192 < t < 208):
            B.put(klik_(.012, 1200, 7000, 200), t, rng.uniform(-30, -19), pan=rng.uniform(-.8, .8), hala=.3)
    # maske
    for q, (t, j) in enumerate(ev("a16", "oci")):
        pn = (0, -.4, .4, -.7, .7, -.2, .2)[q % 7]
        B.put(zvono((392, 587, 831) if q == 0 else (523 + 40 * q, 1187), 1.8, 3.0) * .12, t, 1 if q == 0 else -6, pan=pn, hala=.9)
        B.put(udarac(58, 1.2, .2, 5), t, -9 if q == 0 else -20, hala=.5)
    for s in ("a16", "a17", "a22", "a23", "b05"):
        L = ev(s, "cizma")
        for q, (t, j) in enumerate(L):
            db = dict(a16=-13, a17=-8, a22=-13, a23=-8, b05=-9)[s] + 6 * (j - .8)
            B.put(cizma(), t, db, pan=(-.12, .12)[q % 2], hala=.45)
            if s in ("a16", "a17", "a22"):
                for _ in range(3):
                    B.put(cizma(), t + rng.uniform(.02, .16), db - rng.uniform(5, 11), pan=rng.uniform(-.7, .7), hala=.5)
    for t, _ in ev("a16", "udar_bas"):
        B.put(uz("udar_sint"), t - .33, -4, hala=.3)
        B.put(uz("boom"), t, -5)
        B.put(uz("rast_bum")[:int(1.76 * SR)], t - 1.76, -9, .2, .01)
    for t, _ in ev("a17", "staklo"):
        B.put(uz("staklo3"), t, -3, hala=.4)
        B.put(uz("sitno")[int(.45 * SR):], t + .03, -5, hala=.3)
        B.put(cizma(), t, -3, hala=.4)
    # vođa
    for t, _ in ev("a18", "megafon_dize"):
        B.put(uz("platno")[int(.5 * SR):], t - .25, -15, .05, hala=.2)
        B.put(uz("meh_klik"), t + .12, -12, hala=.4)
    for t, _ in ev("a18", "mikrofonija"):
        B.put(tone(.60, 2350, 3050, ((1, 1), (1.5, .25), (2.02, .3))) * env([(0, 0), (.06, 1), (.35, .8), (.60, 0)], .60), t - .05, -21, hala=.6)
    B.put(sum_(9.4, 120, 1500) * .1 * (1 + .5 * np.sin(np.arange(int(9.4 * SR)) / SR * 9))[:, None].astype(np.float32), 64.2, -20, .3, .5, hala=.2)
    for t, _ in ev("a18", "gomila_pad"):
        for q in range(26):
            B.put(filt(brzina(uz("tup"), rng.uniform(.7, 1.1)), 40, 1500), t + .05 + rng.gamma(2.2, .22), rng.uniform(-20, -10), pan=rng.uniform(-.9, .9), hala=.6)
            if q % 3 == 0:
                B.put(uz("platno")[int(.5 * SR):], t + rng.uniform(0, 1.2), rng.uniform(-24, -16), pan=rng.uniform(-.8, .8), hala=.3)
        for q in range(9):                                                       # svi vratovi krcnu u istom trenutku
            B.put(klik_(.014, 700, 5200, 150), t - .10 + q * .017, -12 - q * .5, pan=rng.uniform(-.7, .7), hala=.3)
    for s in ("a19", "a20"):
        for t, j in ev(s, "telo"):
            B.put(filt(brzina(uz("tup"), .82), 35, 1700), t, -11 + 8 * (j - .5), pan=rng.uniform(-.5, .5) * (j < 1), hala=.35)
            B.put(uz("platno")[int(.55 * SR):], t - .06, -15 + 8 * (j - .5), .02, hala=.15)
    B.put(uz("vuc3"), 78.72, -13)
    for t, _ in ev("a21", "stisak"):
        B.put(uz("platno")[int(.60 * SR):], t - .05, -13, .03)
    for t, _ in ev("a22", "vrisak"):
        S.put(filt(gl("x_vrisak_seka"), 260, 8000), t, -.5, .01, .2, .15, hala=.55)
    # utrnuli sluh
    S.put(zujalica(9.6), 94.7, -27, .3, .05, do=104.0)
    for s in ("a24", "a25", "a27"):
        for t, j in ev(s, "srce"):
            S.put(srce(), t, -6 + 5 * (j - 1))
    for t, _ in ev("a25", "udarac_tup"):
        S.put(filt(uz("udarac"), 30, 700), t - .06, 0, hala=.5)
        S.put(filt(uz("boom"), 0, 300), t, -10, .001, 1.0, do=t + 2)
    for t, j in ev("a25", "repetiranje"):
        S.put(filt(uz("meh_klik"), 150, 2300), t - .08, -3, hala=.45)
        S.put(filt(uz("cegrt2")[int(1.38 * SR):], 200, 2600), t + .16, 0, .002, hala=.45)
    for t, _ in ev("a25", "treptaj"):
        S.put(filt(udarac(70, .18, .4, 22), 0, 300), t, -20)
    # želja
    for t, _ in ev("a26", "glic_ulaz"):
        S.put(uz("glitch1"), t - .02, -5, .001)
        S.put(uz("subhit")[int(3.0 * SR):], t - .40, -13, .05, .5, do=t + 1.6)
        S.put(uz("vuc2")[::-1][:int(.9 * SR)], t - .5, -10, .1, .1)
    z = _gomila([f"x_zamor{i:02d}" for i in range(12)], 5.2, 7)
    S.put(z, 104.1, -13, .3, .01, do=109.05, hala=.5)
    for ime, t, db, pn in (("x_smeh_seka", 104.9, -7, .3), ("x_smeh_era", 105.7, -9, -.2), ("x_smeh_mama", 106.4, -11, -.35), ("x_smeh_seka", 107.3, -8, .25)):
        S.put(gl(ime), t, db, .01, .1, pn, hala=.35, do=109.05)
    for t, j in ev("a26", "zec_iza"):
        S.put(filt(cizma(), 0, 420), t, -7 + 7 * (j - 1), hala=.6)
    for q, (t, j) in enumerate(ev("a26", "glic")):
        S.put(uz("static") if q % 2 else uz("krc")[:int(.4 * SR)], t, -17 + 7 * j, .001, .03, pan=rng.uniform(-.5, .5))
    for t, _ in ev("a26", "glic_crveno"):
        S.put(uz("glitch1"), t, -3, .001, do=111.0)
        S.put(uz("glic2"), t + .1, -7, .01, .01, do=111.0)
        S.put(tone(1.95, 55, 118, ((1, 1), (2, .6), (3, .4))) * env([(0, .3), (1.95, 1)], 1.95), t, -15, .01, .003, do=111.0)
        S.put(sum_(1.95, 900, 8000) * .1 * env([(0, .1), (1.95, 1)], 1.95), t, -9, .01, .002, do=111.0)
        S.put(tone(1.6, 41.2, 82.4, ((1, 1), (1.02, .9))) * env([(0, 0), (1.6, 1)], 1.6), t - 1.6, -20, .05, .01)
    for t, _ in ev("a27", "zenica"):
        S.put(uz("metal_udar"), t - .58, -7, .05, hala=.3)
        S.put(uz("boom"), t, -7, .001, 1.0, do=t + 2.4)
    B.cuvaj("efekti1")
    S.cuvaj("cisto1")
    return "efekti1"


def efekti2():
    B, S = Traka(), Traka()
    p = P0
    # udarac i oružje
    for t, _ in ev("b01", "udarac"):
        B.put(uz("vuc3"), t - .46, -9)
        B.put(uz("udarac"), t - .07, .5, .0005, hala=.4)
        B.put(brzina(uz("tup"), .8), t + .30, -5, hala=.4)
        B.put(uz("boom"), t, -14, .001, 1.0, do=t + 1.8)
        B.put(filt(gl("covek"), 150, 3000)[:int(.30 * SR)], t + .05, -5, .005, .12, hala=.25)
    for s in ("b01", "b02", "b07", "b11"):
        for t, _ in ev(s, "okidac"):
            B.put(uz("meh_klik"), t - .08, -5 if s != "b07" else -8, hala=.35)
            B.put(uz("cegrt2")[int(1.36 * SR):], t + .05, -3, .002, hala=.3)
    B.put(udarac(140, .2, .8, 20), 123.62, -11, hala=.5)                         # mikrofon
    B.put(tone(.42, 1400, 1750, ((1, 1), (2, .3))) * env([(0, 0), (.1, 1), (.42, 0)], .42), 123.55, -24, hala=.6)
    for t, _ in ev("b03", "smeh_krim"):
        S.put(mikrofon(gl("x_smeh_krim2")), max(t, 132.18), 0, .01, .1, hala=.5)
    # poziv
    for t, _ in ev("b04", "telefon_tipka"):
        for k, (a, b) in enumerate(((697, 1209), (697, 1209), (941, 1336))):     # 110, japanska policija
            S.put(filt((tone(.11, a) + tone(.11, b)) * .5, 500, 3000), t + .02 + .24 * k, -19, .004, .01)
            S.put(uz("klik")[int(.18 * SR):], t + .24 * k, -20)
    for t, _ in ev("b05", "telefon_zvono"):
        z = tone(.95, 400) * (1 + np.sin(2 * np.pi * 16 * np.arange(int(.95 * SR)) / SR))[:, None].astype(np.float32) * .5
        S.put(filt(z, 300, 3200), t - .72, -21, .01, .02, do=t + .22)
        S.put(uz("klik2")[int(.18 * SR):], t + .24, -19)
        S.put(filt(rms_to(brzina(gl("polic1"), 1.12), -20), 420, 2900), t + 1.60 + .95, -21, .02, .1, do=t + 4.7)
    B.put(dah(10.5, .75, 1.0), 138.2, -19, .5, .5, do=149.2)
    for s in ("b06", "b07", "b10"):
        for t, j in ev(s, "tkanina"):
            B.put(uz("platno")[int(.52 * SR):], t - .06, -13 + 8 * (j - .7), .03, hala=.15)
    for t in np.arange(144.3, 157.9, .86):                                       # očevo srce
        S.put(srce(), t, -19 + 6 * (t - 144) / 14, do=158.0)
    # pucanj u oca (ne vidi se)
    for t, _ in ev("b08", "pucanj_blizu"):
        S.put(uz("pucanj"), t - .06, 1.5, .0005, .3, hala=.8)
        S.put(pucanj_s(), t, .5, .0005, .2, hala=.7)
        S.put(uz("udar_eho"), t - .35, -3, .2, .6, hala=.3)
        S.put(uz("boom"), t, -3, .001, 1.2, do=t + 4)
        S.put(zujalica(5.6), t + .12, -19, .05, 1.0)
        if t < 160:
            S.put(srce(), t + 1.7, -7)
            S.put(srce(), t + 2.75, -9)
    for t, _ in ev("b08", "kesa"):
        S.put(uz("kesa")[int(.9 * SR):], t - .22, -4, .03, .4, pan=.1, hala=.25)
        S.put(brzina(uz("tup"), 1.1), t + .02, -9, hala=.25)
        for dt, d, pn, db in ((.10, 1.7, .05, -12), (.24, 1.5, .4, -14), (.31, 1.9, -.35, -15), (.52, 1.4, .6, -17), (.70, 1.2, -.1, -18)):
            mandarina_put(S, t + dt, d, pn, db, do=161.05)
    # vođin smeh
    S.put(megafon(gl("x_smeh_vodja")), p["b09"] + 1.70, .5, .01, .2, hala=.55)
    for t, _ in ev("b09", "tisina"):
        S.put(uz("vuc2"), t - .85, -14, .1)
        for k in range(3):
            S.put(srce(), t + .25 + .62 * k, -9)
    # majka beži: usporeni koraci
    for q, (t, j) in enumerate(ev("b10", "korak_spor")):
        S.put(filt(brzina(uz("tup"), .46), 25, 330), t, -5, pan=(-.15, .15)[q % 2], hala=.6)
        S.put(filt(brzina(uz("platno")[int(.5 * SR):], .5), 80, 900), t + .1, -15, .05, hala=.2)
    for t in np.arange(165.3, 174.6, .93):
        S.put(srce(), t, -8, do=174.7)
    for t, _ in ev("b11", "smeh_krim"):
        S.put(mikrofon(gl("x_smeh_krim")), t + .06, -2, .01, .1, hala=.55)
    for t, _ in ev("b11", "pucanj_blizu"):
        S.put(uz("pucanj"), t - .06, 0, .0005, .3, hala=.9)
        S.put(pucanj_s(), t, 0, .0005, .2, hala=.8)
        S.put(uz("boom"), t, -3, .001, 1.6, do=t + 5)
        S.put(uz("udar_eho"), t - .35, -5, .2, .6, hala=.3)
        S.put(zujalica(7.5, 5700), t + .10, -21, .05, 1.5)
    for t, _ in ev("b12", "telo"):
        S.put(filt(brzina(uz("tup"), .62), 25, 600), t, -4, hala=.5)
        S.put(filt(uz("platno")[int(.55 * SR):], 100, 2500), t - .05, -14, .03, hala=.3)
        S.put(filt(brzina(uz("tup"), 1.4), 60, 800), t + .85, -19, hala=.3)
    for t in np.arange(178.2, 190.5, 1.25):
        S.put(srce(), t, -12 - 5 * (t - 178) / 12)
    for q, (t, j) in enumerate(ev("b14", "glic")):
        S.put(uz("krc")[:int(.35 * SR)] if q % 2 else uz("static"), t, -8 + 1.0 * q, .001, .02, do=192.0)
    # traka
    T = lambda v, d: (ev("c01", v) or [(p["c01"] + d, 1)])[0][0]
    a, b, c = T("traka_puca", 0), T("premotavanje", .5), T("pauza", 3.6)
    S.put(uz("bic"), a - .33, -4, .1, hala=.1)
    S.put(uz("krc"), a, -3, .001, .05)
    S.put(sum_(.52, 700, 9000) * .1, a, -4, .002, .02, do=b)
    for q, t in enumerate(np.arange(b, c - .05, 1.05)):
        S.put(brzina(uz("premotaj"), 1.55 + .18 * q), t, -8, .01, .05, do=c)
    d = c - b
    w = tone(d, 520, 1500, ((1, 1), (2, .5), (3, .3), (5, .15))) * (.65 + .35 * np.sin(2 * np.pi * np.cumsum(np.linspace(17, 31, int(d * SR))) / SR))[:, None].astype(np.float32)
    S.put(filt(w, 400, 5200), b, -24, .05, .02, do=c)
    S.put(sum_(d, 1800, 8500) * .1 * (rng.random((int(d * SR), 1)) ** 3 * 2).astype(np.float32), b, -14, .02, .01, do=c)
    S.put(uz("klik2")[int(.17 * SR):], c, 0, .001)
    S.put(uz("meh_klik"), c - .02, -8)
    S.put(zujanje(3.0), c, -19, .01, .05, do=T("sirene_ulaz", 6.45))
    S.put(sum_(3.0, 2500, 9000) * .1, c, -30, .01, .05, do=T("sirene_ulaz", 6.45))
    for q, (t, _) in enumerate(ev("c01", "nestaje")):
        S.put(uz("zamah")[::-1][int(.35 * SR):], t - .62, -10, .2, .004, do=t)
        S.put(udarac(64 - 7 * q, .9, .3, 6), t, -5 + q, hala=.35)
        S.put(uz("static"), t, -11, .001, .03)
    for t, _ in ev("c01", "glic"):
        S.put(uz("glitch1"), t, -6, .001)
    # sirene: izdaleka pa ispred same zgrade
    t = T("sirene_ulaz", 6.45)
    x = sirena(3.0, .05)
    B.put(filt(x, 0, 900) * env([(0, .1), (2.0, .6), (3.0, 1.0)], 3.0), t, -8, .2, .1, hala=.5, do=201.0)
    B.put(filt(sirena(3.0, .45, 6.9), 0, 700) * env([(0, 0), (3.0, .8)], 3.0), t, -10, .2, .1, -.5, hala=.5, do=201.0)
    B.put(sirena(7.3, .44), 201.0, -6.5, .01, .3, .35, do=208.1)
    B.put(sirena(7.3, .10, 6.8, 452, 900), 201.0, -8.5, .01, .3, -.45, do=208.1)
    B.put(uz("sirena")[int(9 * SR):], 201.0, -15, .4, .5, .1, do=208.1)
    for t, k in ((202.0, 0), (204.4, 1)):                                        # kočenje i vrata
        B.put(filt(sum_(.7, 700, 2600), 0, 9000) * .1 * env([(0, 0), (.25, 1), (.7, 0)], .7), t, -10, pan=(-.4, .5)[k])
        B.put(brzina(uz("tup"), 1.0), t + 1.0, -9, pan=(-.4, .5)[k])
    B.put(filt(sirena(26, .2, 7.3), 0, 620), 208.0, -20, .3, 3.0, .3, do=233.0, hala=.4)
    for s in ("c02", "c03"):
        for t, _ in ev(s, "trk_policija"):
            for q in range(18 if s == "c02" else 22):
                B.put(cizma(), t + q * .105 + rng.uniform(-.03, .03), rng.uniform(-17, -10) + (2 if s == "c03" else 0), pan=rng.uniform(-.7, .7), hala=.1 if s == "c02" else .4)
    for t in (208.6, 209.4, 210.3, 211.7, 213.0):                                # štitovi
        B.put(zvono((310, 742, 1190), .5, 14) * .25, t, -10, pan=rng.uniform(-.5, .5), hala=.4)
    for t in (212.9, 213.05, 213.22, 213.36):                                    # lampe
        B.put(uz("klik")[int(.18 * SR):], t, -11, pan=rng.uniform(-.6, .6), hala=.3)
    for t, _ in ev("c03", "svist"):
        B.put(uz("vuc1"), t - .53, -6, hala=.2)
    # harpuni
    for t, j in ev("c04", "repetiranje"):
        B.put(uz("cegrtaljka"), t - .30, -11, .02, hala=.3)
        B.put(uz("meh_klik"), t + .30, -6, hala=.4)
    for q, (t, _) in enumerate(ev("c04", "harpun")):
        pn = (-.5, .1, .5, -.2)[q % 4]
        B.put(pucanj_s(), t, -8, .0005, .2, pan=pn, hala=.4)
        B.put(uz("bic"), t - .30, -7, .1, pan=pn, hala=.3)
        B.put(uze_zuji(1.5), t + .03, -10, pan=pn, hala=.3)
    for q, (t, _) in enumerate(ev("c04", "kuka")):
        pn = (-.5, .1, .5, -.2)[q % 4]
        B.put(uz("metal_udar"), t - .58, -6 - q, .05, pan=pn, hala=.4)
        B.put(zvono((523, 1187, 1870, 2950), .9, 6) * .20, t, -6, pan=pn, hala=.5)
        B.put(staklo(.9, 16), t + .03, -9, pan=pn, hala=.5)
    # helikopter
    h = helikopter(20.5)
    h = h * env([(0, .9), (8.6, .9), (9.2, .62), (11.0, .55), (13.1, .62), (14.2, .8), (17.4, .55), (18.9, .18), (20.4, 0)], 20.5)
    pr = env([(0, 0), (13.0, 0), (13.4, 1), (20.5, 1)], 20.5)                    # u hali se čuje kroz krov
    h = h * (1 - pr) + filt(h, 0, 1500) * pr
    B.put(h, 220.0 - .5, -3.5, .5, .5, hala=.12)
    for t, _ in ev("c05", "cekrk"):
        z = tone(7.6, 88, 112, ((1, 1), (2, .7), (3, .5), (5, .3), (8, .2)))
        B.put(filt(z, 150, 2600) * .3, t, -14, .1, .4, hala=.2, do=229.0)
        B.put(uze_zuji(3.0), t, -18, .1, .3, -.3, hala=.2)
    B.put(uz("struja")[int(5 * SR):int(6 * SR)], 226.4, -17, .02, .3, hala=.3)
    for t, _ in ev("c06", "helikopter_dalje"):
        B.put(uz("vuc2"), t - .8, -9, .1)
    # krik i tišina
    S.put(uz("udar_dub"), 235.72 - .5, -9, .1, .5, hala=.5)
    for t, _ in ev("c07", "tkanina"):
        S.put(uz("platno")[int(.55 * SR):], t, -18, .05, hala=.2)
    # policajci nalaze dete
    for q, t in enumerate((245.35, 245.95, 246.5, 247.2, 247.75, 249.3)):
        S.put(filt(cizma(), 40, 4200), t, -13 + 1.0 * q, pan=(.25, -.1)[q % 2], hala=.35)
    for t, _ in ev("c08", "lampa_nadje"):
        S.put(uz("klik")[int(.18 * SR):], t, -13, hala=.3)
    for t, _ in ev("c08", "radio"):
        r = filt(np.tanh(rms_to(brzina(gl("polic2")[::-1], 1.06), -20) * 6) * .3, 620, 2700, 6)
        S.put(uz("static"), t, -14, .002)
        S.put(r[:int(1.5 * SR)], t + .22, -13, .01, .05, .25, hala=.15)
        S.put(tone(.09, 1050), t + 1.8, -24, .004, .02, .25)
    for t in (247.9, 259.5, 264.4):
        r = filt(np.tanh(rms_to(brzina(gl("insp1")[::-1], 1.1), -20) * 6) * .3, 700, 2500, 6)
        S.put(r[:int(.8 * SR)], t, -24, .02, .1, -.5, hala=.3)
    S.put(filt(sirena(26, .7, 7.8), 0, 520), 244.5, -27, 2.5, 3.0, .2, do=268.0, hala=.5)
    for t, _ in ev("c09", "zagrljaj"):
        S.put(uz("platno")[int(.45 * SR):], t - .25, -7, .06, .2)
        S.put(filt(brzina(uz("tup"), .7), 30, 420), t, -14)
    for t, _ in ev("c09", "stisak"):
        S.put(uz("platno")[int(.62 * SR):], t - .05, -13, .05)
    for t, _ in ev("c10", "papir"):
        S.put(uz("list"), t - .15, -11, .02)
    for t, _ in ev("c12", "belo"):
        S.put(uz("rast2")[int(1.6 * SR):], t + .02, -19, .5, .004, do=270.0, hala=.3)
    # naslov
    for t, _ in ev("c13", "naslov"):
        S.put(uz("boom"), t, -13, .001, 1.5, do=t + 2.2)
    for t, _ in ev("c13", "glic"):
        S.put(uz("glitch1"), t, -5, .001)
        S.put(uz("boom"), t, -7, .001, 1.0)
        S.put(tone(.24, 1000, None, ((1, 1), (3, .3))) * .06, t, 0)
    B.cuvaj("efekti2")
    S.cuvaj("cisto2")
    return "efekti2"


# ==================== miks ====================
def _obv(a, nap=.05, pus=.40):
    """Koliko se glas čuje (0–1), za sklanjanje muzike."""
    k = 480
    n = len(a) // k
    e = np.sqrt((a[:n * k] ** 2).mean(-1).reshape(n, k).mean(1))
    x = np.clip(e / .035, 0, 1)
    y, g, ka, kr = np.zeros(n), 0.0, 1 - np.exp(-k / SR / nap), 1 - np.exp(-k / SR / pus)
    for i in range(n):
        g += (x[i] - g) * (ka if x[i] > g else kr)
        y[i] = g
    y = np.concatenate([y[6:], np.zeros(6)])                                     # skloni se malo pre reči
    return np.interp(np.arange(len(a)) / k, np.arange(n) + .5, y).astype(np.float32)[:, None]


def miks():
    u = lambda i: (np.load(f"zv/{i}_a.npy"), np.load(f"zv/{i}_h.npy"))
    V, Vh = u("glasovi")
    d = _obv(V)
    # prigušen sluh: pod (01:35), posle pucnjeva, usporeno bežanje
    tt = np.arange(N) / SR
    g = np.interp(tt, [0, 94.9, 95.1, 103.98, 104.0, 158.08, 158.3, 160.4, 162.0, 164.9, 165.3, 174.70, 176.5, 179.0, 192.0, N], [0, 0, 1, 1, 0, 0, 1, .8, 0, 0, .85, .95, .95, .6, 0, 0]).astype(np.float32)[:, None]
    E, Eh = u("efekti1")
    a, b = u("efekti2")
    E += a
    Eh += b
    G, Gh = u("gomila")
    db = lambda x: 10 ** (x / 20)
    dg = 1 - d * (1 - db(-6.0))
    E *= 1 - d * (1 - db(-2.0))
    E += G * dg
    Eh += Gh * dg
    del G, Gh, a, b
    X = E * (1 - g) + filt(E, 0, 470, 2) * g * 1.3
    H = Eh * (1 - .75 * g)
    del E, Eh
    M, Mh = u("muzika")
    dm = 1 - d * (1 - db(-7.5))
    X += M * dm
    H += Mh * dm + (0 if os.environ.get("BEZ") else Vh)
    del M, Mh, Vh
    for i in ("cisto1", "cisto2"):
        a, b = u(i)
        X += a * (1 - d * (1 - db(-2.0)))
        H += b
    if os.environ.get("BEZ"):                                                   # isti miks bez replika, za merenje razumljivosti
        V = V * 0
    X += V
    H = konv(H, odjek()) * .52
    # odjek se preseče na rezovima koji menjaju prostor
    kap = np.ones(N, np.float32)
    for t, w in ((104.0, .5), (111.0, .5), (192.0, 1.0), (201.0, .6), (270.0, .4)):
        i, j = int(t * SR), int((t + w) * SR)
        kap[i:j] *= np.linspace(0, 1, j - i, dtype=np.float32) ** 2
        m = int(.02 * SR)
        kap[i - m:i] *= np.linspace(1, 0, m, dtype=np.float32)
    X += H * kap[:, None]
    # premotavanje: isti čin pušten unazad, deset puta brže
    c0, c1 = P0["c01"] + .5, P0["c01"] + 3.6
    k, z = 11.0, []
    for od in (191, 175.5, 160.5, 133, 110.5, 80, 62, 46, 24, 9):
        s = filt(X[int((od - 3.4) * SR):int(od * SR)][::-1], 0, 1900)
        z.append(brzina(s, k))
    z = np.concatenate(z)[:int((c1 - c0) * SR)]
    z = rms_to(np.tanh(rms_to(z, -14) * 1.6), -19)
    X[int(c0 * SR):int(c0 * SR) + len(z)] += z * np.interp(np.arange(len(z)), [0, 2000, len(z) - 3000, len(z)], [0, 1, 1, 0])[:, None].astype(np.float32)
    X[:int(.05 * SR)] *= np.linspace(0, 1, int(.05 * SR))[:, None]
    X[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR))[:, None]
    X = filt(X, 26, 18500, 2)
    print("vrh pre ograničenja", round(float(np.abs(X).max()), 2))
    X *= db(float(os.environ.get("DOBIT", "2.0")))
    lim = np.abs(X) > .5
    X = np.where(lim, np.sign(X) * (.5 + .5 * np.tanh((np.abs(X) - .5) / .5)), X).astype(np.float32)
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af",
                          "aresample=192000,alimiter=limit=0.84:level=false:attack=3:release=70,aresample=48000", "-c:a", "pcm_s24le", "miks_b.wav" if os.environ.get("BEZ") else "miks.wav"], stdin=subprocess.PIPE)
    r.communicate(X.astype(np.float32).tobytes())
    return "miks"


TRAKE = dict(muzika=muzika, gomila=gomila, efekti1=efekti1, efekti2=efekti2, glasovi=glasovi)


def _radi(ime):
    global rng
    import time
    import zalat
    zalat.rng = np.random.default_rng(sum(map(ord, ime)))
    globals()["rng"] = zalat.rng
    t = time.time()
    TRAKE[ime]()
    return f"{ime} {time.time() - t:.0f}s"


if __name__ == "__main__":
    zel = sys.argv[1].split(",") if len(sys.argv) > 1 else list(TRAKE)
    tr = [k for k in zel if k in TRAKE]
    if tr:
        with ProcessPoolExecutor(min(len(tr), 4)) as ex:
            print(" · ".join(ex.map(_radi, tr)), flush=True)
    miks()
