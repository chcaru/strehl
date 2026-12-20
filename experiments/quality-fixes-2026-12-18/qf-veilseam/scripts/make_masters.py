"""qf-veilseam, step 2 (rule 57): the cured masters, in RGB, for the product's own develop and export.

    python -I make_masters.py <runs dir>

Writes <runs dir>/{today,cured,cured-plain}/master.tiff. Each starts as a byte copy of the depth window reviewer's
today master (Coff, read only); the two cured ones then have their pixels patched in place (the file layout, tags
and description stay the Strehl master's own: one uncompressed contiguous block, float32 RGB).

The form, per colour channel, on the crop rows 2900..5460, columns 0..2560 (the luma study's crop):
  T  today's crop; E the eye frames' render (P41to52) registered (+18, -4) on the eye's texture, as the study
  G3 the level-3 Gaussian (8 px cells = plane level 2), the engine's REDUCE
  a  1 on eye cells (left of the eye/bright label) within 256 px of the label's edge, a ramp to 0 at 384 px;
     the label is the per-row edge found on the eye render's luma (rows 4060..4320, columns 700..800), and the
     form acts ONLY in those rows (a row taper: full in 4060..4320, linear to 0 over 64 px outside). The luma
     study held the label outside those rows, which is wrong above row 4060 (the eye meets the black ground
     there); this finished picture does not act there.
  cured-plain   out = T + EXPAND^3(a * (G3(E) - G3(T)))
  cured         the level-3 difference median-filtered over 5 x 5 cells, then never darker than half of
                EXPAND^3(G3(E)) where the form acts (the study's K3M5 floorG)
UPPER BOUND: E is a render of the eye's own frames, not the fold's depth bins.

Checks printed: pixels changed (count, bounding box) per master; pixels outside the crop untouched (by
construction, verified by re-reading); every value finite.
"""
import hashlib
import os
import shutil
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

W = 'C:/strehl-scratch/impl/qf-review-depthwin/work'
TODAY = W + '/Coff/master.tiff'
EYE = W + '/P41to52/master.tiff'
LUMA = np.array([0.2126, 0.7152, 0.0722])
Y0F, X0F, SZ = 2900, 0, 2560
DX, DY = 18, -4
K, R1, R2 = 3, 256.0, 384.0
ROW0, ROW1, TAPER = 4060, 4320, 64.0
runs = sys.argv[1]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


tm = tifffile.memmap(TODAY, mode='r')
em = tifffile.memmap(EYE, mode='r')
T = np.asarray(tm[Y0F:Y0F + SZ, X0F:X0F + SZ, :3], dtype=np.float64)
E = np.asarray(em[Y0F + DY:Y0F + DY + SZ, X0F + DX:X0F + DX + SZ, :3], dtype=np.float64)
el = E @ LUMA
ev = np.arange(ROW0, ROW1 + 1) - Y0F
e_rows = S.row_edges(el, ev, 700, 800)
eo = np.empty(SZ, np.int64)
eo[:ev[0]] = e_rows[0]
eo[ev[0]:ev[-1] + 1] = e_rows
eo[ev[-1] + 1:] = e_rows[-1]
lab = (np.arange(SZ)[None, :] >= eo[:, None]).astype(np.int8)
sk = lab[::2 ** K, ::2 ** K]
dist = ndi.distance_transform_edt(sk == 0) * 2 ** K
a = np.clip((R2 - dist) / (R2 - R1), 0, 1) * (sk == 0)
rows_f = np.arange(sk.shape[0]) * 2 ** K + Y0F
rt = np.clip(1 - np.maximum(ROW0 - rows_f, rows_f - ROW1) / TAPER, 0, 1)
rt[(rows_f >= ROW0) & (rows_f <= ROW1)] = 1
a = a * rt[:, None]
print('label edge median %d (frame column), rows %d..%d; level-%d cells acted on %d' % (
    int(np.median(e_rows)) + X0F, ROW0, ROW1, K, int((a > 0).sum())), flush=True)


def up_from(d, shapes):
    for k in range(K - 1, -1, -1):
        d = S.expand_eng(d, shapes[k])
    return d


outs = {'today': None, 'cured-plain': np.empty_like(T), 'cured': np.empty_like(T)}
for c in range(3):
    gt = S.gauss_levels(T[..., c], K, 'eng')
    ge = S.gauss_levels(E[..., c], K, 'eng')
    shapes = [g.shape for g in gt]
    diff = ge[K] - gt[K]
    outs['cured-plain'][..., c] = T[..., c] + up_from(a * diff, shapes)
    o = T[..., c] + up_from(a * ndi.median_filter(diff, 5, mode='nearest'), shapes)
    act = up_from(a, shapes) > 0
    floor = np.minimum(0.5 * up_from(ge[K], shapes), T[..., c])
    outs['cured'][..., c] = np.where(act, np.maximum(o, floor), o)
for name in ('today', 'cured-plain', 'cured'):
    d = os.path.join(runs, name)
    os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, 'master.tiff')
    shutil.copyfile(TODAY, dst)
    if outs[name] is not None:
        new = outs[name].astype(np.float32)
        assert np.isfinite(new).all()
        mm = tifffile.memmap(dst, mode='r+')
        old = np.array(mm[Y0F:Y0F + SZ, X0F:X0F + SZ, :3])
        mm[Y0F:Y0F + SZ, X0F:X0F + SZ, :3] = new
        mm.flush()
        del mm
        ch = np.any(new != old, axis=2)
        ys, xs = np.nonzero(ch)
        print('%s: %d pixels changed, rows %d..%d, columns %d..%d; min value %.5f' % (
            name, int(ch.sum()), ys.min() + Y0F, ys.max() + Y0F, xs.min() + X0F, xs.max() + X0F,
            float(new.min())), flush=True)
    # outside the crop: equal to today's file (re-read)
    m2 = tifffile.memmap(dst, mode='r')
    same_out = (np.array_equal(m2[:Y0F], tm[:Y0F]) and np.array_equal(m2[Y0F + SZ:], tm[Y0F + SZ:])
                and np.array_equal(m2[Y0F:Y0F + SZ, X0F + SZ:], tm[Y0F:Y0F + SZ, X0F + SZ:]))
    del m2
    print('%s: size %d, sha256 %s, outside the crop equal to today: %s' % (
        name, os.path.getsize(dst), sha(dst), same_out), flush=True)
