#!/usr/bin/env python3
"""ERĀ · uzorak 02 · „Božićno veče" — glasovi i miks zvuka (48 kHz stereo).

Ulazi: cues.json (iz montaže, sa listom događaja), boom.mp3, subhit.mp3, glitch1.mp3, static.mp3
       i Open JTalk (paketi open-jtalk, open-jtalk-mecab-naist-jdic, hts-voice-nitech-jp-atr503-m001).
Glasovi su sintetički i traže potpis: „Mei" (MMDAgent) i „NIT ATR503 M001",
oba Nagoya Institute of Technology, CC BY 3.0. Putanje se menjaju preko MEI_DIR i M001.
Muzička kutija svira „Tihu noć" (F. K. Gruber, 1818, javno dobro); svaka nota je ovde sintetizovana.

Izlaz: mix.wav i subs.json (vremena titlova prema stvarnom glasu).
Pokretanje: uzorak02_zvuk.py            ceo miks
            uzorak02_zvuk.py bezglasa   isti miks bez replika (mix_b.wav), za merenje razumljivosti
"""
import json
import os
import subprocess
import sys

import numpy as np

SR = 48000
BEZ = len(sys.argv) > 1 and sys.argv[1] == "bezglasa"
MEI = os.environ.get("MEI_DIR", "../npmv/a/package/voice/mei")
M001 = os.environ.get("M001", "/usr/share/hts-voice/nitech-jp-atr503-m001/nitech_jp_atr503_m001.htsvoice")
DIC = "/var/lib/mecab/dic/open-jtalk/naist-jdic"
C = json.load(open("cues.json"))
EV = C.pop("_ev")
N = int(C["kraj"] * SR)
rng = np.random.default_rng(1224)
mix = np.zeros((N, 2), np.float32)


# ---------- alat ----------
def load(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


def fade(a, i=0.02, o=0.02):
    n, m = min(int(i * SR), len(a)), min(int(o * SR), len(a))
    if n:
        a[:n] *= np.linspace(0, 1, n, dtype=np.float32)[:, None]
    if m:
        a[-m:] *= np.linspace(1, 0, m, dtype=np.float32)[:, None]
    return a


def put(a, t, db=0.0, i=0.003, o=0.02, pan=0.0, do=None):
    """do: posle tog trenutka zvuka više nema (rez)."""
    a = np.asarray(a, np.float32).copy()
    if do is not None:
        a = a[:max(int((do - t) * SR), 0)]
        o = min(o, .004)
    if not len(a):
        return
    a = fade(a, i, o) * 10 ** (db / 20)
    if pan:
        a = a * np.array([min(1, 1 - pan), min(1, 1 + pan)], np.float32)
    s = int(t * SR)
    if s < 0:
        a, s = a[-s:], 0
    e = min(s + len(a), N)
    if e > s:
        mix[s:e] += a[:e - s]


def rms_to(a, db):
    return a * (10 ** (db / 20) / (np.sqrt((a ** 2).mean()) + 1e-9))


def filt(a, lo=0, hi=1e9, soft=.25):
    f = np.maximum(np.fft.rfftfreq(len(a), 1 / SR), 1)
    g = np.ones(len(f))
    if lo:
        g *= 1 / (1 + (lo / f) ** (1 / soft))
    if hi < 1e8:
        g *= 1 / (1 + (f / hi) ** (1 / soft))
    return np.fft.irfft(np.fft.rfft(a, axis=0) * g[:, None], len(a), axis=0).astype(np.float32)


def sum_(dur, lo, hi):
    a = filt(rng.normal(0, 1, (int(dur * SR), 2)).astype(np.float32), lo, hi)
    return a / (np.sqrt((a ** 2).mean()) + 1e-9)


def tone(dur, f0, f1=None, h=((1, 1.0),)):
    t = np.arange(int(dur * SR)) / SR
    f = f0 if f1 is None else f0 * (f1 / f0) ** (t / dur)
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR
    a = sum(k * np.sin(ph * m) for m, k in h)
    return np.stack([a, a], -1).astype(np.float32)


def env(pts, dur):
    t = np.arange(int(dur * SR)) / SR
    return np.interp(t, [p[0] for p in pts], [p[1] for p in pts]).astype(np.float32)[:, None]


def brzina(a, k):
    """Čita zvuk brzinom k (broj ili niz): menja i tempo i visinu, kao traka."""
    if np.isscalar(k):
        x = np.arange(int(len(a) / k)) * k
    else:
        x = np.cumsum(k)
        x = x[x < len(a) - 1]
    return np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in (0, 1)], -1).astype(np.float32)


def room(a, wet, d=.031, rep=.8):
    o = np.concatenate([a, np.zeros((int(rep * SR), 2), np.float32)])
    for k, g in ((1, .5), (1.7, .36), (2.9, .25), (4.3, .16), (6.7, .1)):
        s = int(d * k * SR)
        o[s:s + len(a)] += a[:, ::-1] * g * wet
    return o


def hala(a, wet=.5, t60=2.6, hi=4200):
    """Velika hala: konvolucija sa šumom koji se gasi."""
    n = int(t60 * SR)
    ir = rng.normal(0, 1, (n, 2)) * np.exp(-6.9 * np.arange(n) / n)[:, None]
    ir[:int(.012 * SR)] = 0
    ir = filt(ir.astype(np.float32), 120, hi)
    ir /= np.sqrt((ir ** 2).sum(0))
    m = len(a) + n
    q = 1 << int(np.ceil(np.log2(m)))
    r = np.fft.irfft(np.fft.rfft(a, q, axis=0) * np.fft.rfft(ir, q, axis=0), q, axis=0)[:m].astype(np.float32)
    r *= wet
    r[:len(a)] += a
    return r


# ---------- glasovi ----------
def reci(tekst, glas, **o):
    ime = f"/tmp/ojt_{os.getpid()}.wav"
    c = ["open_jtalk", "-x", DIC, "-m", M001 if glas == "m" else f"{MEI}/mei_{glas}.htsvoice", "-ow", ime]
    for k, v in o.items():
        c += ["-" + k, str(v)]
    subprocess.run(c, input=tekst.encode(), check=True)
    a = load(ime)
    os.remove(ime)
    e = np.sqrt(np.convolve((a ** 2).mean(-1), np.ones(480) / 480, "same"))
    i = np.where(e > e.max() * .03)[0]
    return a[max(i[0] - 960, 0):i[-1] + 2400]


def zgusni(a, k=3.0):
    """Blag kompresor: tihi slogovi izađu napred, da se glas razume i kroz buku."""
    a = a / (np.abs(a).max() + 1e-9)
    e = np.sqrt(np.convolve((a ** 2).mean(-1), np.hanning(1920) / np.hanning(1920).sum(), "same"))[:, None]
    g = (np.maximum(e, .02) / .2) ** (1 / k - 1)
    return (a * np.minimum(g, 5)).astype(np.float32)


titl = []


def replika(a, t, db, kraj=.35, traje=None, **k):
    """traje: dužina samog glasa u sekundama, bez odjeka (za titl)."""
    a = rms_to(a, -20)
    if not BEZ:
        put(a, t, db, .01, .05, **k)
    titl.append([round(t - .08, 2), round(t + (traje or len(a) / SR) + kraj, 2)])


def razglas(a, pogon=2.2):
    b = filt(zgusni(a), 420, 3300, .12)
    return filt(np.tanh(b * pogon * 3) / 2, 380, 4200, .15)


V = dict(
    sestra=reci("うさぎさん！かわいい！", "happy", a=.50, fm=4, r=1.0, jf=1.4),
    otac1=reci("さあ、もう少ししたら、帰ろうか。", "m", r=1.0, fm=0, jf=1.1),
    razglas=reci("お客様は、直ちに、館外へ、避難してください。", "normal", r=.98, fm=-1),
    otac2=reci("エラ！置いていけ！また今度、来よう。早く！", "m", r=1.25, fm=3, jf=1.5),
    vodja1=reci("死にたくなければ、床に伏せろ。", "m", r=.86, fm=-5, a=.59, jf=1.2),
    vodja2=reci("動いたやつは、死ぬ。", "m", r=.78, fm=-6, a=.59, jf=1.2),
    majka1=reci("頭を、上げちゃだめ！", "angry", r=1.2, fm=0, jf=1.3),
    majka2=reci("絶対に、だめ！", "angry", r=1.15, fm=1, jf=1.4),
    era1=reci("これは、本当じゃない。", "sad", a=.51, fm=3, r=.88),
    era2=reci("目が、覚めるんだ。", "sad", a=.51, fm=3, r=.84),
)

# ---------- žamor: dvadesetak različitih rečenica jedna preko druge ----------
FR = ["メリークリスマス。", "これ、いくらですか。", "きれいなツリーだね。", "お母さん、あれ見て。", "ケーキを買って帰ろう。", "今年も終わりですね。",
      "プレゼントは何がいい。", "いらっしゃいませ。どうぞご覧ください。", "寒かったね、中は暖かい。", "写真を撮ろうよ。"]
_p = [filt(reci(f, g, fm=m, r=r), 160, 2600) for i, f in enumerate(FR) for g, m, r in ((("normal", i % 5 - 2, .95), ("m", i % 4 - 1, 1.0)))]


def zamor(dur, br=1.0, gust=11, hi=2200):
    a = np.zeros((int(dur * SR) + SR * 4, 2), np.float32)
    for _ in range(int(dur * gust)):
        p = _p[int(rng.integers(len(_p)))]
        p = brzina(p, br * rng.uniform(.9, 1.12))
        pan = rng.uniform(-.8, .8)
        s = int(rng.uniform(0, dur + 1) * SR)
        p = p[:len(a) - s] * rng.uniform(.4, 1)
        a[s:s + len(p)] += p * np.array([1 - max(pan, 0), 1 + min(pan, 0)], np.float32)
    a = hala(filt(a, 200, hi), 1.1, 1.8, 2400)[SR:SR + int(dur * SR)]
    return a / (np.sqrt((a ** 2).mean()) + 1e-9)


# ---------- muzička kutija: „Tiha noć" ----------
def f0(n):
    return 440 * 2 ** ((n - 69) / 12)


def zubac(n, dur=2.2, jac=1.0):
    """Jedan zubac češlja: osnovni ton i dva neharmonična, brzo se gase."""
    t = np.arange(int(dur * SR)) / SR
    f = f0(n)
    a = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.6) + .38 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 7) + \
        .20 * np.sin(2 * np.pi * f * 6.2 * t) * np.exp(-t * 17)
    a[:int(.012 * SR)] += rng.normal(0, .10, int(.012 * SR)) * np.linspace(1, 0, int(.012 * SR))
    return (a * jac).astype(np.float32)


# (nota, trajanje u osminama), 6/8; bas ide na prvu i četvrtu osminu
G, A, B, C_, D, E, F = 79, 81, 83, 84, 86, 76, 77
MEL = [(G, 1.5), (A, .5), (G, 1), (E, 3)] * 2 + [(D, 2), (D, 1), (B, 3), (C_, 2), (C_, 1), (G, 3)] + \
      [(A, 2), (A, 1), (C_, 1.5), (B, .5), (A, 1), (G, 1.5), (A, .5), (G, 1), (E, 3)] * 2 + \
      [(D, 2), (D, 1), (F + 12, 1.5), (D, .5), (B, 1), (C_, 3), (E + 12, 3)]
BAS = [(60, 67), (60, 64), (60, 67), (60, 64), (55, 62), (55, 59), (60, 64), (60, 67),
       (53, 60), (53, 57), (60, 67), (60, 64), (53, 60), (53, 57), (60, 67), (60, 64), (55, 62), (55, 59), (60, 64), (60, 67)]


def kutija(osm=.295, bas=True, od=0, do=999):
    uk = sum(d for _, d in MEL[od:do]) * osm + 2.5
    a = np.zeros((int(uk * SR), 2), np.float32)

    def stavi(z, t, pan):
        s = max(int(t * SR), 0)
        z = z[:len(a) - s]
        a[s:s + len(z), 0] += z * (1 - max(pan, 0))
        a[s:s + len(z), 1] += z * (1 + min(pan, 0))
    t = 0.0
    for n, d in MEL[od:do]:
        stavi(zubac(n), t + rng.uniform(-.006, .006), (n - 81) / 26)
        t += d * osm
    if bas:
        for i, (x, y) in enumerate(BAS):
            if i * 3 * osm < t:
                stavi(zubac(x, 1.8, .42), i * 3 * osm, -.35)
                stavi(zubac(y + 0, 1.4, .26), (i * 3 + 1) * osm, -.1)
                stavi(zubac(y + 0, 1.4, .22), (i * 3 + 2) * osm, .15)
    return rms_to(a[:int((t + 2) * SR)], -20)


def zvoncici(dur, korak, db0=1.0):
    a = np.zeros((int(dur * SR), 2), np.float32)
    k = 0
    for t in np.arange(0, dur - .15, korak):
        n = int(.16 * SR)
        x = np.arange(n) / SR
        z = sum(np.sin(2 * np.pi * f * x + rng.uniform(0, 6)) for f in rng.uniform(4300, 8800, 7)) * np.exp(-x * 34)
        s = int(t * SR)
        a[s:s + n] += (z * (1 if k % 2 == 0 else .55))[:, None].astype(np.float32) * np.array([.8, 1], np.float32)
        k += 1
    return rms_to(a, -30) * db0


def udarac(f, d, sirina=.5, br=9):
    t = np.arange(int(d * SR)) / SR
    a = np.sin(2 * np.pi * (f * t + f * .9 * (1 - np.exp(-t * 18)) / 18)) * np.exp(-t * br)
    n = filt(rng.normal(0, 1, (len(t), 2)).astype(np.float32), 60, 900) * np.exp(-t * br * 2.2)[:, None] * sirina
    return (a[:, None] + n).astype(np.float32)


def srce(jac=1.0):
    a = np.concatenate([udarac(52, .22, .1, 17), udarac(46, .4, .1, 14) * .75])
    return filt(a, 28, 160) * jac


def pucanj():
    n = int(.5 * SR)
    t = np.arange(n) / SR
    a = rng.normal(0, 1, (n, 2)) * (np.exp(-t * 60) + .22 * np.exp(-t * 13))[:, None]
    a = filt(a.astype(np.float32), 90, 6500) * 1.6
    a[:, :] += (np.sin(2 * np.pi * 74 * t * np.exp(-t * 2)) * np.exp(-t * 15) * .8)[:, None]
    return np.tanh(a * 1.4).astype(np.float32)


def staklo(dur, n):
    a = np.zeros((int(dur * SR), 2), np.float32)
    for _ in range(n):
        s = int(rng.beta(1.2, 3) * (dur - .3) * SR)
        m = int(.25 * SR)
        x = np.arange(m) / SR
        z = np.sin(2 * np.pi * rng.uniform(2600, 9000) * x) * np.exp(-x * rng.uniform(18, 60)) * rng.uniform(.2, 1)
        p = rng.uniform(-.8, .8)
        a[s:s + m] += z[:, None].astype(np.float32) * np.array([1 - max(p, 0), 1 + min(p, 0)], np.float32)
    return rms_to(a, -20)


boom, hit = load("boom.mp3"), load("subhit.mp3")
gl, st = load("glitch1.mp3"), load("static.mp3")
E_ = {}
for t, v, j in EV:
    E_.setdefault(v, []).append((t, j))

CRNO = C["crno"]
UL, AT, IG, PO, ZV, RA = C["ulaz"], C["atrijum"], C["igracke"], C["porodica"], C["zvucnik"], C["razglas"]
TI, RU, MR, BA, VO, MA, PD, OK, ZE = (C[k] for k in ("tisina", "ruka", "mrak", "banda", "vodja", "majka", "pod", "oko", "zelja"))

# ==================== 1. Božić ====================
muz = kutija()
# muzika kasni i tone kad zvučnik zakrči, pa stane u kadru kad kamera skoči na zvučnik
k = np.ones(int((RA - .15) * SR))
tr = int((ZV + .38 - .15) * SR)
k[tr:] = np.linspace(1, .34, len(k) - tr) * (1 + .03 * np.sin(np.arange(len(k) - tr) / SR * 40))
m = brzina(muz, k)
put(m * env([(0, .8), (AT, 1), (IG, .8), (IG + .55, .42), (IG + 2.2, .42), (IG + 2.6, .8), (PO + .1, .8), (PO + .4, .34), (PO + 3.0, .34),
             (PO + 3.5, .9), (ZV + .5, 1), (99, 1)], len(m) / SR), .15, -5.5, .05, .01, do=RA)          # pod replikama se muzika skloni
z = kutija(.295) * 0
put(filt(sum_(AT + .3, 200, 1400), 0, 1100) * .012, UL, 0, .6, .3)                       # vetar i sneg napolju
put(zvoncici(AT + 2.5, .295), UL + .15, -3, .8, .8)
for x, hz, fz, db in ((-.35, 1.75, 0, -27), (.4, 1.7, .4, -26), (-.1, 2.25, .2, -30), (.12, 2.55, .6, -31)):   # četiri para koraka po mokrom
    for t in np.arange(.1 + fz / hz, 5.3, 1 / hz):
        s = filt(rng.normal(0, 1, (int(.09 * SR), 2)).astype(np.float32) * np.exp(-np.arange(int(.09 * SR)) / SR * 55)[:, None], 260, 3800)
        put(rms_to(s, -14), UL + t, db + 8 + 3 * t / 5, pan=x)
zam = zamor(RA - AT + 1.8)
put(zam * env([(0, 0), (1.2, .015), (1.8, .05), (IG - AT + 1.3, .05), (IG - AT + 1.5, .034), (99, .036)], len(zam) / SR), AT - 1.5, 0, .2, .3)
replika(zgusni(V["sestra"], 1.8), IG + .75, 2.5, pan=.18)
replika(zgusni(V["otac1"], 2), PO + .5, 3, pan=-.15)

# ==================== 2. Zvučnik i tišina ====================
for t, j in E_.get("smetnja", []):
    if t < TI:
        put(filt(st, 500, 5000), t, -13)
put(tone(.55, 1900, 2750, ((1, .7), (2.01, .2))) * env([(0, 0), (.1, 1), (.4, .8), (.55, 0)], .55), RA + .02, -25)
put(udarac(120, .3), RA, -12)
kr = sum_(TI - RA, 900, 5200) * (rng.random((int((TI - RA) * SR), 1)) ** 60 * 8 + .05)
put(kr * .010, RA, 0, .01, .02, do=TI)
put(tone(TI - RA, 100, None, ((1, .5), (2, 1), (3, .5), (5, .3))) * .012, RA, 0, .02, .01, do=TI)
rz = razglas(V["razglas"])
replika(hala(rz, .42, 1.9, 3000), ZV + 1.35, 3.0, traje=len(rz) / SR)
z = zamor(TI - RA + .2, .97, 9, 1500)
put(z * env([(0, .030), (.7, .010), (5, .006)], len(z) / SR), RA, 0, .1, .2)
# tišina: samo struja u zidovima i jedan otkucaj
put(tone(RU - TI, 100, None, ((1, .6), (2, 1), (3, .3))) * .010, TI, 0, .02, .01, do=RU)
put(srce(), C["deca"] + .12, -10)
put(udarac(70, .5, .2, 7), C["deca"], -20)

# ==================== 3. Ruka ====================
for t, _ in E_["trzaj"]:
    w = sum_(.32, 300, 3600) * env([(0, 0), (.10, 1), (.32, 0)], .32)
    put(w * .11, t - .06)
    put(udarac(95, .25, .8, 14), t + .02, -11)
pan_ = zamor(MR - RU + .6, 1.22, 20, 2600)
put(pan_ * env([(0, .02), (1.2, .055), (99, .075)], len(pan_) / SR), RU, 0, .1, .05, do=MR + .4)
for t in np.arange(RU + .5, MR + .2, .17):                                              # ljudi trče
    put(rms_to(filt(rng.normal(0, 1, (int(.07 * SR), 2)).astype(np.float32) * np.exp(-np.arange(int(.07 * SR)) / SR * 60)[:, None], 180, 2400), -16),
        t + rng.uniform(-.05, .05), rng.uniform(-22, -14), pan=rng.uniform(-.8, .8))
replika(zgusni(V["otac2"], 2.4), RU + .14, 5)
for t, _ in E_["ispao"]:
    put(filt(udarac(150, .16, 1.2, 24), 0, 900), t + .52, -15, pan=.3)

# ==================== 4. Mrak ====================
for q, (t, _) in enumerate(E_["prekidac"]):
    z = udarac(62 - 6 * q, .5, 1.4, 11)
    z[:int(.02 * SR)] += rng.normal(0, .5, (int(.02 * SR), 2)).astype(np.float32)
    put(hala(z, .8, 3.0, 2200), t, -4 + q, pan=(-.3, .3, 0)[q])
    put(boom, t, -13)
put(tone(.5, 100, None, ((1, .6), (2, 1), (3, .5), (6, .2))) * .03, MR, 0, .02, .02, do=E_["prekidac"][0][0])
tj = E_["jelka"][0][0]
put(tone(.62, 1500, 70, ((1, .6), (2, .3), (3, .15))) * env([(0, .2), (.1, 1), (.62, 0)], .62), tj - .05, -19)
put(hala(udarac(48, .6, .6, 7), .7), tj + .38, -4)
pr = zamor(2.0, .9, 10, 1400)
put(pr * env([(0, .05), (.4, .02), (1.6, .006), (2, 0)], 2.0), MR + .4)
for t, x in E_["pucanj"]:
    put(hala(pucanj(), .85, 2.8, 3600), t, -7.5, .0005, .3, pan=.45 * np.sign(x))
    put(boom, t, -14)
vr = zamor(BA - E_["pucanj"][0][0] + .5, 1.42, 26, 3000)                                    # vriska iz daleka
put(vr * env([(0, 0), (.25, .055), (1.5, .07), (2.0, .045), (99, .02)], len(vr) / SR), E_["pucanj"][0][0] + .08, 0, .05, .5)
put(hala(staklo(1.8, 46), .4), E_["pucanj"][1][0] + .12, -15)
tn = E_["nuzno"][0][0]
put(udarac(90, .3, 1.2, 14), tn, -14, pan=.5)
put(tone(BA - tn, 118, None, ((1, .5), (2, .6), (3, .5), (4, .3), (7, .2))) * .02, tn, 0, .02, .02, do=BA, pan=.4)

# ==================== 5. Banda ====================
spora = brzina(kutija(.34, False, 0, 8), .5)                                             # ista melodija, upola sporija i niža
spora = brzina(spora, 1 + .018 * np.sin(np.arange(len(spora)) / SR * 5.1) + .008 * np.sin(np.arange(len(spora)) / SR * 13))
put(hala(filt(spora, 90, 3800), .7), BA + .30, -5, .2, .3, do=VO)
dr = tone(VO - BA + .1, 41.2, None, ((1, 1), (1.012, .8), (2, .4), (3.02, .22), (4.98, .1)))
put(dr * env([(0, .1), (2.6, .5), (3.6, 1), (VO - BA + .1, 1.1)], VO - BA + .1), BA, -25, .3, .02, do=VO)
for t, j in E_["maska"]:
    put(hala(np.stack([zubac(46 if j == 1 else 53, 1.6)] * 2, -1) + udarac(58, 1.6, .2, 5) * (1.4 if j == 1 else .5), .8), t, -11 if j == 1 else -16)
    if j == 1:
        put(hit, t, -14, do=VO)
put(sum_(VO - BA, 90, 700) * env([(0, .3), (2.7, .4), (3.8, 1), (99, 1)], VO - BA) * .018, BA, 0, .3, .02, do=VO)
for t, _ in E_["glave"]:                                                                   # svi vratovi krcnu u istom trenutku
    for q in range(9):
        put(rms_to(filt(rng.normal(0, 1, (int(.014 * SR), 2)).astype(np.float32), 700, 5200), -8), t - .06 + q * .017 + rng.uniform(0, .006), -15 - q * .5, pan=rng.uniform(-.7, .7))
    put(udarac(66, .7, .3, 6), t, -12)

# ==================== 6. Vođa ====================
mik = tone(.60, 2350, 3050, ((1, 1), (1.5, .25), (2.02, .3)))
put(hala(mik * env([(0, 0), (.06, 1), (.40, .8), (.60, 0)], .60), .5, 1.6), VO, -25)
v1 = razglas(brzina(V["vodja1"], .94), 3.2)
v2 = razglas(brzina(V["vodja2"], .94), 3.4)
replika(hala(room(v1, .5, .055), .40, 2.2, 3200), VO + .62, 2.5, traje=len(v1) / SR)
replika(hala(room(v2, .5, .055), .40, 2.2, 3200), E_["vodja2"][0][0], 3, traje=len(v2) / SR, do=MA)
va = sum_(MA - VO, 120, 1500) * (1 + .5 * np.sin(np.arange(int((MA - VO) * SR)) / SR * 9)[:, None])
put(va * .013, VO, 0, .05, .02, do=MA)
for t in np.sort(rng.uniform(VO, OK, 60)):                                                 # vatra pucketa
    put(rms_to(filt(rng.normal(0, 1, (int(.01 * SR), 2)).astype(np.float32), 1200, 7000), -10), t, rng.uniform(-32, -22), pan=rng.uniform(-.8, .8))
put(tone(MA - VO, 41.2, None, ((1, 1), (1.012, .8), (2, .4))) * env([(0, .6), (5.6, .7), (6.8, 1.6)], MA - VO), VO, -26, .02, .01, do=MA)
u = sum_(1.0, 60, 900) * env([(0, 0), (.85, 1), (1.0, 1.1)], 1.0)
put(u * .07, MA - 1.0, 0, .01, .003, do=MA)

# ==================== 7. Majka ====================
put(udarac(56, .5, 1.3, 8), MA, -7)
put(sum_(.3, 250, 2600) * env([(0, 1), (.3, 0)], .3) * .07, MA)
replika(room(zgusni(V["majka1"], 2.6), .35, .012), MA + .45, 2.5, traje=len(V["majka1"]) / SR)
replika(room(zgusni(V["majka2"], 2.6), .35, .012), MA + 2.75, 2.5, traje=len(V["majka2"]) / SR)
jec = [reci(x, "sad", a=.48, fm=8, r=1.5) for x in ("ううっ。", "ひっ。", "うえっ。")]
for q, t in enumerate(np.arange(MA + .25, PD - .3, .62)):                                    # sestra plače
    put(room(filt(jec[q % 3], 250, 5200), .3), t + rng.uniform(-.06, .06), -17, .01, .05, pan=.3)
put(va[:int((PD - MA) * SR)] * .010, MA, 0, .05, .02, do=PD)
for t in np.arange(MA + .2, PD, .52):
    put(srce(), t, -18 + 5 * (t - MA) / (PD - MA), do=PD)

# ==================== 8. Pod: sluh je utrnuo ====================
gl_ = np.zeros((int((OK - PD) * SR), 2), np.float32)
gl_ += sum_(OK - PD, 60, 380) * .02 + zamor(OK - PD, 1.1, 14, 700) * .014
put(filt(gl_, 0, 420), PD, 0, .03, .02, do=OK)
put(tone(OK - PD + 3, 6100, None) * env([(0, 0), (.08, 1), (3, .45), (OK - PD, .4), (OK - PD + 3, 0)], OK - PD + 3), PD, -40, .02, .3)
for t, _ in E_["korak"]:
    put(room(filt(udarac(50, .6, 1.5, 9), 0, 520), .6, .05), t, -4)
    put(filt(boom, 0, 260), t, -12)
rt = E_["repetiranje"][0][0]
for d, j in ((0, 0), (.13, 3)):
    z = filt(rng.normal(0, 1, (int(.05 * SR), 2)).astype(np.float32) * np.exp(-np.arange(int(.05 * SR)) / SR * 70)[:, None], 500, 2400)
    put(hala(rms_to(z, -12), .5, 1.2, 1500), rt + d, -4 + j, pan=.1)
od = E_["odraz"][0][0]
put(filt(tone(.5, 210, 120, ((1, 1), (2.3, .5), (3.7, .3))), 0, 900) * env([(0, 0), (.1, 1), (.5, 0)], .5), od, -22)
put(hit, od, -14, do=OK)
for t in np.arange(PD + .1, OK - .1, .74):
    put(srce(), t, -11)

# ==================== 9. Oko: misao ====================
def misao(a):
    a = filt(zgusni(a, 2.2), 140, 7500)
    return hala(room(a, .55, .021), .16, 1.4, 5000)


e1, e2 = misao(V["era1"]), misao(V["era2"])
replika(e1, OK + .52, .5, traje=len(V["era1"]) / SR)
replika(e2, OK + 3.75, .5, traje=len(V["era2"]) / SR, do=ZE)
for q, t in enumerate(np.arange(OK + .1, ZE - .5, .86)):
    put(srce(), t, -12 - q * .6)
put(tone(ZE - OK, 55, None, ((1, 1), (1.5, .4), (2, .3))) * env([(0, .7), (3.4, .6), (5.5, .2), (ZE - OK, 0)], ZE - OK), OK, -31, .05, .01)
topla = kutija(.295, True)
o = brzina(topla, np.concatenate([np.linspace(.90, 1.0, int(2.4 * SR)), np.ones(8 * SR)]))
u0 = OK + 4.0
put(filt(o, 300, 2600) * env([(0, 0), (.5, .15), (ZE - u0, .45), (99, .45)], len(o) / SR), u0, 0, .02, .003, do=ZE)

# ==================== 10. Prvi glitch ====================
zap = E_["zapne"][0][0]
pj = ZE + 1.75
put(gl, ZE - .01, -3)
put(hit, ZE, -13, do=zap)
put(sum_(.4, 700, 6000) * env([(0, 1), (.4, 0)], .4) * .09, ZE)
sreca = np.zeros((int((zap - ZE) * SR), 2), np.float32)
o2 = o[int((ZE - u0) * SR):][:len(sreca)]
sreca[:len(o2)] += o2 * .95
z = zamor(zap - ZE, 1.0, 11)
sreca[:len(z)] += z[:len(sreca)] * .05
sm = [reci(x, "happy", a=.49, fm=6, r=1.35) for x in ("あははは。", "ふふふ。")]
for q, t in enumerate((.35, 1.15, 1.75)):
    a = rms_to(filt(sm[q % 2], 250, 6500), -25)
    s = int(t * SR)
    a = a[:len(sreca) - s]
    sreca[s:s + len(a)] += a
# od trenutka kad se maska pojavi, muzika se jedva primetno razdešava
nk = np.ones(len(sreca))
p0 = int((pj - ZE) * SR)
nk[p0:] = np.linspace(1, .955, len(nk) - p0)
sreca = brzina(np.concatenate([sreca, sreca[-SR:]]), nk)[:len(sreca)]
put(sreca, ZE + .05, 0, .06, .002, do=zap)
put(tone(zap - pj, 43.6, None, ((1, 1), (1.02, .9), (2, .3))) * env([(0, 0), (zap - pj, 1)], zap - pj), pj, -18, .05, .003, do=zap)
petlja = sreca[-int(.125 * SR):]                                                          # ista tri kadra slike = isti delić zvuka
for q, t in enumerate(np.arange(zap, CRNO - .02, .125)):
    x = brzina(petlja, 1 + .10 * q)
    put(np.tanh(x * (2 + 2.2 * q)) * .30, t, 0, .001, .001, do=CRNO)
put(brzina(gl, .8), zap, -5, do=CRNO)
put(sum_(CRNO - zap, 900, 8000) * env([(0, .1), (CRNO - zap, 1)], CRNO - zap) * .10, zap, 0, .01, .001, do=CRNO)
put(tone(CRNO - zap, 55, 110, ((1, 1), (2, .6), (3, .4))) * env([(0, .3), (CRNO - zap, 1)], CRNO - zap), zap, -14, .01, .001, do=CRNO)

# ==================== 11. Naslov ====================
mix[int(CRNO * SR):int((C["naslov"]) * SR)] = 0
NA = C["naslov"]
mix[int(NA * SR):] = 0
put(hala(np.stack([zubac(E, 2.6)] * 2, -1), .5, 2.4), NA + .10, -11)
cr = E_["crta"][0][0]
put(gl, cr, -5)
put(boom, cr, -5)
put(tone(.29, 1000, None, ((1, 1), (3, .3))) * .06, cr)
put(hala(brzina(np.stack([zubac(E, 2.6)] * 2, -1), .945), .6, 2.6), cr + .75, -13)
for t, j in E_["smetnja"]:
    if t > cr:
        put(filt(st, 400, 6000), t, -20)
fade(mix, 0, .5)

# ---------- završnica ----------
if not BEZ:
    rezovi = sorted(C[k] for k in ("porodica", "zvucnik", "tisina", "ruka", "mrak", "banda", "vodja", "majka", "pod", "oko", "zelja"))
    for q, (a, b) in enumerate(titl):                       # titl ne prelazi ni preko sledećeg ni preko reza
        b = min([b] + [r for r in rezovi if r > a + .3] + [titl[q + 1][0] - .05 if q + 1 < len(titl) else 1e9])
        titl[q] = [a, round(b, 2)]
    json.dump([[round(UL + .7, 2), round(UL + 4.1, 2)]] + titl, open("subs.json", "w"))
if os.environ.get("MERI"):                                  # sirov zbir, za proveru odnosa glasa i pozadine
    np.save("sirovo_b.npy" if BEZ else "sirovo.npy", mix)
pk = np.abs(mix).max()
mix = np.tanh(mix * 1.15) / np.tanh(1.15) if pk > .9 else mix
mix = mix / max(np.abs(mix).max() / .89, 1)
r = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le",
                      "mix_b.wav" if BEZ else "mix.wav"], stdin=subprocess.PIPE)
r.communicate(mix.astype(np.float32).tobytes())
print("vrh pre obrade", round(float(pk), 2), "· titlovi", titl)
