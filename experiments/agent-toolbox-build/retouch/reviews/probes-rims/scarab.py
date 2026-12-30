"""The first try of the scarab laid again by the mended call, over the whole final, and held against the page's formula and against the kept file of the first try. Read only but for the scratch. No candidate: the round is closed.

    REVIEW_TREE=<head> scarab.py FOLDER_OF_THE_LANE FINAL.tif"""
import os
import pathlib
import sys

ROOT = pathlib.Path(os.environ['REVIEW_TREE'])
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'experiments/agent-toolbox-build/retouch/first-use')]
import numpy as np
import tifffile

import checks as c
from bench import field, retouch

lane, final, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(os.environ['REVIEW_OUT']) / 'out' / 'scarab-again.tif'
for f in out.parent.glob('scarab-again*'):
    f.unlink()                                          # my own of an earlier run
p = c.Place('scarab', lane / 'open-scarab/place.npz')
x, y, w, h = p.box
X = x + c.FRAME['scarab']
cut = np.s_[y:y + h, X:X + w]
W = np.array(np.load(lane / 'open-scarab/W-2.npy', mmap_mode='r')[y:y + h, x:x + w])
a = tifffile.imread(final)
m = np.zeros(a.shape[:2], np.float32)
m[cut] = p.R
i, j = np.argwhere(p.R > .5).mean(0)
sharp = a.copy()
sharp[cut] = np.where((p.one > 0).any(-1, keepdims=True), np.uint16(np.clip(p.one * 257 + .5, 0, 65535)), a[cut])
try:
    r = retouch(final, field(final, 'x', m, joints=[(X + j, y + i), (X + j + 5, y + i)]), by=retouch.given(W, 'the probe', at=(X, y), mark='chosen'), out=out, why='the probe', sharp=sharp)
except retouch.MadeEdge as no:
    sys.exit(f'stopped by {len(no.made)} made edges')
print(r)
got, was = tifffile.imread(out), tifffile.imread(lane / 'try-s1/scarab-S1.tif')
f = p.sixteen['final'].astype(float)
page = np.where(p.A[..., None], np.rint(f + p.R[..., None] * (W - f)), f).astype(np.uint16)
off = np.abs(got[cut].astype(int) - page).max(-1)
rim = p.A & (p.R < 1)
print('px of A', int(p.A.sum()), ', of its rim', int(rim.sum()), '; off the page by over 1 code:', int((off > 1).sum()), ', at all', int((off > 0).sum()), '; px outside A off the final', int((got != a).any(-1).sum() - (got != a).any(-1)[cut][p.A].sum()))
d = (got != was).any(-1)
print('the kept first try differs from this one at', int(d.sum()), 'px, in the rim', int(d[cut][rim].sum()), ', by up to', round(float(np.abs(got[cut].astype(int) - was[cut]).max() / 257), 1), 'steps; off the page it is at', int((was[cut] != page).any(-1).sum()))
for name, v in (('the kept first try', was[cut]), ('laid again', got[cut])):
    q = np.float32(v) / 257
    print(name, '\n  2', c.line_2(p, q, v, W), '\n  3', c.line_3(p, q), '\n  4', c.line_4(p, q), '\n  5', c.line_5(p, q))
for a_, b_ in p.lights:
    e = np.hypot(p.X - a_, p.Y - b_) <= 11
    print('a light at', a_ + X, b_ + y, ': of the px within 11 px, on the rim', int((e & rim).sum()), ', outside A', int((e & ~p.A).sum()))
