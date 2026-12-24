#!/usr/bin/env python3
"""ERĀ · uzorak 01 · miks zvuka (48 kHz stereo).

Ulazi: cues.json (iz montaže), A/B/C/D.mp4, vo1-3.wav, boom.mp3, subhit.mp3, glitch1.mp3, static.mp3
Izlaz: mix.wav i subs.json (vremena titlova usklađena sa glasom).
Nema muzike: podlogu drže kiša, zujanje i sub-bas, kako traži scena.
"""
import json
import subprocess
import wave

import numpy as np

SR = 48000
C = json.load(open("cues.json"))
N = int(C["kraj"] * SR)
rng = np.random.default_rng(708)
mix = np.zeros((N, 2), np.float32)


def load(path, t0=0.0, t1=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    a = np.frombuffer(subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout, np.float32).reshape(-1, 2)
    return a[int(t0 * SR):None if t1 is None else int(t1 * SR)].copy()


def fade(a, i=0.02, o=0.02):
    n, m = min(int(i * SR), len(a)), min(int(o * SR), len(a))
    if n:
        a[:n] *= np.linspace(0, 1, n, dtype=np.float32)[:, None]
    if m:
        a[-m:] *= np.linspace(1, 0, m, dtype=np.float32)[:, None]
    return a


def put(a, t, db=0.0, i=0.02, o=0.02):
    a = fade(a.astype(np.float32).copy(), i, o) * 10 ** (db / 20)
    s = int(t * SR)
    e = min(s + len(a), N)
    if e > s:
        mix[s:e] += a[:e - s]


def rms_to(a, db):
    r = np.sqrt((a ** 2).mean()) + 1e-9
    return a * (10 ** (db / 20) / r)


def band(n, lo, hi, tilt=0.0):
    """Šum ograničen na opseg lo-hi Hz, stereo."""
    out = np.zeros((n, 2), np.float32)
    f = np.fft.rfftfreq(n, 1 / SR)
    m = ((f > lo) & (f < hi)).astype(np.float32) * np.maximum(f, 1) ** (-tilt)
    for c in range(2):
        out[:, c] = np.fft.irfft(np.fft.rfft(rng.normal(0, 1, n)) * m, n)
    return out / (np.sqrt((out ** 2).mean()) + 1e-9)


def tone(dur, f0, f1=None, h=((1, 1.0),)):
    t = np.arange(int(dur * SR)) / SR
    f = f0 if f1 is None else f0 * (f1 / f0) ** (t / dur)
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR
    a = sum(k * np.sin(ph * m) for m, k in h)
    return np.stack([a, a], -1).astype(np.float32)


def env(pts, dur):
    t = np.arange(int(dur * SR)) / SR
    return np.interp(t, [p[0] for p in pts], [p[1] for p in pts]).astype(np.float32)[:, None]


def drip(pitch=1.0):
    t = np.arange(int(0.22 * SR)) / SR
    a = np.sin(2 * np.pi * np.cumsum((900 + 900 * np.exp(-t * 60) + 500 * t * 5) * pitch) / SR) * np.exp(-t * 26)
    a = a + 0.25 * np.roll(a, int(0.055 * SR))
    return np.stack([a, 0.8 * a], -1).astype(np.float32)


def tick():
    t = np.arange(int(0.05 * SR)) / SR
    a = np.sin(2 * np.pi * 2300 * t) * np.exp(-t * 160) + 0.5 * np.sin(2 * np.pi * 5200 * t) * np.exp(-t * 260)
    return np.stack([a, a], -1).astype(np.float32)


BLACK = C["crno"]

# ---------- zvuk iz samih snimaka (isti rezovi kao slika) ----------
A, B, CC, D = (load(f"{x}.mp4") for x in "ABCD")


def seg(a, t0, t1):
    return a[int(t0 * SR):int(t1 * SR)]


put(seg(A, 0, 6.12), C["vrata"], 12, 0.4, 0.04)
put(seg(A, 6.0833, 9.12), C["prag"], 9)
put(seg(A, 9.0833, 13.6), C["soba"], 14, 0.03, 0.25)
put(seg(B, 0, 4.17), C["oci"], 13, 0.1, 0.1)
put(seg(CC, 4.55, 9.35), C["slom"], -3, 0.05, 0.08)
put(seg(CC, 10.0, 15.0), C["osmeh"], -9, 0.05, 0.6)
put(seg(D, 0.0, BLACK - C["vrata_senka"]), C["vrata_senka"], 2, 0.08, 0.003)

# ---------- stalna podloga: kiša napolju, pa sve bliže unutra ----------
rain = band(int(BLACK * SR), 300, 7000, 0.45)
lv = env([(0, 1.0), (C["prag"], 0.9), (C["soba"], 0.80), (C["senka_hladna"] - .05, 0.70),
          (C["senka_hladna"], 0.10), (C["ruke"], 0.14), (C["stop_kadar"], 0.14), (C["stop_kadar"] + .01, 0.0),
          (C["slom"], 0.0), (C["slom"] + .05, 0.34), (C["satovi"], 0.34), (C["satovi"] + .05, 0.05),
          (C["osmeh"], 0.05), (C["osmeh"] + .1, 0.24), (C["vrata_senka"], 0.30), (C["hodnik"], 0.18),
          (BLACK - 2, 0.0), (BLACK, 0.0)], BLACK)[:len(rain)]
put(rain * lv[:len(rain)] * 0.030, 0, 0, 0.6, 0.003)

# neon / sijalica: 100 Hz sa harmonicima
hum = tone(BLACK, 100, None, ((1, .5), (2, 1), (3, .35), (6, .18), (9, .07)))
hv = env([(0, .5), (C["prag"], .5), (C["soba"], .8), (C["senka_hladna"], .8), (C["stop_kadar"], 1.0),
          (C["stop_kadar"] + .01, 0), (C["slom"], 0), (C["slom"] + .02, 1.1), (C["osmeh"], 1.2),
          (C["vrata_senka"], 1.0), (C["hodnik"] + 1, .8), (BLACK - .6, 0), (BLACK, 0)], BLACK)[:len(hum)]
put(hum * hv * 0.0075, 0, 0, 0.5, 0.003)

# ---------- tišina koja zvoni + slavina ----------
r0, r1 = C["senka_hladna"], C["stop_kadar"]
ring = tone(r1 - r0, 3950, None, ((1, 1), (1.012, .7)))
put(ring * env([(0, 0), (.5, 1), (r1 - r0 - .6, .75), (r1 - r0, 1.3)], r1 - r0)[:len(ring)] * 0.0075, r0, 0, .05, .003)
for k, dt in enumerate((0.35, 1.55, 2.75, 3.95, 5.15, 6.35)):
    if r0 + dt < r1 - .1:
        put(drip(1 + 0.03 * (k % 2)), r0 + dt, -10)

# ---------- udarci, glitch, satovi ----------
boom, hit = load("boom.mp3"), load("subhit.mp3")
gl, st = load("glitch1.mp3"), load("static.mp3")
put(boom[:int(4.0 * SR)], C["senka_hladna"] - .02, -13, .002, 1.5)
put(gl[:int(0.92 * SR)], C["stop_kadar"], -7, .001, .02)
put(st, C["stop_kadar"] + .5, -10, .001, .02)
for k in range(6):
    t = C["satovi"] + .15 + k * .5
    if t < C["osmeh"] - .05:
        put(tick(), t, -11 if t < C["skok_4min"] else -8)
put(st, C["skok_4min"] - .06, -7, .001, .02)
put(tone(.16, 1960, None, ((1, 1), (3, .3))), C["skok_4min"] + .06, -29, .002, .01)
put(tone(.16, 1960, None, ((1, 1), (3, .3))), C["skok_4min"] + .30, -29, .002, .01)

# puls ispod osmeha i dug sub-bas pad kroz hodnik
t = C["osmeh"] + .2
gap = .92
while t < C["vrata_senka"] - .1:
    for dt, g in ((0, -14), (.17, -18)):
        put(tone(.22, 62, 40) * env([(0, 1), (.22, 0)], .22), t + dt, g, .004, .05)
    t += gap
    gap *= .955
put(boom[:int(3.0 * SR)], C["dodir"], -9, .002, 1.2)
d0 = C["hodnik"]
dur = BLACK - d0
sub = tone(dur, 58, 31, ((1, 1), (2, .28)))
put(sub * env([(0, .15), (dur * .55, .7), (dur - .02, 1), (dur, 1)], dur)[:len(sub)] * .30, d0, 0, .2, .003)
air = band(int(dur * SR), 120, 900, .6)
put(air * env([(0, 0), (dur, 1)], dur)[:len(air)] * .045, d0, 0, .1, .003)
pk = int(np.argmax(np.abs(hit).max(-1)))
put(hit[max(0, pk - int(2.6 * SR)):pk + int(.10 * SR)], BLACK - 2.70, -8, .3, .003)

# ---------- glasovi ----------
v1, v2, v3 = load("vo1.wav"), load("vo2.wav"), load("vo3.wav")
t1 = C["prag"] + 1.95
t2 = C["stop_kadar"] - 2.52
t3 = C["osmeh"] + .55


def duck(a, b, db, ramp=.15):
    s, e, r = int(a * SR), int(b * SR), int(ramp * SR)
    g = np.ones(N, np.float32)
    k = 10 ** (db / 20)
    g[s:e] = k
    g[s - r:s] = np.linspace(1, k, r)
    g[e:e + r] = np.linspace(k, 1, r)[:max(0, min(r, N - e))]
    mix[:] *= g[:, None]


duck(t1 + .1, t1 + 1.5, -4)
duck(t3 + 2.0, t3 + 5.5, -6)


def room(a, wet, d=.031):
    """Mala soba: nekoliko ranih odjeka."""
    o = np.concatenate([a, np.zeros((int(.5 * SR), 2), np.float32)])
    for k, g in ((1, .5), (1.7, .36), (2.9, .25), (4.3, .16), (6.7, .1)):
        s = int(d * k * SR)
        o[s:s + len(a)] += a[:, ::-1] * g * wet
    return o


# snimak sadrži reč dva puta: koristi se samo prva, da posle nje niko ne odgovori
put(room(rms_to(v1[:int(1.5 * SR)], -23), .55, .037), t1, 0, .02, .1)
put(room(rms_to(v2[:int(2.52 * SR)], -23), .4), t2, 0, .02, .002)
put(room(rms_to(v2[int(3.05 * SR):], -27), .4), C["slom"] + .35, 0)
put(room(rms_to(v3, -21.5), .22, .019), t3, 0)

# tvrdi rez u tišinu
mix[int(BLACK * SR):] = 0
put(gl[:int(.35 * SR)], C["naslov"], -16, .001, .05)
put(tone(1.0, 100, None, ((2, 1), (3, .35), (6, .2))) * env([(0, 1), (1.0, 0)], 1.0), C["naslov"], -39, .01, .3)

# završni nivo: meki limiter, cilj oko -16 LUFS podešava ffmpeg posle ovoga
mix = np.tanh(mix * 1.25) / 1.25
with wave.open("mix.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
json.dump([[round(t1 + .12, 2), round(t1 + 2.6, 2)],
           [round(t2 + 1.12, 2), round(C["stop_kadar"] + .12, 2)],
           [round(C["slom"] + .4, 2), round(C["slom"] + 2.1, 2)],
           [round(t3 + 2.0, 2), round(t3 + 5.75, 2)]], open("subs.json", "w"))
print(open("subs.json").read(), "peak", float(np.abs(mix).max()))
