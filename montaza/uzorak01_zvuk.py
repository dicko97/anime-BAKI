#!/usr/bin/env python3
"""ERĀ · uzorak 01 · VERZIJA 2 — miks zvuka (48 kHz stereo).

Ulazi: cues.json (iz montaže, sa listom događaja), A/B/C/D.mp4, vo1-3.wav, boom.mp3, subhit.mp3,
       glitch1.mp3, static.mp3
Izlaz: mix.wav i subs.json (vremena titlova usklađena sa glasom).
Svaki glitch, udar i mrak iz slike ima svoj zvuk u istom kadru. Muzike nema: napetost prave
srce, prigušeni zvuk sećanja i gudački klaster koji se penje kroz preobražaj.
"""
import json
import subprocess
import wave

import numpy as np

SR = 48000
C = json.load(open("cues.json"))
EV = C.pop("_ev")
N = int(C["kraj"] * SR)
rng = np.random.default_rng(708)
mix = np.zeros((N, 2), np.float32)


def load(path, t0=0.0, t1=None, tempo=1.0):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(t0)] + ([] if t1 is None else ["-t", str(t1 - t0)]) + ["-i", path]
    if tempo != 1.0:
        cmd += ["-af", f"atempo={tempo}"]
    cmd += ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout, np.float32).reshape(-1, 2).copy()


def fade(a, i=0.02, o=0.02):
    n, m = min(int(i * SR), len(a)), min(int(o * SR), len(a))
    if n:
        a[:n] *= np.linspace(0, 1, n, dtype=np.float32)[:, None]
    if m:
        a[-m:] *= np.linspace(1, 0, m, dtype=np.float32)[:, None]
    return a


def put(a, t, db=0.0, i=0.02, o=0.02):
    a = fade(np.asarray(a, np.float32).copy(), i, o) * 10 ** (db / 20)
    s = int(t * SR)
    if s < 0:
        a, s = a[-s:], 0
    e = min(s + len(a), N)
    if e > s:
        mix[s:e] += a[:e - s]


def rms_to(a, db):
    return a * (10 ** (db / 20) / (np.sqrt((a ** 2).mean()) + 1e-9))


def filt(a, lo=0, hi=1e9, soft=.25):
    """Propusnik opsega preko FFT-a, sa mekim ivicama (u oktavama)."""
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
    """Sporije i dublje (k < 1), kao usporena traka."""
    n = int(len(a) / k)
    x = np.arange(n) * k
    return np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in (0, 1)], -1).astype(np.float32)


def room(a, wet, d=.031):
    o = np.concatenate([a, np.zeros((int(.6 * SR), 2), np.float32)])
    for k, g in ((1, .5), (1.7, .36), (2.9, .25), (4.3, .16), (6.7, .1)):
        s = int(d * k * SR)
        o[s:s + len(a)] += a[:, ::-1] * g * wet
    return o


BLACK = C["crno"]
boom, hit = load("boom.mp3"), load("subhit.mp3")
gl, st = load("glitch1.mp3"), load("static.mp3")
v1, v2, v3 = load("vo1.wav"), load("vo2.wav"), load("vo3.wav")

# ---------- zvuk iz samih snimaka (isti rezovi i ista brzina kao slika) ----------
put(load("A.mp4", 0.9, 6.10, 1.28), C["vrata"], 12, 0.3, 0.04)
put(load("A.mp4", 6.0833, 9.12, 1.22), C["prag"], 9)
put(load("A.mp4", 9.0833, 11.75), C["soba"], 13, 0.03, 0.2)
put(load("B.mp4", 1.1, 3.6, 1.3), C["oci"], 12, 0.05, 0.02)
put(load("C.mp4", 4.55, 8.7, 1.25), C["slom"], -2, 0.03, 0.10)
put(load("C.mp4", 9.2, 10.0), C["prelom"], -4, 0.02, 0.05)
put(load("C.mp4", 10.0, 15.0, 1.22), C["osmeh"], -9, 0.05, 0.05)

# ---------- kiša i sijalica ----------
D0 = C["oci"] + 47 / 24                                    # trenutak kad se svetlo ugasi
rain = sum_(BLACK, 300, 7000)
pts = [(0, 1), (C["prag"], .9), (C["soba"], .62), (C["oci"], .5), (D0 - .02, .42), (D0, .05), (C["senka"], .05),
       (C["senka"] + .3, .22), (C["klek"], .30), (C["ruke"], .24), (C["stop_kadar"], .24), (C["stop_kadar"] + .01, 0),
       (C["slom"], 0), (C["slom"] + .04, .34), (C["secanje"] - .3, .30), (C["secanje"], 0), (C["satovi"], 0),
       (C["satovi"] + .05, .10), (C["kartica2"], .10), (C["kartica2"] + .01, 0), (C["dlan"], .12), (C["prelom"], .30),
       (C["okret"], .22), (C["osmeh"], .26), (C["trzaj"], .30), (C["cerenje"] - .01, .30), (C["cerenje"], 0), (BLACK, 0)]
r = rain * env(pts, BLACK)
r[int(C["soba"] * SR):] = filt(r[int(C["soba"] * SR):], 0, 2600)          # unutra je kiša iza stakla
put(r * .034, 0, 0, .4, .003)
hum = tone(BLACK, 100, None, ((1, .5), (2, 1), (3, .35), (6, .18), (9, .07)))
hv = [(0, .5), (C["soba"], .7), (C["oci"], 1.0), (D0 - .01, 1.7), (D0, 0), (C["senka"], 0), (C["senka"] + .01, 1.6),
      (C["bljesak"], 1.0), (C["klek"], 1.2), (C["stop_kadar"], 1.0), (C["stop_kadar"] + .01, 0), (C["slom"], 0),
      (C["slom"] + .02, 1.1), (C["secanje"] - .02, 1.4), (C["secanje"], 0), (C["satovi"], 0), (C["satovi"] + .02, 1.0),
      (C["kartica2"], 1), (C["kartica2"] + .01, 0), (C["dlan"], .5), (C["okret"], 1.4), (C["osmeh"], 1.3),
      (C["cerenje"] - .01, 1.9), (C["cerenje"], 0), (BLACK, 0)]
hu = hum * env(hv, BLACK)
for t, vr, j in EV:                                        # svaki mrak u slici je i mrak u struji
    if vr == "mrak" and t > C["okret"]:
        hu[int(t * SR):int((t + j) * SR)] = 0
        mix[int(t * SR):int((t + j) * SR)] *= .12
    if vr == "treper":
        a, b = int(t * SR), int((t + .12) * SR)
        hu[a:b] *= np.sign(np.sin(np.arange(b - a) / SR * 2 * np.pi * 24))[:, None] * .7 + .7
put(hu * .0080, 0, 0, .5, .003)


# ---------- instrumenti ----------
def srce(t, db, f=62):
    for dt, g in ((0, 0), (.16, -4)):
        put(tone(.24, f, f * .62) * env([(0, 1), (.24, 0)], .24), t + dt, db + g, .004, .05)
        put(sum_(.05, 60, 300) * .12, t + dt, db + g, .002, .04)


def udar(t, j):
    put(boom[:int(2.6 * SR)], t - .02, -17 + 9 * j, .002, 1.3)
    put(tone(.9, 74, 33) * env([(0, 1), (.15, .8), (.9, 0)], .9), t, -15 + 6 * j, .003, .2)


def krckanje(dur, j):
    """Pokidan digitalni zvuk: kratki komadi uzoraka, zapinju i menjaju visinu."""
    out = []
    n = 0
    while n < dur * SR:
        ln = int(rng.choice([.012, .02, .031, .042]) * SR)
        izv = gl if rng.random() < .6 else st
        s = int(rng.integers(0, max(1, min(len(izv), int(.9 * SR)) - ln * 2)))
        g = brzina(izv[s:s + ln * 2], float(rng.choice([.5, .75, 1.0, 1.5])))[:ln]
        for _ in range(int(rng.integers(1, 4))):
            out.append(fade(g.copy(), .001, .001))
            n += len(g)
    a = np.concatenate(out)[:int(dur * SR)]
    kor = 2 ** (7 - int(3 * min(j, 1)))
    a = np.round(a / (np.abs(a).max() + 1e-9) * kor) / kor
    return a * .5


def varnica(t, j):
    d = .11
    put(sum_(d, 1800, 12000) * env([(0, 1), (.02, .3), (.03, .9), (d, 0)], d), t, -29 + 6 * j, .001, .03)
    put(np.sign(tone(d, 100)) * env([(0, 1), (d, .4)], d), t, -31 + 5 * j, .001, .02)


def udah(t, j, d=.55):
    a = sum_(d, 700, 3800) * env([(0, 0), (d * .8, 1), (d, 0)], d) ** 1.6
    put(a, t - d * .55, -27 + 5 * j, .01, .02)


def kap(t, db, k=1.0):
    tt = np.arange(int(.5 * SR)) / SR
    a = np.sin(2 * np.pi * np.cumsum((380 + 700 * np.exp(-tt * 40) + 900 * tt) * k) / SR) * np.exp(-tt * 11)
    a = np.stack([a, a], -1).astype(np.float32)
    for n, g in enumerate((0, -7, -13, -19)):
        put(a[:, ::-1] if n % 2 else a, t + n * .13, db + g)


def unazad(t, d, db):
    """Usis: šum i ton koji rastu do trenutka t i seku se."""
    a = sum_(d, 200, 6000) * env([(0, 0), (d * .6, .15), (d, 1)], d) ** 2
    put(a * .5 + tone(d, 70, 420) * env([(0, 0), (d, .5)], d) ** 2, t - d, db, .05, .004)


def klaster(t0, t1, f0, f1, db, oblik):
    """Gudači koji klize jedan ka drugom: 14 glasova, svaki sa svojim treperenjem."""
    d = t1 - t0
    t = np.arange(int(d * SR)) / SR
    o = np.zeros((len(t), 2), np.float32)
    for k in range(14):
        a = f0 * 2 ** (rng.uniform(-1, 1.6))
        b = f1 * 2 ** (rng.uniform(-.35, .8))
        f = a * (b / a) ** ((t / d) ** 1.4) * (1 + .009 * np.sin(2 * np.pi * rng.uniform(4.5, 8) * t + k))
        ph = 2 * np.pi * np.cumsum(f) / SR
        s = sum(np.sin(ph * m) / m ** 1.25 for m in range(1, 7)) * (1 + .4 * np.sin(2 * np.pi * rng.uniform(.4, 9) * t))
        p = rng.uniform(.2, .8)
        o += np.stack([s * (1 - p), s * p], -1).astype(np.float32)
    o = filt(o, 160, 5200)
    put(rms_to(o, -20) * env(oblik, d), t0, db, .02, .004)


# ---------- događaji iz slike ----------
for t, vr, j in EV:
    if vr == "udar":
        udar(t, j)
    elif vr == "varnica":
        varnica(t, j)
    elif vr == "treper":
        varnica(t, j * .5)
    elif vr == "udah":
        udah(t, j)
    elif vr in ("glitch", "proboj"):
        d = .10 + .16 * min(j, 1)
        put(krckanje(d, j), t, -20 + 9 * min(j, 1), .001, .004)
        put(tone(d, 46, 38), t, -22 + 8 * min(j, 1), .002, .03)
    elif vr == "blic":
        unazad(t, .32, -20)
    elif vr == "pad":
        udar(t, .35)
        put(sum_(.35, 900, 9000) * env([(0, 1), (.04, .35), (.12, .6), (.35, 0)], .35), t, -28, .001, .1)
        for k in range(5):                                 # mandarine se kotrljaju
            put(tone(.07, 190 - 14 * k, 120) * env([(0, 1), (.07, 0)], .07), t + .16 + .12 * k + .02 * k * k, -19 - 3 * k, .002, .02)
    elif vr == "dodir":
        put(tone(1.1, 92, 30) * env([(0, 1), (.2, .7), (1.1, 0)], 1.1), t, -13 + 4 * min(j, 1.2), .002, .3)
        kap(t + .02, -21 + 5 * min(j, 1.2), .8)
    elif vr == "kartica":                                  # suv udarac pa ništa
        a, b = int(t * SR), int((t + 17 / 24) * SR)
        mix[a:b] *= .10
        put(sum_(.09, 120, 3200) * env([(0, 1), (.012, .35), (.09, 0)], .09), t, -14 + 3 * j, .001, .04)
        put(tone(.35, 58, 44) * env([(0, 1), (.35, 0)], .35), t, -11, .002, .1)

# srce: počinje u licu, ubrzava, staje kad se svetlo ugasi
t, g = C["soba"] + 1.3, .80
while t < D0 - .1:
    srce(t, -19 + 7 * (t - C["soba"]) / (D0 - C["soba"]))
    t += g
    g *= .90
for k in range(3):
    srce(C["oko"] + .1 + k * .42, -13)
unazad(D0, 1.1, -19)

# zvono u ušima posle prizora
r0, r1 = C["senka"], C["stop_kadar"]
ring = tone(r1 - r0, 3950, None, ((1, 1), (1.012, .7)))
put(ring * env([(0, 0), (.35, 1), (4, .5), (r1 - r0 - .4, .45), (r1 - r0, 1.2)], r1 - r0) * .0070, r0, 0, .02, .003)
klaster(C["senka"], C["ruke"], 180, 120, -15, [(0, .9), (1.5, .55), (C["oko"] - C["senka"], .9), (C["klek"] - C["senka"], .35),
                                              (C["ruke"] - C["senka"], .1)])
for k, dt in enumerate((1.3, 2.35, 4.6, 7.6, 8.7, 9.6, 10.5)):                 # slavina
    if C["senka"] + dt < C["stop_kadar"] - .1:
        kap(C["senka"] + dt, -27, 1.9)

# ---------- sećanje: kao iz susedne sobe, sa trake ----------
def traka_(a):
    """Prigušeno, treperi kao stara kaseta."""
    a = filt(a, 180, 1500)
    x = np.arange(len(a)) + 95 * np.sin(np.arange(len(a)) / SR * 2 * np.pi * .9) + 14 * np.sin(np.arange(len(a)) / SR * 2 * np.pi * 7)
    return np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in (0, 1)], -1).astype(np.float32)


def toplo(t0, t1, db):
    d = t1 - t0
    a = tone(d, 174.6, None, ((1, 1), (1.5, .6), (2.0, .35), (2.52, .25), (.5, .7)))
    a = traka_(a + .15 * tone(d, 349.2, None, ((1.003, 1),)))
    pr = sum_(d, 1500, 8000) * (rng.random((int(d * SR), 1)) > .99965).astype(np.float32)
    pr = np.stack([np.convolve(pr[:, c], np.exp(-np.arange(220) / 34), "same") for c in (0, 1)], -1)
    put(a * .5 + pr * .5, t0, db, .06, .04)
    put(filt(sum_(d, 60, 2200), 0, 1800) * .06, t0, db + 2, .05, .05)


toplo(C["bljesak"], C["saka"], -22)
unazad(C["secanje"] + .15, .9, -14)
toplo(C["secanje"], C["shvata"], -21)
toplo(C["hodnik"], C["satovi"], -20)
put(traka_(load("D.mp4", 0.2, 5.0)), C["secanje"], 4, .1, .1)
hd = C["satovi"] - C["hodnik"]
put(traka_(load("D.mp4", 4.75, 11.7, 2.0))[:int(hd * SR)], C["hodnik"], 4, .05, .05)
sub = tone(hd, 58, 29, ((1, 1), (2, .25)))
put(sub * env([(0, .1), (hd * .6, .6), (hd, 1)], hd) * .26, C["hodnik"], 0, .1, .003)
obr = room(filt(v1[:int(1.5 * SR)][::-1].copy(), 200, 1800), .8, .05)          # njegovo „tadaima" unazad
put(rms_to(obr, -31), C["hodnik"] + .5, 0, .1, .1)

# ---------- satovi ----------
def tick():
    t = np.arange(int(.05 * SR)) / SR
    a = np.sin(2 * np.pi * 2300 * t) * np.exp(-t * 160) + .5 * np.sin(2 * np.pi * 5200 * t) * np.exp(-t * 260)
    return np.stack([a, a], -1).astype(np.float32)


for k in range(8):
    t = C["satovi"] + .08 + k * .25
    if t < C["kartica2"] - .05:
        put(tick(), t, -13 if t < C["skok_4min"] else -8)
for dt in (.06, .28):
    put(tone(.16, 1960, None, ((1, 1), (3, .3))), C["skok_4min"] + dt, -29, .002, .01)

# ---------- otkriće ----------
dd = C["prelom"] - C["dlan"]
zv = sum(k * tone(dd, f) for f, k in ((220, 1), (221.7, .9), (331, .5), (557, .3), (558.4, .3), (898, .14)))
put(zv * env([(0, 1), (.4, .7), (dd, .9)], dd), C["dlan"], -27, .004, .02)
t, g = C["dlan"] + .3, .62
while t < C["prelom"] - .05:
    srce(t, -14 + 3 * (t - C["dlan"]) / dd, 58)
    t += g
    g *= .90
udah(C["prelom"] - .05, 1.0, .8)

# ---------- preobražaj: klaster se penje od okreta do kraja, pa sve stane ----------
T0, T1, T2 = C["okret"], C["cerenje"], BLACK
klaster(T0 - .4, T1, 110, 620, -8, [(0, .05), (1.2, .28), (C["osmeh"] - T0 + .4, .35), (C["trzaj"] - T0 + .4, .75), (T1 - T0 + .4, 1.5)])
d = T1 - T0
put(tone(d, 41, 55, ((1, 1), (2, .4), (3, .12))) * env([(0, .3), (d * .7, .7), (d, 1.1)], d), T0, -19, .1, .003)
sm = v3[int(.1 * SR):int(1.9 * SR)]                        # smeh, iseckan i ubrzan dok se glava trese
t, k = C["trzaj"], 0
while t < T1 - .04:
    ln = int((.085 - .0022 * k) * SR)
    s = int((.15 + .09 * (k % 11)) * SR)
    put(rms_to(brzina(sm[s:s + ln * 2], .72 + .05 * k)[:ln], -20), t, 0, .002, .004)
    t += ln / SR
    k += 1
put(sum_(T1 - C["trzaj"], 900, 7000) * env([(0, .1), (T1 - C["trzaj"], 1)], T1 - C["trzaj"]), C["trzaj"], -31, .01, .003)
for t, vr, j in EV:                                        # klaster i smeh nestaju u svakom mraku
    if vr == "mrak" and t > C["okret"]:
        mix[int((t + .01) * SR):int((t + j) * SR)] *= .10

# tišina: samo zvono u ušima, dah i njegov glas, spušten
mix[int(T1 * SR):] *= 0
tz = T2 - T1
put(tone(tz, 3950, None, ((1, 1), (1.012, .7))) * env([(0, 1.6), (1.2, .8), (tz, 1.4)], tz) * .0085, T1, 0, .001, .003)
tad = brzina(v1[:int(1.5 * SR)], .74)
put(room(rms_to(filt(tad, 70, 5200), -20), .5, .045) , T1 + .28, 0, .02, .1)
put(room(rms_to(filt(brzina(v1[:int(1.5 * SR)], .5), 40, 900), -29), .5, .06), T1 + .30, 0, .05, .2)
for t, vr, j in EV:
    if vr == "glitch" and T1 <= t < BLACK:
        dg = .09 + .10 * j
        put(krckanje(dg, j), t, -21 + 11 * min(j, 1), .001, .004)
ds = T2 - (T1 + .9)
put(tone(ds, 36, 62, ((1, 1), (2, .5), (3, .2))) * env([(0, 0), (ds * .55, .45), (ds, 1)], ds), T1 + .9, -13, .1, .003)
klaster(C["oko_crveno"] - .5, T2, 260, 1900, -8, [(0, 0), (.5, .35), (T2 - C["oko_crveno"] + .5, 1.5)])
unazad(T2, 1.25, -8)

# ---------- glasovi ----------
t1, t2, t3 = C["prag"] + .85, C["klek"] + .15, C["osmeh"] - 1.92


def duck(a, b, db, ramp=.12):
    s, e, r = int(a * SR), int(b * SR), int(ramp * SR)
    k = 10 ** (db / 20)
    g = np.ones(N, np.float32)
    g[s:e] = k
    g[s - r:s] = np.linspace(1, k, r)
    g[e:e + r] = np.linspace(k, 1, r)[:max(0, min(r, N - e))]
    mix[:] *= g[:, None]


duck(t1 + .1, t1 + 1.5, -4)
duck(t2 + 1.0, t2 + 2.5, -4)
duck(t3 + 2.0, t3 + 5.6, -7)
put(room(rms_to(v1[:int(1.5 * SR)], -23), .55, .037), t1, 0, .02, .1)
put(room(rms_to(v2[:int(2.52 * SR)], -22), .5, .04), t2, 0, .02, .02)
put(room(rms_to(v2[int(3.05 * SR):], -26), .4), C["slom"] + .35, 0)
put(room(rms_to(v3, -20.5), .22, .019), t3, 0)
# ispod izgovorene rečenice ide isti glas, oktavu niže i malo kasni
put(filt(brzina(rms_to(v3[int(1.95 * SR):], -29), .97), 0, 1400), t3 + 1.98, 0, .05, .05)
nisko = brzina(v3[int(1.95 * SR):int(5.7 * SR)], .5)
mix_n = min(len(nisko), int((C["trzaj"] - C["osmeh"]) * SR))
put(rms_to(filt(nisko[:mix_n], 40, 700), -32), t3 + 2.0, 0, .1, .1)

# tvrdi rez u tišinu
mix[int(BLACK * SR):] = 0
put(gl[:int(.35 * SR)], C["naslov"], -15, .001, .05)
put(krckanje(.10, .6), C["naslov"] + 30 / 24, -22, .001, .01)
put(rms_to(brzina(sm[int(.3 * SR):int(.62 * SR)], .8), -34), C["naslov"] + 32 / 24, 0, .01, .05)
put(tone(1.0, 100, None, ((2, 1), (3, .35), (6, .2))) * env([(0, 1), (1.0, 0)], 1.0), C["naslov"], -39, .01, .3)

mix = np.tanh(mix * 1.25) / 1.25
with wave.open("mix.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
json.dump([[round(t1 + .12, 2), round(t1 + 2.5, 2)],
           [round(t2 + 1.10, 2), round(t2 + 2.75, 2)],
           [round(C["slom"] + .4, 2), round(C["slom"] + 2.1, 2)],
           [round(t3 + 2.0, 2), round(t3 + 5.75, 2)],
           [round(T1 + .42, 2), round(T1 + 2.3, 2)]], open("subs.json", "w"))
print(open("subs.json").read(), "peak", float(np.abs(mix).max()))
for a, b in zip(sorted(C, key=C.get), sorted(C, key=C.get)[1:]):
    s = mix[int(C[a] * SR):int(C[b] * SR)]
    if len(s):
        print(f"{a:12s} {C[a]:6.2f}  rms {20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-6):6.1f} dB  vrh {20 * np.log10(np.abs(s).max() + 1e-6):6.1f}")
