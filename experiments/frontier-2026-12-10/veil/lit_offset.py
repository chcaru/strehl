"""Veil lane, part 2: the black error of a lit frame, from two exposures of one still scene.

  python lit_offset.py <capture folder with alternating long / short frames> [--scratch DIR]

The sensor has no masked columns in the RAW (rawpy's 36 columns beyond "visible" and the 28 beyond
the crop are ordinary lit photosites), so a lit frame's black error cannot be read directly. With a
long and a short exposure of the same scene, long = k short + c per CFA site: k from the bright
blocks (64 x 64 lattice blocks with the short frame between 300 and 3000 DN), then
c = median(long - k short) over the dim blocks (short under DIM DN: the black ground). If both
frames carry the same error o, c = o (1 - k), so o = c / (1 - k). Lamp drift between the two frames
moves k, not c. The frame-to-frame swing of the error (about 0.12 DN in the darks at ISO 100) adds
about 0.17 DN of scatter to one pair's o.
Also printed: the ground's level in the dim blocks in each frame, and the far ground as a share of
the frame's mean signal (an upper bound on a uniform veil).
"""
import argparse
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

DIM = 3.0
B = 64
ap = argparse.ArgumentParser()
ap.add_argument('folder')
ap.add_argument('--scratch', default='C:/strehl-scratch/frontier/veil/tmp-lit')
a = ap.parse_args()


def blocks(lat):
    h, w = lat.shape
    return lat[:h // B * B, :w // B * B].reshape(h // B, B, w // B, B).mean((1, 3))


frames = []
for g in common.groups(a.folder):
    for name in g['files']:
        cfa, clip, pattern, meta = common.decode(a.folder, name, a.scratch)
        frames.append({'shutter': round(g['shutter'], 4), 'mean': float(cfa.mean()),
                       'b': {pattern[sy][sx]: blocks(cfa[sy::2, sx::2]) for sy in (0, 1) for sx in (0, 1)}})
shs = sorted({f['shutter'] for f in frames})
long_s, short_s = shs[-1], shs[0]
longs = [f for f in frames if f['shutter'] == long_s]
shorts = [f for f in frames if f['shutter'] == short_s]
est = []
for fl, fs in zip(longs, shorts):
    row = []
    for site in ('R', 'G1', 'G2', 'B'):
        L, S = fl['b'][site], fs['b'][site]
        bright = (S > 300) & (S < 3000)
        k = float(np.median(L[bright] / S[bright]))
        dim = S < DIM
        c = float(np.median(L[dim] - k * S[dim]))
        row.append((k, c, c / (1 - k), int(dim.sum()), float(np.median(L[dim])), float(np.median(S[dim]))))
    est.append([r[2] for r in row])
    print('pair: k %s | c %s DN | black error o %s DN | dim blocks %d | ground long %s short %s DN | far ground / frame mean: long %.5f short %.5f'
          % (' '.join('%.4f' % r[0] for r in row), ' '.join('%+.3f' % r[1] for r in row), ' '.join('%+.3f' % r[2] for r in row), row[1][3],
             ' '.join('%.2f' % r[4] for r in row), ' '.join('%.2f' % r[5] for r in row), np.mean([r[4] for r in row]) / fl['mean'], np.mean([r[5] for r in row]) / fs['mean']))
est = np.array(est)
print('black error of the lit frames, mean over %d pairs per site (R G1 G2 B): %s DN; sd between pairs %s; all sites %.3f +- %.3f DN'
      % (len(est), np.round(est.mean(0), 3), np.round(est.std(0, ddof=1), 3), est.mean(), est.mean(1).std(ddof=1) / np.sqrt(len(est))))
