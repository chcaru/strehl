"""Line C1: contrast that the made hairs keep, by the measures of planted2.py (nine) and glinthair.py (eighteen).   python hairtell.py nine|eighteen <name>=<file> ..."""
import sys, json, numpy as np
from scipy import ndimage as nd
from common import OUT, REF, window
from plant import SET, hairs
name = sys.argv[1]; P = hairs(name); w0 = window(SET[name][0]); R = 100 if name == 'nine' else 40; yy, xx = np.mgrid[-R:R, -R:R]
A = np.load(REF / f'{SET[name][0]}-today.npy')[..., 1]; hot = A > 6000; lab, _ = nd.label(hot, np.ones((3, 3))); wide = nd.binary_dilation(hot, iterations=2); old = {k: np.asarray(w0.planes[k][..., 1]) for k in {x['plane'] for x in P}}
def one(v, x):
    i, j = x['floor']; s = np.s_[i - R:i + R, j - R:j + R]; u, c = yy * np.sin(x['angle']) + xx * np.cos(x['angle']), np.abs(-yy * np.cos(x['angle']) + xx * np.sin(x['angle'])); h = x['wide'] / 2
    if x['kind'] == 'hair': on = (c < h - .4) & (np.abs(u) < 50); near = (c > h + 2) & (c < h + 14) & (np.abs(u) < 50)
    elif x['kind'] == 'beside': on = (c < max(h - .4, .6)) & (np.abs(u) < 14); near = (c > h + 2) & (c < h + 8) & (np.abs(u) < 14) & ~wide[s]
    else: g = lab[s] == x['glint']; on = (c < max(h - .4, .6)) & g; near = (c > h + 1.5) & (c < h + 5) & g
    return (v[s][on].mean() - v[s][near].mean()) / (x['light'] - old[x['plane']][s][near].mean())
def kept(f): v = np.load(f, mmap_mode='r')[..., 1]; return np.array([one(v, x) for x in P])
def told(files):
    t = kept(OUT / name / 'today.npy'); held = t >= .5; print(name, 'today    ', np.round(t, 2), 'held', held.sum(), flush=True)
    for n, f in files.items(): a = kept(f); q = a / t; print('  %-12s' % n, np.round(a, 2), '| least over today of the held: %.2f %s; under half of today: %d' % (q[held].min(), 'PASS' if q[held].min() >= .9 else 'FAIL', (q[held] < .5).sum()), flush=True)
if __name__ == '__main__': told(dict(a.split('=') for a in sys.argv[2:]))
