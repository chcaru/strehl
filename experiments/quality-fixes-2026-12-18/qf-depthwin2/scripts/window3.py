"""qf-depthwin2: a confined depth window (v1 intervals plus a mask) made only from the preview's dump.

    python -I window3.py <preview dump dir> <plain render's result.depth.json> <out dir> [key=value ...]

Inputs:
- the dump `STREHL_QF_PREVIEW_DUMP` wrote during the lateral-colour preview, before the main fold: per 8 plane px
  cell the preview's focus (whole-stack frame units) and contrast, and per preview frame each cell's mean and largest
  green luma;
- the plain render's `result.depth.json` for the header only (the folded frames' names, the cells, the domain):
  no value of the plain render's picture or depth map is read.

Steps (all on the preview's data):
1. Intervals per cell and level: window.py's rule, unchanged constants, on the preview's focus and contrast.
2. False light: for a windowed cell c with interval [lo, hi] (level 0), near = the preview frames inside it (else the
   one nearest its focus), far = the preview frames more than `taper` outside it. q = max(far cell mean) / mean(near
   cell mean); e = the difference. A candidate when q >= q0 and e >= e0 (fractions of white).
3. Sources: cells whose largest luma reaches `src` x white in some preview frame. The mask's core: candidate
   components (8-connected) that touch a source grown by one cell. Light that far frames spread from a source is the
   source's defocus disc, so the core's extent is the measured disc, not a chosen radius. `grow` widens it by
   that many cells; grow=-1 takes every cell with an interval (the window everywhere except fused cells).
4. Fused cells, left as today: cells whose largest luma reaches `fused` x white in a preview frame within `fnear`
   frames of the cell's own focus (a glint in focus there), grown by `fgrow` cells.
5. The seam: m = 1 on the core, falling linearly to 0 over `feather` cells outside it and over `ffeather` cells
   towards fused cells (which stay as today);
   a cell's interval widens by (1 - m) x the stack's length on each side, so the admitted frames grow smoothly from
   the window to every frame. m = 0 is open.

Writes window.json (v1 intervals; `mask` names mask.bin, the cells' m as f32, read by the engine for the white's
set-aside and hashed), window.bin, mask.bin, mask-stats.txt, mask.npz (core, sources, fused, m).
"""
import hashlib
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

PARAMS = {'cmin': 5.0, 'cfull': 20.0, 'w0': 4.0, 'wextra': 4.0, 'nmin': 4, 'wmax': 40.0, 'foot': 1.2,
          'taper': 4.0, 'levels': 7, 'glint': 1, 'q': 0.1, 'kmin': 0.25,
          'q0': 2.0, 'e0': 0.015, 'src': 1.0, 'fused': 1.0, 'fnear': 8.0, 'fgrow': 1, 'feather': 4, 'ffeather': 1, 'grow': 0, 'inherit': 0, 'fill': 0, 'nbfill': 0, 'depth': '', 'split': 0, 'csplit': 4, 'fineopen': 0, 'pad': 0.0, 'fusedmax': 99,
          'white': 1.0}
OPEN_LO, OPEN_HI = -1.0e9, 1.0e9


def intervals(d, c, nf, prm):
    """window.py's interval 1 and coarse levels (mode quant), unchanged."""
    known = c >= prm['cmin']
    big, small = 1.0e9, -1.0e9
    nb = ndi.uniform_filter(known.astype(np.float64), 3, mode='constant') * 9
    lo = ndi.minimum_filter(np.where(known, d, big), 3, mode='constant', cval=big)
    hi = ndi.maximum_filter(np.where(known, d, small), 3, mode='constant', cval=small)
    conf = np.clip((c - prm['cmin']) / (prm['cfull'] - prm['cmin']), 0, 1)
    w = prm['w0'] + prm['wextra'] * (1 - conf)
    lo, hi = lo - w, hi + w
    ok = known & (nb >= prm['nmin'] - 0.5) & (hi - lo <= prm['wmax'])
    lo0, hi0 = np.where(ok, lo, OPEN_LO), np.where(ok, hi, OPEN_HI)
    cen0 = np.where(ok, (lo0 + hi0) / 2, np.nan)
    bins = np.clip(np.round(np.nan_to_num(cen0, nan=-1)).astype(int), -1, nf)
    levels = []
    for k in range(int(prm['levels'])):
        if k < 2:
            levels.append((lo0.copy(), hi0.copy()))
            continue
        sig = prm['foot'] * 2 ** k / 8
        g = lambda a: ndi.gaussian_filter(a.astype(np.float64), sig, mode='constant', truncate=3.0)  # noqa: E731
        wk, tot = g(ok), g(np.ones_like(ok))
        cum = np.zeros_like(wk)
        lk = np.full(wk.shape, np.nan)
        hk = np.full(wk.shape, np.nan)
        for b in range(nf + 1):
            m = bins == b
            if not m.any():
                continue
            cum += g(m)
            frac = cum / np.maximum(wk, 1e-12)
            lk = np.where(np.isnan(lk) & (frac >= prm['q']), b, lk)
            hk = np.where(np.isnan(hk) & (frac >= 1 - prm['q']), b, hk)
        hk = np.where(np.isnan(hk), nf, hk)
        okk = (wk / tot >= prm['kmin']) & ~np.isnan(lk)
        lk, hk = lk - prm['w0'], hk + prm['w0']
        okk &= (hk - lk) <= prm['wmax'] + 2 * prm['w0']
        levels.append((np.where(okk, lk, OPEN_LO), np.where(okk, hk, OPEN_HI)))
    return ok, levels


def apply_inherit(levels, prm):
    if prm['inherit'] <= 0:
        return levels
    l0, h0 = levels[0]
    has0 = l0 > OPEN_LO / 2
    if prm['inherit'] >= 2:
        return [(l0.copy(), h0.copy()) for _ in levels]
    return [(np.where(has0, l0, lk), np.where(has0, h0, hk)) for lk, hk in levels]


def main():
    dump, header, out = (pathlib.Path(a) for a in sys.argv[1:4])
    prm = dict(PARAMS)
    for kv in sys.argv[4:]:
        k, v = kv.split('=', 1)
        prm[k] = v if isinstance(PARAMS[k], str) else type(PARAMS[k])(float(v))
    side = json.loads(header.read_text())
    pj = json.loads((dump / 'preview.json').read_text())
    cw, ch = pj['cells']
    assert [cw, ch] == side['cells'] and pj['cell_plane_px'] == 8, (pj['cells'], side['cells'])
    nf = len(side['frames'])
    assert pj['frames'] == nf, (pj['frames'], nf)
    kept = np.array(pj['recorded'], float)
    dep = np.fromfile(dump / 'depth.bin', '<f4').reshape(2, ch, cw).astype(np.float64)
    d, c = dep
    lum = np.fromfile(dump / 'luma.bin', '<f4').reshape(len(kept), 2, ch, cw).astype(np.float64)
    mean, mx = lum[:, 0], lum[:, 1]
    white = prm['white']

    ok0, levels = intervals(d, c, nf, prm)
    # The interval each level admits (the root, 00:55; the rule is the reviewer's to choose): inherit=0 each
    # level's own estimate (as the prototype); 1 level 0's interval wherever level 0 has one, the level's own
    # elsewhere; 2 level 0's interval or open at every level (the reviewer's "Cown0"). The false-light test below
    # reads the levels as estimated (step 2), whatever the rule.
    est = [(lk.copy(), hk.copy()) for lk, hk in levels]
    levels = apply_inherit(levels, prm)
    # The test's interval: each cell's finest level with one (glare on a dark ground has no fine structure, so
    # only the coarse levels give it an interval).
    lo0, hi0 = est[0][0].copy(), est[0][1].copy()
    for lk, hk in est[1:]:
        fill = (lo0 < OPEN_LO / 2) & (lk > OPEN_LO / 2)
        lo0, hi0 = np.where(fill, lk, lo0), np.where(fill, hk, hi0)
    ok = lo0 > OPEN_LO / 2

    # 2. False light per windowed cell.
    fk = kept[:, None, None]
    inside = (fk >= lo0[None]) & (fk <= hi0[None])
    nearest = np.abs(fk - d[None]).argmin(axis=0)
    none_inside = ~inside.any(axis=0)
    inside[nearest, np.arange(ch)[:, None], np.arange(cw)[None, :]] |= none_inside
    near = np.where(inside, mean, np.nan)
    near_mean = np.nanmean(near, axis=0)
    far_mask = (fk < lo0[None] - prm['taper']) | (fk > hi0[None] + prm['taper'])
    far_max = np.where(far_mask, mean, -np.inf).max(axis=0)
    q = far_max / np.maximum(near_mean, 1e-4 * white)
    e = (far_max - near_mean) / white
    cand = ok & (q >= prm['q0']) & (e >= prm['e0'])

    # 3. Sources and the core.
    src = (mx >= prm['src'] * white).any(axis=0)
    touch = ndi.binary_dilation(src, structure=np.ones((3, 3)), iterations=1)
    lab, n = ndi.label(cand, structure=np.ones((3, 3)))
    keep_ids = np.unique(lab[touch & (lab > 0)])
    core = np.isin(lab, keep_ids) & (lab > 0)
    # The extent: `grow` cells around the false-light core (0: near glints only), or every cell the preview's
    # depth gives an interval (grow < 0: everywhere except fused cells, which step 5 keeps as today).
    if prm['grow'] < 0:
        core = ok.copy()
    elif prm['grow'] > 0:
        core = ndi.binary_dilation(core, structure=np.ones((3, 3)), iterations=int(prm['grow'])) & ok

    # 4. Fused cells: a glint in focus in the cell (a preview frame within fnear of its focus over white).
    focus_near = np.abs(fk - d[None]) <= prm['fnear']
    fused = (focus_near & (mx >= prm['fused'] * white)).any(axis=0) & (c > 0)
    if prm['fgrow'] > 0:
        fused = ndi.binary_dilation(fused, structure=np.ones((3, 3)), iterations=int(prm['fgrow']))

    # 5. The seam: a linear profile over `feather` cells, away from the core and towards fused cells.
    K = max(int(prm['feather']), 1)
    dist_fused = ndi.distance_transform_edt(~fused)
    KF = max(int(prm['ffeather']), 0)

    def prof(cr, keep_fused=True):
        mm = np.clip(1.0 - ndi.distance_transform_edt(~cr) / (K + 1), 0, 1)
        if keep_fused:
            mm = np.minimum(mm, np.clip(dist_fused / (KF + 1), 0, 1))
        return np.where(ok, mm, 0.0)

    m = prof(core)
    # Per-level extents (round 3, the root's level arms): split=1 windows levels >= csplit everywhere the preview's
    # depth gives an interval (fused cells as today), the fine levels inside the tight mask; split=2 grows the core
    # of each level >= csplit by that level's reconstruction reach, 2^(k+1) - 2 level-0 px (the expand's taps reach
    # one sample of the level above at each of k steps), in 16 px cells rounded up. The published mask (`m`: the
    # white's logs, S2) stays the tight one.
    m_levels = []
    for k in range(int(prm['levels'])):
        if prm['split'] == 1 and k >= prm['csplit']:
            # fusedmax=K: the fused-cell rule only at levels under K (default: every level)
            m_levels.append(prof(ok.copy(), keep_fused=k < prm['fusedmax']))
        elif prm['split'] == 2 and k >= prm['csplit']:
            g = int(np.ceil((2 ** (k + 1) - 2) / 16.0))
            m_levels.append(prof(ndi.binary_dilation(core, structure=np.ones((3, 3)), iterations=g) & ok,
                                  keep_fused=k < prm['fusedmax']))
        elif prm['split'] and prm['fineopen'] and k < prm['csplit']:
            m_levels.append(np.zeros_like(m))  # fineopen=1: no window at the fine levels at all (as today)
        else:
            m_levels.append(m)

    # The intervals the window applies (round 3): the mask above is always the preview's; the intervals may come
    # from the full first pass's depth map (`depth=<render dir>`, the prototype's source: a second fold pass), or
    # from the preview with the cells it leaves without a peak inside the mask given the depth of the nearest cell
    # with one within `nbfill` cells (depth carried in from the neighbouring structure).
    if prm['depth']:
        t = tifffile.TiffFile(pathlib.Path(prm['depth']) / 'result.depth.tif')
        fd, fc = t.pages[0].asarray().astype(np.float64), t.pages[1].asarray().astype(np.float64)
        assert fd.shape == (ch, cw), fd.shape
        _, levels = intervals(fd, fc, nf, prm)
        levels = apply_inherit(levels, prm)
    elif prm['nbfill'] > 0:
        known = c >= prm['cmin']
        dist, (iy, ix) = ndi.distance_transform_edt(~known, return_indices=True)
        take = ~known & (dist <= prm['nbfill']) & (m > 0)
        d2 = np.where(take, d[iy, ix], d)
        c2 = np.where(take, prm['cmin'], c)
        _, levels = intervals(d2, c2, nf, prm)
        levels = apply_inherit(levels, prm)
        print('nbfill: %d mask cells given a neighbour depth (%.4f of the mask)' % (take.sum(), take.sum() / max((m > 0).sum(), 1)))
    wide = (1.0 - m) * nf
    if prm['fill'] > 0:
        # Inside the mask, a level the preview's depth leaves open takes the cell's test interval (its finest
        # level with one): a defocused disc's edges carry mid frequencies, which open fine levels let through.
        filled = []
        for lk, hk in levels:
            gap = (lk < OPEN_LO / 2) & (m > 0) & ok  # fill: the tight mask only
            filled.append((np.where(gap, lo0, lk), np.where(gap, hi0, hk)))
        levels = filled
    out_levels = []
    for k, (lk, hk) in enumerate(levels):
        mk = m_levels[min(k, len(m_levels) - 1)]
        windowed = (lk > OPEN_LO / 2) & (mk > 0)
        wk = (1.0 - mk) * nf
        pk = prm['pad'] if (prm['split'] and k >= prm['csplit']) else 0.0  # pad=F: F frames more each side
        nlo = np.where(windowed, lk - wk - pk, OPEN_LO)
        nhi = np.where(windowed, hk + wk + pk, OPEN_HI)
        out_levels.append((nlo.astype(np.float32), nhi.astype(np.float32)))

    out.mkdir(parents=True, exist_ok=True)
    with open(out / 'window.bin', 'wb') as f:
        for lk, hk in out_levels:
            f.write(lk.astype('<f4').tobytes())
            f.write(hk.astype('<f4').tobytes())
    mbytes = m.astype('<f4').tobytes()
    (out / 'mask.bin').write_bytes(mbytes)
    mhash = hashlib.sha256(mbytes).hexdigest()
    doc = {'schema': 'qf-depthwin-window-v1', 'cells': [cw, ch], 'cell_plane_px': 8,
           'analysis_origin_plane_px': side['analysis_origin_plane_px'],
           'analysis_size_plane_px': side['analysis_size_plane_px'], 'frames': side['frames'],
           'levels': len(out_levels), 'taper': prm['taper'], 'glint': bool(prm['glint']), 'data': 'window.bin',
           'mask': 'mask.bin', 'mask_sha256': mhash, 'made_from': {'preview': str(dump), 'header': str(header)},
           'params': prm}
    (out / 'window.json').write_text(json.dumps(doc, indent=1))
    np.savez_compressed(out / 'mask.npz', core=core, src=src, fused=fused, m=m.astype(np.float32),
                        q=q.astype(np.float32), e=e.astype(np.float32), ok=ok)
    acts = m > 0
    lines = ['preview %s: %d frames recorded of %d (%s), cells %d x %d' % (
                 dump, len(kept), nf, ' '.join('%d' % k for k in kept), cw, ch),
             'params %s' % prm,
             'windowed by the preview depth: %.4f of cells at level 0, %.4f at some level' % (ok0.mean(), ok.mean()),
             'false-light candidates %.4f; sources %.4f; core %.4f (%d of %d components touch a source); '
             'fused cells %.4f' % (cand.mean(), src.mean(), core.mean(), len(keep_ids), n, fused.mean()),
             'mask: m > 0 on %.4f of cells, m = 1 on %.4f; mask.bin sha256 %s' % (acts.mean(), (m >= 1).mean(), mhash)]
    if len(keep_ids):
        sizes = ndi.sum(core, lab, index=keep_ids)
        r = np.sqrt(sizes / np.pi) * 16
        lines.append('core components: %d; equivalent radius (master px) p50 %.0f p90 %.0f max %.0f' % (
            len(keep_ids), np.median(r), np.percentile(r, 90), r.max()))
    (out / 'mask-stats.txt').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
