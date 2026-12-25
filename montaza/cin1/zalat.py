"""Zvučni alat za čin I: trake, filteri, sintetizovani instrumenti i efekti (48 kHz stereo)."""
import json
import os
import subprocess

import numpy as np
from scipy.fft import irfft, next_fast_len, rfft
from scipy.signal import oaconvolve

SR, FPS = 48000, 24
TR = dict(a01=6.5, a02=2.5, a03=3.0, a04=2.5, a05=5.5, a06=5.0, a07=4.0, a08=3.5, a09=2.5, a10=5.5, a11=2.0, a12=2.5, a13=3.5, a14=4.5, a15=2.0,
          a16=7.0, a17=2.0, a18=10.0, a19=4.0, a20=4.0, a21=4.5, a22=4.5, a23=4.0, a24=5.0, a25=4.0, a26=7.0, a27=4.0,
          b01=5.0, b02=3.5, b03=9.5, b04=5.0, b05=6.0, b06=5.0, b07=9.0, b08=3.0, b09=4.0, b10=7.0, b11=3.0, b12=6.0, b13=6.0, b14=5.0,
          c01=9.0, c02=7.0, c03=7.0, c04=5.0, c05=9.0, c06=4.0, c07=12.0, c08=5.0, c09=8.0, c10=6.0, c11=3.5, c12=2.5, c13=4.0)
P0, _t = {}, 0.0
for _k, _v in TR.items():
    P0[_k] = round(_t, 3)
    _t += _v
KRAJ = _t                                                                        # 274 s
N = int(KRAJ * SR)
rng = np.random.default_rng(1224)


def ev(scena, vrsta):
    """Trenuci događaja (apsolutno vreme, jačina) koje je scena upisala dok se crtala."""
    try:
        return [(P0[scena] + t, j) for t, v, j in json.load(open(f"role/{scena}.json"))["ev"] if v == vrsta]
    except FileNotFoundError:
        print("  nema još", scena, vrsta)
        return []


# ---------- traka ----------
class Traka:
    def __init__(s):
        s.a, s.h = np.zeros((N, 2), np.float32), np.zeros((N, 2), np.float32)

    def put(s, z, t, db=0.0, i=.003, o=.02, pan=0.0, do=None, hala=0.0):
        """Stavi zvuk z u trenutak t. do: posle tog trenutka ga nema (o je dužina gašenja). hala: koliko ide u odjek."""
        z = np.asarray(z, np.float32)
        if z.ndim == 1:
            z = np.stack([z, z], -1)
        z = z.copy()
        if do is not None:
            z = z[:max(int((do - t) * SR), 0)]
        if not len(z):
            return
        n, m = min(int(i * SR), len(z)), min(int(o * SR), len(z))
        if n:
            z[:n] *= np.linspace(0, 1, n, dtype=np.float32)[:, None]
        if m:
            z[-m:] *= np.linspace(1, 0, m, dtype=np.float32)[:, None]
        z *= 10 ** (db / 20)
        if pan:
            z = z * np.array([min(1, 1 - pan), min(1, 1 + pan)], np.float32)
        p = int(t * SR)
        if p < 0:
            z, p = z[-p:], 0
        e = min(p + len(z), N)
        if e > p:
            s.a[p:e] += z[:e - p]
            if hala:
                s.h[p:e] += z[:e - p] * hala

    def cuvaj(s, ime):
        np.save(f"zv/{ime}_a.npy", s.a)
        np.save(f"zv/{ime}_h.npy", s.h)


# ---------- osnovno ----------
def ucitaj(f):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


_uz = {}


def uz(ime):
    """Uzorak iz biblioteke (sfx/ ili ../u2/)."""
    if ime not in _uz:
        f = f"sfx/{ime}.mp3"
        _uz[ime] = ucitaj(f if os.path.exists(f) else f"../u2/{ime}.mp3")
    return _uz[ime]


def gl(ime):
    if "g_" + ime not in _uz:
        _uz["g_" + ime] = rms_to(ucitaj(f"glas/{ime}.wav"), -20)
    return _uz["g_" + ime]


def rms_to(a, db):
    """Nivo po glasnom delu zvuka (tišine se ne broje)."""
    e = (a ** 2).mean(-1) if a.ndim > 1 else a ** 2
    n = max(len(e) // 480, 1)
    b = e[:n * 480].reshape(n, -1).mean(1) if len(e) >= 480 else np.array([e.mean()])
    b = b[b > b.max() * .01]
    return (a * (10 ** (db / 20) / (np.sqrt(b.mean()) + 1e-9))).astype(np.float32)


def filt(a, lo=0, hi=1e9, red=4.0):
    a = np.asarray(a, np.float32)
    n = next_fast_len(len(a) + 2048, True)
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1)
    g = np.ones(len(f), np.float32)
    if lo:
        g *= 1 / np.sqrt(1 + (lo / f) ** (2 * red))
    if hi < 1e8:
        g *= 1 / np.sqrt(1 + (f / hi) ** (2 * red))
    return irfft(rfft(a, n, axis=0) * (g[:, None] if a.ndim > 1 else g), n, axis=0)[:len(a)].astype(np.float32)


def sum_(dur, lo, hi):
    a = filt(rng.normal(0, 1, (int(dur * SR), 2)).astype(np.float32), lo, hi)
    return a / (np.sqrt((a ** 2).mean()) + 1e-9)


def tone(dur, f0, f1=None, h=((1, 1.0),)):
    t = np.arange(int(dur * SR)) / SR
    f = np.full(len(t), f0) if f1 is None else f0 * (f1 / f0) ** (t / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    a = sum(k * np.sin(ph * m) for m, k in h).astype(np.float32)
    return np.stack([a, a], -1)


def env(pts, dur):
    return np.interp(np.arange(int(dur * SR)) / SR, [p[0] for p in pts], [p[1] for p in pts]).astype(np.float32)[:, None]


def brzina(a, k):
    """Čita zvuk brzinom k (broj ili niz): menja i tempo i visinu, kao traka."""
    x = np.arange(int(len(a) / k)) * k if np.isscalar(k) else np.cumsum(k)
    x = x[x < len(a) - 1]
    return np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in (0, 1)], -1).astype(np.float32)


def soba(a, wet, d=.031, rep=.6):
    o = np.concatenate([a, np.zeros((int(rep * SR), 2), np.float32)])
    for k, g in ((1, .5), (1.7, .36), (2.9, .25), (4.3, .16), (6.7, .1)):
        s = int(d * k * SR)
        o[s:s + len(a)] += a[:, ::-1] * g * wet
    return o


def odjek(t60=2.7, lo=140, hi=3900):
    """Impulsni odziv velike hale od stakla i mermera."""
    n = int(t60 * SR)
    t = np.arange(n) / SR
    ir = rng.normal(0, 1, (n, 2)) * np.exp(-6.9 * t / t60)[:, None]
    ir[:int(.018 * SR)] = 0
    ir = filt(ir, lo, hi, 2)
    for d, g in ((.023, .5), (.041, .4), (.067, .34), (.098, .27), (.151, .2)):
        k = int(d * SR)
        ir[k, 0] += g * 9 * np.sqrt((ir ** 2).mean())
        ir[k + 190, 1] += g * 9 * np.sqrt((ir ** 2).mean())
    return (ir / np.sqrt((ir ** 2).sum(0))).astype(np.float32)


def konv(a, ir):
    return np.stack([oaconvolve(a[:, c], ir[:, c])[:len(a)] for c in (0, 1)], -1).astype(np.float32)


def zgusni(a, k=3.0):
    """Blag kompresor: tihi slogovi izađu napred, da se glas razume i kroz buku."""
    a = a / (np.abs(a).max() + 1e-9)
    w = np.hanning(1920)
    e = np.sqrt(np.maximum(oaconvolve((a ** 2).mean(-1), w / w.sum(), "same"), 0))[:, None]
    g = (np.maximum(e, .02) / .2) ** (1 / k - 1)
    return rms_to(a * np.minimum(g, 5), -20)


# ---------- glas kroz uređaje ----------
def razglas(a):
    b = filt(zgusni(a), 420, 3400, 6)
    b = filt(np.tanh(b * 7), 380, 4000, 5)
    return rms_to(b + .010 * np.sqrt((b ** 2).mean()) * sum_(len(b) / SR, 900, 4200)[:len(b)], -20)


def megafon(a, pogon=9.0):
    b = filt(zgusni(a), 480, 3300, 6)
    b = np.tanh(b * pogon)
    b = filt(b, 430, 3900, 5) + .7 * filt(b, 950, 1250, 4) + .5 * filt(b, 2050, 2500, 4)
    return rms_to(soba(b, .55, .055), -20)


def mikrofon(a):
    b = filt(zgusni(a), 230, 5200, 4)
    b = filt(np.tanh(b * 4.0), 210, 5600, 4)
    o = np.concatenate([b, np.zeros((int(.5 * SR), 2), np.float32)])
    for d, g in ((.145, .30), (.290, .12)):
        k = int(d * SR)
        o[k:k + len(b)] += filt(b, 300, 2600)[:, ::-1] * g
    return rms_to(o, -20)


def misao(a):
    a = filt(zgusni(a, 2.2), 140, 7500)
    return rms_to(soba(a, .55, .021), -20)


# ---------- muzička kutija: „Tiha noć" (F. K. Gruber, 1818) ----------
def f0(n):
    return 440 * 2 ** ((n - 69) / 12)


def zubac(n, dur=2.2, jac=1.0):
    t = np.arange(int(dur * SR)) / SR
    f = f0(n)
    a = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.6) + .38 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 7) + .20 * np.sin(2 * np.pi * f * 6.2 * t) * np.exp(-t * 17)
    m = int(.012 * SR)
    a[:m] += rng.normal(0, .10, m) * np.linspace(1, 0, m)
    return (a * jac).astype(np.float32)


G, A, B, C, D, E, F = 79, 81, 83, 84, 86, 76, 77
MEL = [(G, 1.5), (A, .5), (G, 1), (E, 3)] * 2 + [(D, 2), (D, 1), (B, 3), (C, 2), (C, 1), (G, 3)] + \
      [(A, 2), (A, 1), (C, 1.5), (B, .5), (A, 1), (G, 1.5), (A, .5), (G, 1), (E, 3)] * 2 + \
      [(D, 2), (D, 1), (F + 12, 1.5), (D, .5), (B, 1), (C, 3), (E + 12, 3)]
BAS = [(60, 67), (60, 64), (60, 67), (60, 64), (55, 62), (55, 59), (60, 64), (60, 67), (53, 60), (53, 57), (60, 67), (60, 64), (53, 60), (53, 57), (60, 67), (60, 64),
       (55, 62), (55, 59), (60, 64), (60, 67)]
AK = {60: (60, 64, 67), 55: (55, 59, 62), 53: (53, 57, 60)}


def kutija(osm=.295, pomak=0, do=999, spori=0.0, pad=0.0, bas=True):
    """Vraća (melodija, pratnja, gudači). spori: koliko opruga popušta sa svakom notom. do: koliko nota melodije."""
    vr, t, k = [], 0.0, 1.0
    for n, d in MEL[:do]:
        vr.append((t, n, d))
        t += d * osm * k
        k *= 1 + spori
    uk = t + 2.6
    m, b, g = (np.zeros((int(uk * SR), 2), np.float32) for _ in range(3))

    def st(sl, z, t_, pan):
        s = max(int(t_ * SR), 0)
        z = z[:len(sl) - s]
        sl[s:s + len(z), 0] += z * (1 - max(pan, 0))
        sl[s:s + len(z), 1] += z * (1 + min(pan, 0))
    for t_, n, d in vr:
        st(m, zubac(n + pomak), t_ + rng.uniform(-.006, .006), (n - 81) / 26)
    if bas and not spori:
        for i, (x, y) in enumerate(BAS):
            t_ = i * 3 * osm
            if t_ >= t - .05:
                break
            st(b, zubac(x + pomak, 1.8, .42), t_, -.35)
            st(b, zubac(y + pomak, 1.4, .26), t_ + osm, -.1)
            st(b, zubac(y + pomak, 1.4, .22), t_ + 2 * osm, .15)
            if pad:
                for q, nn in enumerate(AK[x]):
                    st(g, gudac(nn + pomak, 3 * osm + .7) * pad, t_ - .12, (-.4, .1, .5)[q])
    r = 10 ** (-20 / 20) / (np.sqrt(((m + b) ** 2).mean()) + 1e-9)
    return m * r, b * r, g * r


def gudac(n, dur, hi=6, nap=.35, pus=.45):
    """Jedan glas gudačkog tepiha: tri razdešene testere sa malo gornjih tonova."""
    t = np.arange(int(dur * SR)) / SR
    a = np.zeros(len(t))
    for d in (-.09, .0, .08):
        f = f0(n + d) * (1 + .0025 * np.sin(2 * np.pi * 5.1 * t + d * 40))
        ph = 2 * np.pi * np.cumsum(f) / SR
        for k in range(1, hi + 1):
            a += np.sin(ph * k + d * 9 * k) / k ** 1.7
    e = np.minimum(np.minimum(t / nap, 1), np.clip((dur - t) / pus, 0, 1))
    return (a / 3 * np.sin(e * np.pi / 2) ** 2).astype(np.float32)


# ---------- udarci i mehanika ----------
def udarac(f, d, sirina=.5, br=9):
    t = np.arange(int(d * SR)) / SR
    a = np.sin(2 * np.pi * (f * t + f * .9 * (1 - np.exp(-t * 18)) / 18)) * np.exp(-t * br)
    n = filt(rng.normal(0, 1, (len(t), 2)), 60, 900) * np.exp(-t * br * 2.2)[:, None] * sirina
    return (a[:, None] + n).astype(np.float32)


def srce():
    return filt(np.concatenate([udarac(52, .22, .1, 17), udarac(46, .4, .1, 14) * .75]), 28, 170)


def klik_(d, lo, hi, br=60):
    n = int(d * SR)
    return rms_to(filt(rng.normal(0, 1, (n, 2)) * np.exp(-np.arange(n) / SR * br)[:, None], lo, hi), -14)


def pucanj_s():
    n = int(.6 * SR)
    t = np.arange(n) / SR
    a = rng.normal(0, 1, (n, 2)) * (np.exp(-t * 55) + .24 * np.exp(-t * 11))[:, None]
    a = filt(a, 80, 7000) * 1.6
    a += (np.sin(2 * np.pi * 74 * t * np.exp(-t * 2)) * np.exp(-t * 14) * .9)[:, None]
    return np.tanh(a * 1.5).astype(np.float32)


def staklo(dur, n, lo=2600, hi=9000):
    a = np.zeros((int(dur * SR), 2), np.float32)
    for _ in range(n):
        s = int(rng.beta(1.2, 3) * (dur - .3) * SR)
        m = int(.25 * SR)
        x = np.arange(m) / SR
        z = np.sin(2 * np.pi * rng.uniform(lo, hi) * x) * np.exp(-x * rng.uniform(18, 60)) * rng.uniform(.2, 1)
        p = rng.uniform(-.8, .8)
        a[s:s + m] += z[:, None].astype(np.float32) * np.array([1 - max(p, 0), 1 + min(p, 0)], np.float32)
    return rms_to(a, -20)


def zvono(fs, d, br=6.0):
    """Metalni udar: neharmonični tonovi."""
    t = np.arange(int(d * SR)) / SR
    a = sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * br * (1 + .35 * i)) / (1 + .5 * i) for i, f in enumerate(fs))
    return np.stack([a, np.roll(a, 70)], -1).astype(np.float32)


def praporci(dur, korak):
    a = np.zeros((int(dur * SR), 2), np.float32)
    for k, t in enumerate(np.arange(0, dur - .2, korak)):
        n = int(.16 * SR)
        x = np.arange(n) / SR
        z = sum(np.sin(2 * np.pi * f * x + rng.uniform(0, 6)) for f in rng.uniform(4300, 8800, 7)) * np.exp(-x * 34)
        s = int(t * SR)
        a[s:s + n] += (z * (1 if k % 2 == 0 else .55))[:, None].astype(np.float32) * np.array([.8, 1], np.float32)
    return rms_to(a, -30)


def korak_sneg():
    n = int(.20 * SR)
    t = np.arange(n) / SR
    g = np.exp(-((t - .045) / .028) ** 2) + .7 * np.exp(-((t - .125) / .03) ** 2)
    z = rng.normal(0, 1, (n, 2)) * (rng.random((n, 1)) ** 3 * 2.4)
    return rms_to(filt(z, 700, 5200, 2) * g[:, None], -16) + rms_to(udarac(85, .20, .4, 22)[:n], -26)


def korak_mermer(v=1.0):
    a = klik_(.07, 700, 4200, 85) * .5
    b = udarac(130 * v, .10, .5, 34)
    b[:len(a)] += a * 3
    return rms_to(b, -18)


def cizma():
    """Teška čizma po staklu i malteru."""
    a = brzina(uz("tup"), rng.uniform(.68, .80))[:int(.5 * SR)] * .9
    s = sum_(.16, 1800, 7500) * np.exp(-np.arange(int(.16 * SR)) / SR * 26)[:, None] * (rng.random((int(.16 * SR), 1)) ** 6 * 3)
    a[int(.012 * SR):int(.012 * SR) + len(s)] += s[:len(a) - int(.012 * SR)] * .06
    return a + udarac(58, .5, .3, 11)[:len(a)] * .30


def dah(dur, hz=.9, fm=1.25, udah=.8):
    """Uplašeno disanje deteta: udah kroz usta pa kratak izdah."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = rng.normal(0, 1, (n, 1)).repeat(2, 1).astype(np.float32)
    u = filt(x, 1500 * fm, 3300 * fm, 2)
    iz = filt(x, 480 * fm, 1500 * fm, 2)
    ph = (t * hz + .06 * np.sin(2 * np.pi * .31 * t)) % 1
    eu = np.sin(np.pi * np.clip(ph / .36, 0, 1)) ** 2 * udah
    ei = np.sin(np.pi * np.clip((ph - .42) / .46, 0, 1)) ** 1.3
    return rms_to(u / u.std() * eu[:, None] * .6 + iz / iz.std() * ei[:, None], -20)


# ---------- sirene, helikopter, harpun ----------
def sirena(dur, faza=0.0, per=7.6, f1=436, f2=872, juri=False):
    """Japanska policijska sirena: jedan ton koji se penje i spušta."""
    t = np.arange(int(dur * SR)) / SR
    per = per * (.5 if juri else 1)
    u = .5 - .5 * np.cos(2 * np.pi * (t / per + faza))
    f = f1 * (f2 / f1) ** u
    ph = 2 * np.pi * np.cumsum(f) / SR
    a = np.sin(ph) + .62 * np.sin(2 * ph + .4) + .50 * np.sin(3 * ph) + .30 * np.sin(4 * ph + 1) + .22 * np.sin(5 * ph) + .12 * np.sin(7 * ph)
    a = np.tanh(a * .8)
    a = filt(np.stack([a, a], -1), 480, 3000, 2)
    z = np.zeros_like(a)
    for d, g, c in ((.034, .45, 0), (.052, .42, 1), (.121, .25, 1), (.173, .2, 0)):
        k = int(d * SR)
        z[k:, c] += a[:-k, c] * g
    return rms_to(a + z, -20)


def helikopter(dur, hz=11.2):
    t = np.arange(int(dur * SR)) / SR
    f = hz * (1 + .012 * np.sin(2 * np.pi * .23 * t))
    ph = np.cumsum(f) / SR
    p = ph % 1
    e = np.exp(-p * 7.5) * np.minimum(p / .02, 1)
    jac = 1 - .16 * (np.floor(ph) % 2)
    n1 = sum_(dur, 24, 170)
    n2 = sum_(dur, 180, 1500)
    n3 = sum_(dur, 1800, 6000)
    lup = np.sin(2 * np.pi * 34 * (p / hz) * 6 + .3) * np.exp(-p * 9)
    a = n1 * (.30 + 1.0 * e[:, None]) * .55 + n2 * (.10 + e[:, None] ** 1.4) * .32 * jac[:, None] + n3 * (.4 + .6 * e[:, None]) * .045 + (lup * jac)[:, None] * 1.1
    tur = sum(k * np.sin(2 * np.pi * np.cumsum(fr * (1 + .004 * np.sin(2 * np.pi * .4 * t))) / SR) for fr, k in ((612, .5), (1224, .6), (1836, .3), (2790, .22)))
    a = a + tur[:, None] * .030
    return rms_to(a, -20)


def uze_zuji(dur=1.1):
    """Čelično uže koje se odmotava: brzi zubi koji ubrzavaju pa stanu."""
    t = np.arange(int(dur * SR)) / SR
    f = np.interp(t, [0, dur * .25, dur * .9, dur], [150, 330, 260, 60])
    p = (np.cumsum(f) / SR) % 1
    a = sum_(dur, 1400, 7500) * (np.exp(-p * 6)[:, None] ** 1.2) * .6 + tone(dur, 900, 1500, ((1, .2), (1.51, .15))) * .10
    return rms_to(a * np.interp(t, [0, .03, dur * .8, dur], [0, 1, .7, 0])[:, None].astype(np.float32), -20)


def zujanje(dur):
    """Struja u zidovima: mreža od 100 Hz."""
    return rms_to(tone(dur, 100, None, ((1, .6), (2, 1), (3, .5), (5, .22), (7, .1))), -20)


def treper(j=1.0):
    d = rng.uniform(.07, .16)
    a = zujanje(d) * 1.0 + sum_(d, 1500, 9000) * (rng.random((int(d * SR), 1)) ** 14 * 6) * .10
    return a * env([(0, 1), (d * .8, .8), (d, 0)], d) * j


def zujalica(dur, f=6100):
    """Zujanje u ušima posle pucnja."""
    return (tone(dur, f) * .7 + tone(dur, f * .706) * .4) * env([(0, 0), (.05, 1), (dur * .35, .6), (dur, 0)], dur)


def mandarina_put(B, t, dur, pan, db=-16, do=None):
    """Mandarina padne, dvaput odskoči i otkotrlja se."""
    for k, (d, g) in enumerate(((0, 0), (.20, -6), (.33, -11), (.41, -15))):
        B.put(filt(brzina(uz("tup"), 1.7 + .12 * k)[:int(.18 * SR)], 90, 1300), t + d, db + g, pan=pan, hala=.22, do=do)
    n = int(dur * SR)
    x = np.arange(n) / SR
    v = np.interp(x, [0, dur], [6.2, 2.0])
    z = sum_(dur, 110, 620) * (.55 + .45 * np.sin(2 * np.pi * np.cumsum(v) / SR))[:, None].astype(np.float32)
    B.put(rms_to(z, -20) * env([(0, 0), (.08, 1), (dur * .7, .6), (dur, 0)], dur), t + .40, db - 8, pan=pan, hala=.15, do=do)
