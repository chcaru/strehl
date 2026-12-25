"""Line E: straight edges at the glints that no lens draws. python edges.py <window> <name>=<file> ...
An edge: along 10 px of a dead straight row or column the green light steps, in the logarithm and always the same way, by over 0.12 on average between two neighbouring lines (over 0.05 at nine
tenths of the px), more than twice as much as the lines two and three away, and the glint's own plane steps there by under 0.05. Counted in the 48 x 48 px round every glint of the list.
Told besides: how many lie on a line of the 8 px grid (within a px), and what chance would give. Controls: the own planes against themselves (0 by construction), against the plane beside (a true picture)."""
import sys, json, numpy as np
from scipy import ndimage as nd
from common import OUT, REF, window
def load(W): return json.load(open(OUT / f'ref/{W}-glints.json'))
def own(W, off=0):
    f = OUT / f'ref/{W}-own{off}.npy'
    if f.exists(): return np.load(f)
    w = window(W); G = load(W); C = np.full(w.shape, np.nan, np.float32)
    for q in sorted({g['plane'] for g in G}):
        p = np.asarray(w.planes[min(q + off, len(w.frames) - 1)][..., 1])
        for g in G:
            if g['plane'] == q: s = np.s_[g['i'] - 27:g['i'] + 27, g['j'] - 27:g['j'] + 27]; C[s] = p[s]
    np.save(f, C); return C
def step(v, ax): return np.diff(np.log(np.maximum(v, 0) + 20), axis=ax)
def count(v, C, G):
    n = 0; on = 0; at = []; inside = np.zeros(C.shape, bool)
    for g in G: inside[g['i'] - 24:g['i'] + 24, g['j'] - 24:g['j'] + 24] = True
    ref = np.where(np.isfinite(C), C, 0)
    for ax in (0, 1):
        u = lambda a: nd.uniform_filter1d(a, 10, axis=1 - ax); a = step(v, ax); s = u(a); low = u((np.sign(a) * np.sign(s) * np.abs(a) > .05).astype('f4')); A = np.abs(s); side = np.maximum.reduce([np.roll(A, d, ax) for d in (-3, -2, 2, 3)]); q = nd.maximum_filter1d(np.abs(u(step(ref, ax))), 3, axis=ax)
        ins = inside[:a.shape[0], :a.shape[1]]; m = (A > .12) & (low > .89) & (side < .5 * A) & (q < .05) & ins; lab, N = nd.label(m, np.ones((3, 3))); n += N
        for sl in nd.find_objects(lab): p = (sl[ax].start + sl[ax].stop - 1) / 2 % 8; on += min(p - 7 if p > 3 else p + 1, 9) in (0, -.5, .5) ; at.append((p, sl[0].start, sl[1].start, ax))
    return n, on, at
if __name__ == '__main__':
    W = sys.argv[1]; G = load(W); C = own(W); P = {'today': REF / f'{W}-today.npy'} | dict(a.split('=') for a in sys.argv[2:]); B = own(W, 1); print(W, len(G), 'glints; the plane beside its own: %d edges' % count(np.where(np.isfinite(B), B, 0), C, G)[0])
    for name, f in P.items():
        v = np.load(f)[..., 1].astype('f4'); n, on, at = count(v, C, G); h = np.histogram([p[0] for p in at], np.arange(9) - .25)[0]; print('  %-10s %4d straight edges; by place on the 8 px grid %s' % (name, n, h), flush=True)
