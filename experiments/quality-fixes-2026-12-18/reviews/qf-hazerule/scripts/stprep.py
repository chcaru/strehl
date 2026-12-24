"""Folds one rectangle once for all arms and holds the replay against the device.   python -B stprep.py <tag> <rect> ...      under locked.py, 3 GB or more"""
import sys

import numpy as np

import st as T
from st import S

for a in sys.argv[1:]:
    tag, r = a.split(':')
    r = int(r)
    if not T.path(tag, r).exists():
        P = S.prep(tag, r)
        np.savez(T.path(tag, r), **{k: v.numpy() for k, v in P.items()})
    P = T.load(tag, r)
    g, dev = S.green(S.arm(P, 'default')), S.green(S.device(tag, r, S.notes(tag)[2]))
    d = np.abs(g - dev)[192:-192, 192:-192]
    e = np.maximum(dev, 1)[192:-192, 192:-192]
    print('%s r%d default replayed against the device, green, 192 px inside: median %.4f DN, 99 %% %.3f DN; relative 99 %% %.4f; over 1 DN and 1 %%: %.4f %% of the px' % (
        tag, r, np.median(d), np.percentile(d, 99), np.percentile(d / e, 99), 100 * ((d > 1) & (d / e > .01)).mean()), flush=True)
    J = T.Judge(tag, r)
    print('   textured blocks inside %d of %d' % ((J.tex & J.inner).sum(), J.inner.sum()), flush=True)
