#!/usr/bin/env python3
"""ERĀ · Epizoda 1 · Čin I (00:00–04:30) — pravljenje slike. Pokretanje: cin1_montaza.py [scena,scena...]"""
import sys
from concurrent.futures import ProcessPoolExecutor
import importlib
from motor import SCENE
for m in ("s1", "s2", "s3", "s4"):
    try:
        importlib.import_module(m)
    except ModuleNotFoundError as e:
        if e.name != m:
            raise


def uradi(ime):
    SCENE[ime][0]()


if __name__ == "__main__":
    imena = sys.argv[1].split(",") if len(sys.argv) > 1 else sorted(SCENE)
    imena = [k for p in imena for k in (sorted(SCENE) if p == "*" else [x for x in sorted(SCENE) if x == p or (p.endswith("*") and x.startswith(p[:-1]))])]
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(uradi, sorted(imena, key=lambda k: -SCENE[k][1])))
