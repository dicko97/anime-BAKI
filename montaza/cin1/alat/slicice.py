#!/usr/bin/env python3
"""Po jedna sličica iz svakog kadra čina (bez titla): alat/slicice.py izlazni_folder širina"""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
VR = dict(a01=4.6, a02=1.2, a03=2.0, a04=1.2, a05=3.4, a06=2.0, a07=2.2, a08=1.6, a09=.8, a10=2.4, a11=.5, a12=1.6, a13=1.7, a14=2.2, a15=1.2, a16=5.6,
          a17=1.2, a18=2.6, a19=2.0, a20=2.6, a21=1.5, a22=1.5, a23=2.0, a24=2.5, a25=.8, a26=1.5, a27=2.5,
          b01=1.6, b02=1.6, b03=3.0, b04=4.2, b05=2.0, b06=2.4, b07=2.3, b08=1.6, b09=1.0, b10=4.0, b11=1.6, b12=4.0, b13=2.6, b14=3.4,
          c01=4.6, c02=3.5, c03=4.2, c04=4.2, c05=5.0, c06=2.9, c07=3.2, c08=2.5, c09=4.0, c10=1.5, c11=1.8, c12=1.2, c13=2.2)
def jedan(q):
    s, t = q
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", f"role/{s}.mkv", "-frames:v", "1", "-vf", f"scale={sys.argv[2]}:-2:flags=lanczos", "-q:v", "3", f"{sys.argv[1]}/{s}.jpg"], check=True)
if __name__ == "__main__":
    with ThreadPoolExecutor(2) as x: list(x.map(jedan, VR.items()))
