"""Shared by the review's scripts: the decoder of qf-hotsites (hs.py) with this review's scratch, paths, and a memory stop: a script here ends itself over 3.8 GB."""
import os
import pathlib
import sys
import threading
import time

import numpy as np
import psutil

sys.dont_write_bytecode = True
os.environ.setdefault('NUMBA_CACHE_DIR', 'C:/strehl-scratch/impl/qf-review-hotguard/nb')
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'qf-hotsites' / 'scripts'))
import hs  # noqa: E402

TOOL = 'C:/strehl-scratch/impl/qf-hotsites/bin/strehl-raw-archive.exe'
S = pathlib.Path('C:/strehl-scratch/impl/qf-review-hotguard')
hs.ROOT, hs.TOOL = S, TOOL
CAPS = 'C:/strehl-scratch/impl/rig/caps/sternocera/'
A, B, D1, D2 = (CAPS + 'stack-%s-651' % n for n in (1798026419110, 1798032169768, 1798023666379, 1798035902616))
OUT = 'G:/strehl-work/qf-hotguard/out/'
peak = [0]


def _watch(limit):
    p = psutil.Process()
    while True:
        m = p.memory_info().private / 2 ** 30
        peak[0] = max(peak[0], m)
        if m > limit:
            print('over %.1f GB: stopped' % limit, flush=True)
            os._exit(3)
        time.sleep(.2)


if 'UNDER_LOCK' not in os.environ:
    threading.Thread(target=_watch, args=(3.8,), daemon=True).start()


def sites(f):
    r = np.array([[float(v) for v in x.split()] for x in open(f).read().split('\n')[2:] if x])
    return r[:, 0].astype(int), r[:, 1].astype(int), r[:, 2], r[:, 3], r[:, 4].astype(int)


def ring4(a):
    """Four times the mean of the four nearest of a colour, int32 -> as float32 after division: diagonal for green, two away for red and blue. The two outer rows and columns stay 0."""
    o = np.zeros(a.shape, np.float32)
    for r in range(2):
        for c in range(2):
            v = a[r::2, c::2].astype(np.int32)
            t = o[r::2, c::2]
            if (r + c) % 2 == 0:
                t[1:-1, 1:-1] = (v[:-2, 1:-1] + v[2:, 1:-1] + v[1:-1, :-2] + v[1:-1, 2:]) / 4
            else:
                q = a[1 - r::2, 1 - c::2].astype(np.int32)          # the other green plane, half a cell away
                y0, x0 = (0 if r == 0 else 1), (0 if c == 0 else 1)          # its cell at (y0 - 1, x0 - 1) relative to this one's is up and left
                n, m = v.shape
                y, x = np.arange(1, n - 1), np.arange(1, m - 1)
                up, le = y - 1 + y0, x - 1 + x0
                t[1:-1, 1:-1] = (q[np.ix_(up, le)] + q[np.ix_(up, le + 1)] + q[np.ix_(up + 1, le)] + q[np.ix_(up + 1, le + 1)]) / 4
    return o
