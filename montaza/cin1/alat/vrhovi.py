#!/usr/bin/env python3
"""Zvuk za film: AAC posle sažimanja ne sme preko -1 dB pravog vrha (inače pucnji pucketaju u plejeru).
alat/vrhovi.py miks.wav izlaz.m4a 256k
Sažme, raspakuje, izmeri vrh u koracima od 10 ms i utiša samo ta mesta. Ponavlja dok sve ne stane."""
import subprocess, sys
import numpy as np
from scipy.signal import resample_poly

SR, KOR, META, PRAG = 48000, 480, -1.6, -1.1
ul, iz, br = sys.argv[1:4]


def citaj(f):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(p, np.float32).reshape(-1, 2)


def vrh(a, n):
    """pravi vrh (4x) po koracima od 10 ms"""
    v = np.zeros(n)
    s = np.abs(a[:n * KOR]).reshape(n, -1).max(1)
    for i in np.flatnonzero(s > 10 ** (-4.5 / 20)):                              # tihi delovi ne mogu preko
        x = a[max(i * KOR - 64, 0):(i + 1) * KOR + 64]
        v[i] = np.abs(resample_poly(x, 4, 1, axis=0)).max()
    return 20 * np.log10(np.maximum(v, 1e-6))


m = citaj(ul)
n = len(m) // KOR
g = np.zeros(n)                                                                  # utišavanje u dB po koraku
for krug in range(8):
    k = np.convolve(np.pad(g, 3, mode="edge"), np.hanning(9)[1:-1] / np.hanning(9)[1:-1].sum(), "valid")
    k = np.minimum(k, 0)
    kriva = np.interp(np.arange(len(m)), (np.arange(n) + .5) * KOR, k)
    x = m * (10 ** (kriva / 20))[:, None].astype(np.float32)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-c:a", "aac", "-b:a", br, iz], input=x.astype(np.float32).tobytes(), check=True)
    v = vrh(citaj(iz), n)
    lose = np.flatnonzero(v > PRAG)
    print(f"{br} krug {krug}: vrh {v.max():.2f} dB, mesta preko praga {len(lose)}, najveće utišavanje {g.min():.1f} dB", flush=True)
    if not len(lose):
        break
    pre = g.copy()                                                               # od stanja pre kruga, da se susedi ne sabiraju
    for i in lose:
        o = slice(max(i - 3, 0), i + 4)
        g[o] = np.minimum(g[o], pre[i] - (v[i] - META))
