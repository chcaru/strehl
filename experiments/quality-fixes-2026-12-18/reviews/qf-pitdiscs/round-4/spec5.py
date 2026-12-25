"""ROUND 4 of the form, written by me from the page q3-spec.md alone (sections "Changed in round 4", 3, 4), on the bench's replay, sums in 64 bits. Keeps all that the last steps need, so that each change can be taken in or out without another read.
   python spec5.py <window>  ->  out/<window>-state/*.npy, out/<window>-mine-{old,r4}.npy"""
import sys; sys.argv = [sys.argv[0], sys.argv[1], 'base']
import numpy as np, pathlib
if __name__ == '__main__':
    import spec3 as s; from spec3 import m, w, H, W, n, sh, F
    Z = H / 'out' / (W + '-state'); Z.mkdir(parents=True, exist_ok=True); sv = lambda k, a: np.save(Z / (k + '.npy'), np.asarray(a, F))
    lo = np.full(sh[0], np.inf, F); hi = -lo; ul = np.zeros_like(lo); uh = np.zeros_like(lo); vl = np.zeros_like(lo); vh = np.zeros_like(lo); Nl = lambda v: (1.8 + .4 * np.maximum(v, 0)) / 2
    for q in range(n):
        d = w._read(q); l = .5 * (d[1] + d[2]); a = l < lo; lo[a] = l[a]; vl[a] = d[-1][a]; a = l > hi; hi[a] = l[a]; vh[a] = d[-1][a]
    sv('ulow', vl / Nl(lo)); sv('uhigh', vh / Nl(hi)); sv('low', m.low); sv('high', m.high); sv('sum0', s.sum0); sv('today', s.today)
    for k in range(8): sv(f'level{k}', m.levels[k]); sv(f'mean{k}', s.mean[k])
    for k in (2, 3, 4): sv(f'most{k}', s.most[k])
    for k in range(4):
        d = s.S['page'][k]; some = d['den'] > 0; t = np.where(some, d['num'] / np.where(some, d['den'], 1), s.mean[k]); c = m.chosen[k]; sv(f'new{k}', np.where(some, s.mean[k] + (1 if c is None else c) * (t - s.mean[k]), s.mean[k])); np.save(Z / f'best{k}.npy', d['best']); np.save(Z / f'bestw{k}.npy', d['bestw']); sv(f'chosen{k}', np.ones(sh[k]) if c is None else c)
    print('kept', W, flush=True)
