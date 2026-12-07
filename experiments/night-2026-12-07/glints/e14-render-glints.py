# python e14-render-glints.py <scratch E> <master.tiff> <out.json> <warpmap.txt> <first plane number> <placement.json from fit-placement.py>
"""Is the render's glint softer than the single short frame at the glint's own focus?

E holds hl/ (glint-cache.py), glints.npz (glint-track.py), <depth>.npz (e14-glint-depth.py) and
same-metric.npz (e14-same-metric.py). For each glint whose surface focus was confidently measured:

  * own-focus size: the glint's adaptive Gaussian-matched variance (glint-track.py's `adaptive`,
    photosites divided by the glint's own colour, a colour with no measured gain at weight zero as
    glint-remeasure.py, px^2 per axis averaged) in the short frame
    nearest its own best focus (by the same fine-band criterion as the surface);
  * surface-focus size: the same measure in the short frame nearest the surface's focus around it;
  * render size: the same measure on the render's linear master (RGB32 float, scene-linear BT.709),
    luminance 0.2126 R + 0.7152 G + 0.0722 B, background the median of the window's outer ring.

The master is in the reference plane's coordinates, not the short frame's. Placement: the engine's
own warp sidecar (warpmap.py; the short group follows its plane's long group within 0.1 px) with the
global correction fit-placement.py fits from witness.py's offsets, then the master's local maximum within 3 px (the refinement's
size is reported: a correct placement needs about a px or less). Glints whose master window holds another peak above a quarter of theirs
within 12 px are reported separately as not isolated (glint-track.py's isolation rule).

Failing input for the comparison: the frames at the surface's focus (what a merge that draws every
glint at the surface's depth would show) are measured beside the own-focus frames by the same
estimator; and a planted blur (each master window convolved with a Gaussian of variance 1 px^2)
must read about +1 px^2 against the unblurred window.

Reported per stack: medians and quartiles of the three sizes, of render minus own-focus and
surface minus own-focus, and their dependence on the glint's offset from the surface.
"""
import importlib.util, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, tifffile
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    'gt', HERE.parents[1] / 'improvement-opportunities-2026-12-05' / 'analysis' / 'glint-track.py')
gt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gt)
HALF, YY, XX, RING = gt.HALF, gt.YY, gt.XX, gt.RING

import warpmap as wmap
E = pathlib.Path(sys.argv[1])
master = tifffile.memmap(sys.argv[2]) if sys.argv[2].lower().endswith(('.tif', '.tiff')) else None
out = pathlib.Path(sys.argv[3])
WARP = pathlib.Path(sys.argv[4])                    # the warp sidecar the render used (its cache dir)
PLANE0 = int(sys.argv[5])                           # plane number of warp frame 0
GLOB = json.loads(pathlib.Path(sys.argv[6]).read_text())['glob']   # fit-placement.py's correction
dname = 'e14-depth-wide.npz'
hm = json.loads((E / 'hl/meta.json').read_text())
hc = np.load(E / 'hl/cube.npy', mmap_mode='r')
black = hm['black'][0]
pat, cols = np.array(hm['pattern']), hm['colours']
letter = np.array([[cols[pat[0, 0]], cols[pat[0, 1]]], [cols[pat[1, 0]], cols[pat[1, 1]]]])
g = np.load(E / 'glints.npz')
d = np.load(E / dname)
s = np.load(E / 'same-metric.npz')
good = s['good']
idx = s['idx'][good]
off_en = s['off_energy'][good]                     # glint (same criterion) minus surface, planes
bstep = float(s['bstep'])
hfocus = np.array([f['focus'] for f in hm['frames']], np.float64)
hstep = float(np.median(np.diff(hfocus)))
okb = d['okb']
zb_all = d['zb'][okb][good]
frame = g['frame'][idx]
gain = g['gain'][idx]
pos = g['pos'][idx]
offs = list(g['offsets'])
ze = zb_all + off_en * bstep                        # the glint's own focus by the same criterion
shape = hc.shape[1:]


def frame_patch(j, p, gn):
    """Short frame j at position p (y,x): colour-normalised window and the sub-pixel start."""
    iy, ix = int(round(p[0])), int(round(p[1]))
    if not (HALF + 1 < iy < shape[0] - HALF - 1 and HALF + 1 < ix < shape[1] - HALF - 1):
        return None
    v = np.asarray(hc[j, iy - HALF:iy + HALF + 1, ix - HALF:ix + HALF + 1]).astype(np.float32) - black
    col = letter[(iy + YY.astype(int)) % 2, (ix + XX.astype(int)) % 2]
    gmap = np.ones_like(v)
    for c, name in enumerate('RGB'):
        gmap = np.where(col == name, gn[c], gmap)
    w = np.isfinite(gmap).astype(np.float32)          # a colour without a gain gets weight zero
    if not np.isfinite(gn[1]) or w.mean() < 0.5:
        return None
    v = np.where(w > 0, v / np.where(w > 0, gmap, 1), 0)
    v = v - np.median(v[RING & (w > 0)])
    return v, np.float32(p[0] - iy), np.float32(p[1] - ix), w


def measure(v, fy=0.0, fx=0.0, w=None):
    w = np.ones_like(v) if w is None else w
    cen, C, S, ok = gt.adaptive(v[None], w[None], np.array([fy], np.float32), np.array([fx], np.float32))
    return (0.5 * (C[0, 0] + C[0, 1]), cen[0]) if ok[0] else (np.nan, None)


def nearest_frame(z):
    return int(np.argmin(np.abs(hfocus - z)))


def carried(t, j):
    """Track position of glint t in short frame j (the tracker's own carried positions)."""
    o = j - frame[t]
    if -offs[-1] <= o <= offs[-1]:
        p = pos[t, offs.index(o)]
        if np.isfinite(p).all():
            return p
    return None


rows = []
for t in range(len(idx)):
    jo, js = nearest_frame(ze[t]), nearest_frame(zb_all[t])
    po, ps = carried(t, jo), carried(t, js)
    if po is None or ps is None:
        continue
    a, b = frame_patch(jo, po, gain[t]), frame_patch(js, ps, gain[t])
    if a is None or b is None:
        continue
    so, co = measure(*a)
    ss, cs = measure(*b)
    if not (np.isfinite(so) and np.isfinite(ss)):
        continue
    rows.append({'t': t, 'own': float(so), 'surf': float(ss), 'p_own': (po + 0).tolist(),
                 'peak_own': float(a[0][HALF - 2:HALF + 3, HALF - 2:HALF + 3].max()), 'jo': jo, 'js': js,
                 'off': float(off_en[t])})
print('glints with both frame sizes', len(rows), flush=True)

res = {'n_frames_both': len(rows)}
if master is not None:
    M = master
    H, W = M.shape[:2]

    def lum_patch(y, x, h=HALF):
        if not (h < y < H - h - 1 and h < x < W - h - 1):
            return None
        p = np.asarray(M[y - h:y + h + 1, x - h:x + h + 1, :3]).astype(np.float32)
        return p @ np.array([0.2126, 0.7152, 0.0722], np.float32)

    # placement: the engine's own warp sidecar (the one the render used) carries the glint's own-focus
    # frame into the reference plane, with fit-placement.py's global correction; then the master's
    # local maximum within 3 px.
    warp = wmap.load(WARP)
    hplane = [f['plane'] for f in hm['frames']]

    def to_master(p, j):
        return wmap.frame_to_master(p[0], p[1], warp, hplane[j] - PLANE0, GLOB)

    res['placement'] = {'warp': str(WARP), 'glob': GLOB}
    refine = []
    for r in rows:
        y, x = (int(round(v)) for v in to_master(r['p_own'], r['jo']))
        p = lum_patch(y, x, HALF + 3)
        if p is None:
            r['render'] = np.nan
            continue
        sm = ndimage.gaussian_filter(p, 1.0)
        # local maximum within 3 px of the shifted position
        cy, cx = HALF + 3, HALF + 3
        sub = sm[cy - 3:cy + 4, cx - 3:cx + 4]
        k = np.unravel_index(np.argmax(sub), sub.shape)
        ky, kx = cy - 3 + k[0], cx - 3 + k[1]
        refine.append((ky - cy, kx - cx))
        v = p[ky - HALF:ky + HALF + 1, kx - HALF:kx + HALF + 1]
        if v.shape != (2 * HALF + 1, 2 * HALF + 1):
            r['render'] = np.nan
            continue
        v = v - np.median(v[RING])
        # isolation: no other peak above a quarter of this one within 12 px
        vs = ndimage.gaussian_filter(v, 1.0)
        mx = ndimage.maximum_filter(vs, size=5)
        peaks = (vs == mx) & (vs > 0.25 * vs[HALF, HALF]) & (np.hypot(YY, XX) <= 12) & (np.hypot(YY, XX) > 2.5)
        if vs[HALF, HALF] <= 0:
            r['render'] = np.nan
            continue
        r['isolated'] = not peaks.any()
        r['render'], _ = measure(v)
        r['render_peak'] = float(v[HALF - 2:HALF + 3, HALF - 2:HALF + 3].max())
        # planted control: the same window blurred by a Gaussian of variance 1 px^2 must read +1
        r['render_blur1'], _ = measure(ndimage.gaussian_filter(v, 1.0))
    refine = np.array(refine, np.float64)
    res['placement']['refine_px_median_abs'] = np.median(np.abs(refine), 0).round(2).tolist()
    res['placement']['refine_at_limit_share'] = round(float(np.mean(np.abs(refine).max(1) >= 3)), 3)


def q(v):
    v = np.asarray(v, np.float64)
    v = v[np.isfinite(v)]
    if not len(v):
        return {'n': 0}
    return {'n': int(len(v)), 'median': round(float(np.median(v)), 3),
            'q25': round(float(np.percentile(v, 25)), 3), 'q75': round(float(np.percentile(v, 75)), 3)}


own = np.array([r['own'] for r in rows])
surf = np.array([r['surf'] for r in rows])
off = np.array([r['off'] for r in rows])
res['own_focus_size_px2'] = q(own)
res['surface_focus_size_px2'] = q(surf)
res['surface_minus_own_px2'] = q(surf - own)
res['surface_over_own'] = q(surf / own)
for lo, hi in ((0, 1), (1, 2), (2, 4), (4, 99)):
    sel = (np.abs(off) >= lo) & (np.abs(off) < hi)
    res[f'surface_over_own_offset_{lo}-{hi}_planes'] = q((surf / own)[sel])
if master is not None:
    ren = np.array([r.get('render', np.nan) for r in rows])
    res['render_size_px2'] = q(ren)
    res['render_minus_own_px2'] = q(ren - own)
    res['render_over_own'] = q(ren / own)
    res['render_over_surface'] = q(ren / surf)
    iso = np.array([bool(r.get('isolated', False)) for r in rows])
    res['render_over_own_isolated'] = q((ren / own)[iso])
    res['render_over_surface_isolated'] = q((ren / surf)[iso])
    res['control_planted_blur_1px2_reads'] = q(np.array([r.get('render_blur1', np.nan) for r in rows]) - ren)
    for lo, hi in ((0, 1), (1, 2), (2, 4), (4, 99)):
        sel = (np.abs(off) >= lo) & (np.abs(off) < hi)
        res[f'render_over_own_offset_{lo}-{hi}_planes'] = q((ren / own)[sel])
out.write_text(json.dumps(res, indent=1))
np.savez(out.with_suffix('.npz'), own=own, surf=surf, off=off,
         render=np.array([r.get('render', np.nan) for r in rows]),
         p_own=np.array([r['p_own'] for r in rows]), t=np.array([r['t'] for r in rows]),
         jo=np.array([r['jo'] for r in rows]), js=np.array([r['js'] for r in rows]))
print(json.dumps(res, indent=1))
