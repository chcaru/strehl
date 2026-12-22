"""qf-closeupp0 D and F: does the detail ratio survive a change of region, and where did 1.96 come from?

    python regions.py <cfg json> <detail json> <out txt>

Uses tiled-step0's detail.py (its spectra, its crossing) on the tile pairs that run kept.
  regions   the pairs split into a 3 x 3 grid of the close-up's frame; a region with 12 pairs or more gets its ratio
  old way   2026-11-23's reading rebuilt: regions drawn by hand, one per picture, no re-registration of the halves,
            the most textured third of the tiles, 512 px tiles in BOTH pictures (object-detail.py's own rules), S/N read
            at 10. The regions' centres were not recorded, so they are scanned over the pronotum and the spread is given
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[3] / 'tiled-step0-2026-12-17' / 'scripts'))
import detail as D  # noqa: E402

cfg, res = json.loads(pathlib.Path(sys.argv[1]).read_text()), json.loads(pathlib.Path(sys.argv[2]).read_text())
ca, cb, wa, wb = (D.luma(cfg[s][k]) for s, k in (('close', 'a'), ('close', 'b'), ('wide', 'a'), ('wide', 'b')))
T, Tw = res['tile_close'], res['tile_wide']
M = np.asarray(res['M_close_to_wide'])
m = 1 / abs(np.linalg.det(M[:, :2])) ** 0.5
L = []


def say(s):
    L.append(s)
    print(s, flush=True)


def spectra(a, b, y, x, n, scale, corr=True):
    return D.tile_spectra(a[y:y + n, x:x + n], b[y:y + n, x:x + n], scale, corr)[:2]


def f10(q, nyq):
    s, n = np.median([v[0] for v in q], 0), np.median([v[1] for v in q], 0)
    return D.crossing(s / np.maximum(n, 1e-30), nyq)


P = res['pair_list']
sc = [spectra(ca, cb, cy - T // 2, cx - T // 2, T, 1.0) for cy, cx, _, _ in P]
sw = [spectra(wa, wb, y0, x0, Tw, m) for _, _, y0, x0 in P]
H, W = ca.shape
say('%s: %d pairs, m %.4f' % (res.get('label'), len(P), m))
got = []
for r in range(3):
    for c in range(3):
        q = [i for i, p in enumerate(P) if p[0] * 3 // H == r and p[1] * 3 // W == c]
        if len(q) < 12:
            continue
        (fc, wc), (fw, ww) = f10([sc[i] for i in q], 0.5), f10([sw[i] for i in q], 0.5 / m)
        got.append(fc / fw)
        say('  region row %d column %d: %3d pairs, f10 close %.3f (%s) wide %.4f (%s), ratio %.2f' % (r, c, len(q), fc, wc, fw, ww, fc / fw))
if got:
    say('  over regions: lowest %.2f, median %.2f, highest %.2f' % (min(got), np.median(got), max(got)))


def old(a, b, cx, cy, half, scale, nyq):
    q = []
    for y in range(cy - half, cy + half - T + 1, T // 2):
        for x in range(cx - half, cx + half - T + 1, T // 2):
            if 0 <= y and 0 <= x and y + T <= a.shape[0] and x + T <= a.shape[1] and a[y:y + T, x:x + T].mean() > 0:
                s, n = spectra(a, b, y, x, T, scale, False)
                q.append((s[(D.MID > 0.05 / scale) & (D.MID < 0.15 / scale)].sum(), s, n))
    if len(q) < 4:
        return None
    q = sorted(q, key=lambda t: -t[0])[:max(4, len(q) // 3)]
    f, w = f10([(s, n) for _, s, n in q], nyq)
    return f if w == 'crossed' else None


ys, xs = np.array([p[0] for p in P]), np.array([p[1] for p in P])
cx0, cy0 = int(np.median(xs)), int(np.median(ys))
wx0, wy0 = (M @ np.array([cx0, cy0, 1.0])).astype(int)
fc = [v for dx in (-900, 0, 900) for dy in (-900, 0, 900) if (v := old(ca, cb, cx0 + dx, cy0 + dy, 1280, 1.0, 0.5))]
fw = [v for dx in (-320, 0, 320) for dy in (-320, 0, 320) if (v := old(wa, wb, wx0 + dx, wy0 + dy, 640, m, 0.5 / m))]
if fc and fw:
    r = np.array([a / b for a in fc for b in fw])
    say('old way, hand-drawn regions moved about the subject: %d close, %d wide centres; ratio from %.2f to %.2f, median %.2f; '
        '%.0f %% of the choices read 1.9 or more' % (len(fc), len(fw), r.min(), r.max(), np.median(r), 100 * (r >= 1.9).mean()))
pathlib.Path(sys.argv[3]).write_text('\n'.join(L) + '\n', newline='\n')
