"""Both finished arms, whole, through Develop at three displays.  python -B develop_all.py <subject>"""
from lib import *
n = sys.argv[1]; (OUT / n).mkdir(exist_ok=True); S = photograph(n); x0, y0, *_ = frame(n)
for a in ('today', 'pits', 'haze'):
    v = np.ascontiguousarray(fin(n, a)); h, w = v.shape[:2]
    for t, e in TONES.items():
        if a == 'haze' and t != 'n': continue
        np.save(OUT / n / ('seen-%s-%s.npy' % (a, t)), drawn(S, x0 + OFF, y0 + OFF, v, (x0 + OFF, y0 + OFF, w, h), OWN[n] + e))
import psutil; print(n, v.shape, 'peak GB %.2f' % (psutil.Process().memory_info().peak_pagefile / 2**30))
