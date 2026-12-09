"""Gather lane (fix round 2026-12-09): the gather's loss at the positions the four-shot assembly really
samples, measured on one real plane.

  python phase.py <warpmap.txt> <frame k> <cover k> <master A.tiff> [<master B.tiff>] [--kernels=cr,keys-1.0]
                  [--block=32] [--bins=8] [--out=<json>] [--min-power=<quantile>] [--norm] [--offset=<photosites>]
                  [--depth=<result.depth.tif>]  (masters: each block's phase from its in-focus plane)

A and B are single-plane renders (every other plane refused, the full map's coverage scale, restoration
off) of plane k through the same placement, gathered with kernel A (default Catmull-Rom) and B. A plane
folded alone is its own gather. The green channel's source position for master pixel X (full resolution,
photosites) is x = 2 (Re(a' (X / 2 - c)) + Re b + c) with a' = a_k * k_cover (fit_to_cover composes the
cover scale before the placement; its b is the placement's), c the plane centre; likewise y. Its phase
frac(x) drifts across the frame with slope (1 - a') per pixel (about 0.007 at k_cover 0.993), so the
whole frame samples every phase, slowly: a period of ~150 px.

Per block (block x block master px, Hann, mean removed) the B3 power (0.30-0.50 cycles per photosite,
radial, axis bins out), binned by the block centre's phase (phi_x, phi_y), each folded to [0, 0.5] (a
symmetric kernel's response at phi and 1 - phi has the same modulus). Blocks below the --min-power
quantile of B3 power in A (dark ground) are left out. Because the phase is periodic over ~150 px, each
bin collects blocks from the whole frame, so the content averages out across bins and the bin means
trace |h_phi|^2 (signal and white source noise alike pass |h|^2; four-shot channels are measured, not
demosaiced, so the source noise is close to white).

Reported:
  * A's B3 power per phase bin relative to the bin at (0, 0) (where every interpolating kernel is the
    identity): measured |h|^2 against the prediction (kernels.py, uniform band weight), and the
    frame-average power relative to phase 0 (the loss as a power ratio; its root is amplitude).
  * B / A per bin (content cancels exactly): measured against predicted.
Controls: the bin means of a planted phase-free arm must be flat (A against itself shifted is not
available; the flat control is the B1 band, where both kernels are ~1 at every phase).
"""
import json
import re
import struct
import sys

import numpy as np
import tifffile

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
import kernels  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = {a[2:].split('=')[0]: (a.split('=', 1) + [''])[1] for a in sys.argv[1:] if a.startswith('--')}
mpath, k, kc = args[0], int(args[1]), float(args[2])
A = tifffile.memmap(args[3])
B = tifffile.memmap(args[4]) if len(args) > 4 else None
kn = opt.get('kernels', 'catmull-rom,keys-1.0').split(',')
BL = int(opt.get('block', 32))
NB = int(opt.get('bins', 8))
minq = float(opt.get('min-power', 0.5))
NORM = 'norm' in opt
OFF = float(opt.get('offset', 0) or 0)  # --offset: a constant added to both source phases (fitted: 0.5)  # --norm: per-block band power over B1 power, median per bin

txt = open(mpath).read()
gw, gh = map(int, re.search(r'^plane (\d+)x(\d+)', txt, re.M).groups())
line = re.search(rf'^{k} placed (\S+) (\S+) (\S+) (\S+)', txt, re.M).groups()
are, aim, bre, bim = (struct.unpack('>d', bytes.fromhex(h))[0] for h in line)
a = complex(are, aim) * kc
b = complex(bre, bim)
cx, cy = gw * 0.5, gh * 0.5
H, W = A.shape[:2]
assert (W, H) == (2 * gw, 2 * gh), (W, H, gw, gh)


PLACED = {int(i): (complex(*(struct.unpack('>d', bytes.fromhex(h))[0] for h in (p, q))) * kc,
                   complex(*(struct.unpack('>d', bytes.fromhex(h))[0] for h in (r_, s_))))
          for i, p, q, r_, s_ in re.findall(r'^(\d+) placed (\S+) (\S+) (\S+) (\S+)', txt, re.M)}
DEPTH = None
if opt.get('depth'):  # a master: each block takes the placement of its in-focus plane (the depth map's)
    import json
    side = json.load(open(opt['depth'].replace('.depth.tif', '.depth.json')))
    pages = tifffile.TiffFile(opt['depth']).pages
    DEPTH = (pages[0].asarray(), pages[1].asarray(), side['cell_plane_px'], side['analysis_origin_plane_px'])


def src(X, Y, aa=None, bb=None):
    aa = a if aa is None else aa
    bb = b if bb is None else bb
    u = complex(X / 2 - cx, Y / 2 - cy)
    q = aa * u + bb
    return 2 * (q.real + cx), 2 * (q.imag + cy)


def block_frame(x0, y0):
    """The block's in-focus plane from the depth map (median of its cells with a peak), or None."""
    foc, con, cell, (ox, oy) = DEPTH
    c0x, c1x = (x0 // 2 - ox) // cell, ((x0 + BL) // 2 - ox - 1) // cell + 1
    c0y, c1y = (y0 // 2 - oy) // cell, ((y0 + BL) // 2 - oy - 1) // cell + 1
    f = foc[max(c0y, 0):c1y, max(c0x, 0):c1x]
    c = con[max(c0y, 0):c1y, max(c0x, 0):c1x]
    f = f[c > 0]
    if f.size == 0 or np.ptp(f) > 1.0:
        return None
    return int(round(float(np.median(f))))


bands = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.50)}
f1 = np.fft.fftfreq(BL)
fy, fx = f1[:, None], f1[None, :]
fr = np.hypot(fy, fx)
axis = (np.abs(fy) < 1.5 / BL) | (np.abs(fx) < 1.5 / BL)
masks = {n: (fr >= lo) & (fr < hi) & ~axis for n, (lo, hi) in bands.items()}
hann = np.outer(np.hanning(BL), np.hanning(BL))

rows = []
for y0 in range(0, H - BL + 1, BL):
    ga = np.asarray(A[y0:y0 + BL, :, 1], np.float64)
    gb = np.asarray(B[y0:y0 + BL, :, 1], np.float64) if B is not None else None
    for x0 in range(0, W - BL + 1, BL):
        ta = ga[:, x0:x0 + BL]
        if not np.isfinite(ta).all() or ta.max() <= 0:
            continue
        if DEPTH is not None:
            kf = block_frame(x0, y0)
            if kf is None or kf not in PLACED:
                continue
            sx, sy = src(x0 + BL / 2 - 0.5, y0 + BL / 2 - 0.5, *PLACED[kf])
        else:
            sx, sy = src(x0 + BL / 2 - 0.5, y0 + BL / 2 - 0.5)
        za = np.fft.fft2((ta - ta.mean()) * hann)
        px, py = (sx + OFF) % 1.0, (sy + OFF) % 1.0
        r = {'x': x0, 'y': y0, 'px': px, 'py': py,
             'A': {n: float((np.abs(za[m]) ** 2).sum()) for n, m in masks.items()}}
        if gb is not None:
            zb = np.fft.fft2((gb[:, x0:x0 + BL] - gb[:, x0:x0 + BL].mean()) * hann)
            r['B'] = {n: float((np.abs(zb[m]) ** 2).sum()) for n, m in masks.items()}
        rows.append(r)

pa = np.array([r['A']['B3'] for r in rows])
keep = pa >= np.quantile(pa, minq)
rows = [r for r, kp in zip(rows, keep) if kp]
fold = lambda p: np.minimum(p, 1 - p)  # noqa: E731
qx = np.array([fold(r['px']) for r in rows])
qy = np.array([fold(r['py']) for r in rows])
edges = np.linspace(0, 0.5, NB + 1)
ix = np.clip(np.digitize(qx, edges) - 1, 0, NB - 1)
iy = np.clip(np.digitize(qy, edges) - 1, 0, NB - 1)
cent = (edges[:-1] + edges[1:]) / 2

# predictions: E|h_px(fx) h_py(fy)|^2 over the band at the bin centre phases
fB = np.fft.fftfreq(256)
FY, FX = fB[:, None], fB[None, :]
FR = np.hypot(FY, FX)
AX = (np.abs(FY) < 1.5 / 256) | (np.abs(FX) < 1.5 / 256)


def pred(kname, phx, phy, band):
    lo, hi = bands[band]
    m = (FR >= lo) & (FR < hi) & ~AX
    hx = np.abs(kernels.response(kname, [phx], np.abs(fB))[0])
    hy = np.abs(kernels.response(kname, [phy], np.abs(fB))[0])
    return float((np.outer(hy, hx) ** 2)[m].mean())


out = {'map': mpath, 'frame': k, 'cover': kc, 'a': [a.real, a.imag], 'b': [b.real, b.imag], 'block': BL,
       'blocks': len(rows), 'kernels': kn, 'bins': []}
print(f'plane {k}: a\' = {a.real:.6f}{a.imag:+.2e}i, b = ({b.real:.4f}, {b.imag:.4f}); phase slope '
      f'{1 - a.real:.5f}/px (period {1 / abs(1 - a.real):.0f} px); {len(rows)} blocks of {BL} px kept')
for band in bands:
    meas = np.full((NB, NB), np.nan)
    ratio = np.full((NB, NB), np.nan)
    cnt = np.zeros((NB, NB), int)
    for i in range(NB):
        for j in range(NB):
            sel = (ix == i) & (iy == j)
            cnt[j, i] = sel.sum()
            if sel.sum() < 3:
                continue
            va = np.array([rows[t]['A'][band] for t in np.nonzero(sel)[0]])
            if NORM:  # each block's band power over its own B1 power (B1 is ~1 at every phase)
                va = va / np.array([rows[t]['A']['B1'] for t in np.nonzero(sel)[0]])
            meas[j, i] = np.median(va) if NORM else va.mean()
            if B is not None:
                vb = np.array([rows[t]['B'][band] for t in np.nonzero(sel)[0]])
                ratio[j, i] = vb.sum() / va.sum()
    pA = np.array([[pred(kn[0], cent[i], cent[j], band) for i in range(NB)] for j in range(NB)])
    pB = np.array([[pred(kn[1], cent[i], cent[j], band) for i in range(NB)] for j in range(NB)])
    # normalise A to its own (0, 0) bin, predictions likewise (the (0,0) bin centre is not exactly 0)
    mA = meas / meas[0, 0]
    pAn = pA / pA[0, 0]
    ok = np.isfinite(mA)
    w = cnt[ok]
    avg_meas = float((mA[ok] * w).sum() / w.sum())
    avg_pred = float((pAn[ok] * w).sum() / w.sum())
    corr = float(np.corrcoef(np.log(mA[ok]), np.log(pAn[ok]))[0, 1])
    line = (f'{band}: A ({kn[0]}) power vs its (0,0) bin, block-weighted mean: measured {avg_meas:.3f} '
            f'(amplitude {np.sqrt(avg_meas):.3f}), predicted {avg_pred:.3f} ({np.sqrt(avg_pred):.3f}); '
            f'log corr {corr:.3f}; worst bin measured {np.nanmin(mA):.3f} predicted {pAn[ok].min():.3f}')
    rec = {'band': band, 'measured_A_rel00': mA.tolist(), 'pred_A_rel00': pAn.tolist(), 'count': cnt.tolist(),
           'avg_measured': avg_meas, 'avg_pred': avg_pred, 'log_corr': corr}
    if B is not None:
        okb = np.isfinite(ratio)
        wb = cnt[okb]
        pr = pB / pA
        rb = float((ratio[okb] * wb).sum() / wb.sum())
        prb = float((pr[okb] * wb).sum() / wb.sum())
        cb = float(np.corrcoef(ratio[okb], pr[okb])[0, 1]) if band != 'B1' else float('nan')
        line += (f'\n     B/A ({kn[1]} / {kn[0]}) power: measured {rb:.3f} (amplitude {np.sqrt(rb):.3f}), '
                 f'predicted {prb:.3f} ({np.sqrt(prb):.3f}); per-bin corr {cb:.3f}; '
                 f'bin range measured {np.nanmin(ratio):.3f}-{np.nanmax(ratio):.3f}, predicted '
                 f'{pr[okb].min():.3f}-{pr[okb].max():.3f}')
        rec.update({'ratio_BA': ratio.tolist(), 'pred_ratio_BA': pr.tolist(), 'avg_ratio': rb,
                    'avg_pred_ratio': prb, 'ratio_corr': cb})
    print(line)
    out['bins'].append(rec)
if 'out' in opt:
    json.dump(out, open(opt['out'], 'w'))
