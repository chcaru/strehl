"""Lane p4-proto: each assembled plane's transfer against a common reference, per ring and orientation.

  python -X faulthandler planemtf.py <out.json> [--arms a,c] [--planes DIR] [--ref 20-29] [--refarm c]

Reference: the mean of the reference groups' planes of --refarm (each registered to the first by the score's
registration, unbounded). For group g and arm: T = sum Re(X_g conj(X_ref)) / sum |X_ref|^2 over the
textured tiles' central 256 px (Hann), after the same registration and gain. A plane softer than the
reference reads under 1, rising with frequency. Orientation: |f_y| > 1.5 |f_x| (vertical detail) and the
converse.
"""
import json
import pathlib
import sys

import numpy as np

from common_p4 import ea, SCR

T, M = ea.T, ea.M
fy = np.fft.fftfreq(T)
FY, FX = fy[:, None] * np.ones((1, T)), fy[None, :] * np.ones((T, 1))
FR = np.hypot(FY, FX)
VERT = np.abs(FY) > 1.5 * np.abs(FX)
HORZ = np.abs(FX) > 1.5 * np.abs(FY)


def spec(img):
    w = img[M:M + T, M:M + T]
    return np.fft.fft2((w - w.mean()) * ea.HANN)


def main():
    a = sys.argv[1:]
    opt = dict(zip(a[1::2], a[2::2]))
    arms = opt.get('--arms', 'a,c').split(',')
    pdir = pathlib.Path(opt.get('--planes', str(SCR / 'planes')))
    lo, hi = [int(v) for v in opt.get('--ref', '20-29').split('-')]
    refarm = opt.get('--refarm', 'c')
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
    out = {'bands': ea.BANDS, 'ref': [lo, hi], 'refarm': refarm, 'arms': {}}
    for colour in ('green', 'red'):
        refp = [np.load(pdir / ('g%02d-%s-%s.npy' % (g, refarm, colour)), mmap_mode='r') for g in range(lo, hi + 1)]
        R = {}
        for t in tex:
            base = np.asarray(refp[0][t], float)
            acc = base.copy()
            for p in refp[1:]:
                b = np.asarray(p[t], float)
                b = b * (base[M:M + T, M:M + T].mean() / b[M:M + T, M:M + T].mean())
                dy, dx = ea.register(base, b)
                acc += ea.shift_img(b, dy, dx)
            R[t] = acc / len(refp)
        for arm in arms:
            rows = []
            for g in range(meta['groups']):
                p = np.load(pdir / ('g%02d-%s-%s.npy' % (g, arm, colour)), mmap_mode='r')
                num = {'vertical': np.zeros(5), 'horizontal': np.zeros(5)}
                den = {'vertical': np.zeros(5), 'horizontal': np.zeros(5)}
                for t in tex:
                    b = np.asarray(p[t], float)
                    b = b * (R[t][M:M + T, M:M + T].mean() / b[M:M + T, M:M + T].mean())
                    dy, dx = ea.register(R[t], b)
                    Xg, Xr = spec(ea.shift_img(b, dy, dx)), spec(R[t])
                    c, q = (Xg * np.conj(Xr)).real, np.abs(Xr) ** 2
                    for nm, msk in (('vertical', VERT), ('horizontal', HORZ)):
                        for n, (l, h) in enumerate(ea.BANDS):
                            m = msk & (FR >= l) & (FR < h)
                            num[nm][n] += c[m].sum()
                            den[nm][n] += q[m].sum()
                rows.append({nm: (num[nm] / den[nm]).tolist() for nm in num})
            out['arms'][arm + '-' + colour] = rows
            print('==', arm, colour)
            for g, r in enumerate(rows):
                print('  g%02d  vertical %s   horizontal %s' % (g, ' / '.join('%.3f' % v for v in r['vertical']),
                                                             ' / '.join('%.3f' % v for v in r['horizontal'])), flush=True)
    json.dump(out, open(a[0], 'w'), indent=1)


if __name__ == '__main__':
    main()
