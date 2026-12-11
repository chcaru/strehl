"""Review of p4-proto, question 2: per-member sharpness from the RAWs alone, with no positions and no assembly.

Each member's single-site lattices (G1, G2: period 2 photosites, Nyquist 0.25 cycles/photosite) are windowed
and their power taken per orientation: high band over low band. A member blurred along y loses vertical-detail
power at the high band; a whole plane out of focus loses it in both orientations. Power spectra do not depend
on where a member sits, so nothing here uses the member positions (the alias partner at f - 0.5 adds a cross
term whose phase depends on the position; summed over a band and 14 tiles it averages towards zero, and the
control below measures what is left).

  python sharp.py <crops dir> [--plant]
"""
import json
import pathlib
import sys

import numpy as np

D = pathlib.Path(sys.argv[1])
meta = json.load(open(D / 'meta.json'))
pattern = meta['pattern']
tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
H2 = 240
fl = np.fft.fftfreq(H2) / 2.0
FY, FX = fl[:, None] * np.ones((1, H2)), fl[None, :] * np.ones((H2, 1))
FR = np.hypot(FY, FX)
VERT = np.abs(FY) > 1.5 * np.abs(FX)
HORZ = np.abs(FX) > 1.5 * np.abs(FY)
LOW = (FR >= 0.03) & (FR < 0.08)
HIGH = (FR >= 0.15) & (FR < 0.22)
WIN = np.hanning(H2)[:, None] * np.hanning(H2)[None, :]
G = [(y, x) for y in (0, 1) for x in (0, 1) if pattern[y][x] in ('G1', 'G2')]


def member_power(c):
    out = {}
    acc = np.zeros((H2, H2))
    for cy, cx in G:
        L = np.asarray(c[cy::2, cx::2], float)
        acc += np.abs(np.fft.fft2((L - L.mean()) * WIN)) ** 2
    for nm, m in (('v', VERT), ('h', HORZ)):
        out[nm] = (acc[m & HIGH].sum(), acc[m & LOW].sum())
    return out


def group_ratios(crops):
    """crops (tiles, 4, N, N) -> ratios (4 members, 2 orientations): sum over tiles of high / sum of low."""
    R = np.zeros((4, 2))
    for k in range(4):
        for o, nm in enumerate('vh'):
            hi = lo = 0.0
            for t in tex:
                p = member_power(crops[t, k])[nm]
                hi += p[0]
                lo += p[1]
            R[k, o] = hi / lo
    return R


def main():
    rows = []
    for g in range(meta['groups']):
        crops = np.load(D / ('g%02d.npy' % g), mmap_mode='r')
        rows.append(group_ratios(crops))
    R = np.array(rows)                                               # (30, 4, 2)
    ref = np.median(R.reshape(-1, 2), 0)
    print('series median high/low ratio (vertical, horizontal): %s' % ref.round(5).tolist())
    rel = R / ref                                                    # (30, 4, 2)
    print('member relative to the series median, vertical / horizontal (1 = typical):')
    for g in range(len(rows)):
        print('  g%02d  ' % g + '   '.join('m%d %.3f/%.3f' % (k + 1, rel[g, k, 0], rel[g, k, 1]) for k in range(4)) +
              '   | group mean %.3f/%.3f   m1 vs m2-4 vertical %.3f' % (rel[g, :, 0].mean(), rel[g, :, 1].mean(), rel[g, 0, 0] / rel[g, 1:, 0].mean()))
    mv = rel[:, :, 0].ravel()
    print('scatter of a member (vertical, all members): sd %.3f; within-group sd median %.3f' % (mv.std(), np.median(rel[:, :, 0].std(1))))
    json.dump({'ratios': R.tolist(), 'ref': ref.tolist()}, open(D.parent / 'sharp.json', 'w'))


if __name__ == '__main__':
    main()
