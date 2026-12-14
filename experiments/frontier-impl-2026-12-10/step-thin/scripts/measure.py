"""Lane step-thin: detail, noise and display differences of each arm against the whole stack, per ROI tile.

  python -I measure.py select <prefix> <W-nr tag> <null a tag> <null b tag> <W-r tag>
  python -I measure.py pair <prefix> <ref tag> <tag> [<tag> ...]
  python -I measure.py summary <prefix>

select: tile classes from the null pair (two disjoint arms at one thinning, restoration off), chosen before any ratio:
  per tile and band, cn = C(a, b) / N(a, b), with N = |Fa - Fb|^2 / 2 (what the two arms do not share; depth
  sampling differences count as noise here, so cn is a lower bound); level = the whole stack's green tile mean.
  subject: level over 0.05 of the 99th-percentile tile level; textured: subject and cn_B2 > 10; low: subject and
  cn_B2 < 1 and cn_B3 < 1. The tile's focus (lens units) from the whole stack's depth map (median of its cells).
pair: X against the reference R on R's tile grid (placement fitted per pair, tiles.py):
  transfer T_b = Re sum C(R, X) / sum P(R) (green and RGB sum): 1 when X reproduces R's content in band b; a blur
  or a gap lowers it; noise X does not share with R does not raise it.
  own power P(X) / P(R) per band (noise where the tile holds no signal);
  display difference: both tiles through one display transform (the stack's gain g from select, sRGB curve,
  8 bit), RMS of X - R over the tile and its largest 32 px block RMS.
Writes results/<prefix>/pair-<ref>-<tag>.json.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tiles as TL

SCR = pathlib.Path('C:/strehl-scratch/impl/step-thin')
OUT = SCR / 'out'
RES = SCR / 'results'


def load(tag, i):
    return np.load(OUT / tag / ('roi%d.npy' % i)).astype(np.float32)


def rois(tag):
    return json.loads((OUT / tag / 'extract.json').read_text())['rois']


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def geom(R, X):
    """Affine placement of X on R over textured-looking tiles (green std)."""
    pts, sh = [], []
    for y, x in TL.grid(*R.shape[:2]):
        a = R[y:y + TL.T, x:x + TL.T, 1].astype(np.float64)
        b = X[y:y + TL.T, x:x + TL.T, 1].astype(np.float64)
        if a.std() < 1e-4 or b.std() < 1e-4:
            continue
        sy, sx, pk = TL.phase_shift(a, b)
        if pk > 0.05 and abs(sy) < 24 and abs(sx) < 24:
            pts.append((y + TL.T / 2, x + TL.T / 2))
            sh.append((sy, sx))
    return TL.fit_affine(pts, sh)


def depth_focus(prefix, wtag, i, y, x):
    d = OUT / wtag
    if not hasattr(depth_focus, 'cache'):
        depth_focus.cache = {}
    if wtag not in depth_focus.cache:
        dm = tifffile.TiffFile(str(d / 'result.depth.tif')).pages[0].asarray().astype(np.float64)
        meta = json.loads((d / 'result.depth.json').read_text())
        depth_focus.cache[wtag] = (dm, meta)
    dm, meta = depth_focus.cache[wtag]
    cell = meta['cell_plane_px'] * 2  # master px per cell (master = 2 x plane px)
    y0, x0 = rois(wtag)[i][:2]
    c = dm[(y0 + y) // cell:(y0 + y + TL.T) // cell, (x0 + x) // cell:(x0 + x + TL.T) // cell]
    c = c[np.isfinite(c) & (c >= 0)]
    return float(np.median(c)) if c.size else None


def select(prefix, wnr, a_tag, b_tag, wr):
    out = dict(meta=dict(chosen_on=[a_tag, b_tag], ref=wnr), rois={})
    for i in range(len(rois(wnr))):
        W = load(wnr, i)
        A, B = load(a_tag, i), load(b_tag, i)
        ga, gb = geom(W, A), geom(W, B)
        rows = []
        for y, x in TL.grid(*W.shape[:2]):
            Fa, Fb = TL.cut(A, ga, y, x), TL.cut(B, gb, y, x)
            if Fa is None or Fb is None:
                continue
            N = TL.bandsum(0.5 * np.abs(Fa - Fb) ** 2)
            C = TL.bandsum((Fa * np.conj(Fb)).real)
            lv = W[y:y + TL.T, x:x + TL.T].mean((0, 1)).astype(float)
            cn = {k: float(C[k][1] / max(N[k][1], 1e-30)) for k in C}
            rows.append(dict(y=y, x=x, level=lv.tolist(), cn=cn, idx=depth_focus(prefix, wr, i, y, x)))
        tg = targets_of(prefix, wr)
        for r in rows:
            r['focus'] = None if r['idx'] is None else float(np.interp(r['idx'], np.arange(len(tg)), tg))
        top = np.percentile([r['level'][1] for r in rows], 99)
        for r in rows:
            r['subject'] = bool(r['level'][1] > 0.05 * top)
            r['textured'] = bool(r['subject'] and r['cn']['B2'] > 10)
            r['low'] = bool(r['subject'] and r['cn']['B2'] < 1 and r['cn']['B3'] < 1)
        out['rois'][i] = dict(geom_a=ga, geom_b=gb, top=float(top), tiles=rows,
                              counts={k: int(sum(r[k] for r in rows)) for k in ('subject', 'textured', 'low')})
        print('roi', i, out['rois'][i]['counts'], 'tiles', len(rows), 'geom a', ga['rms'], ga['used'], 'b', gb['rms'],
              flush=True)
    # one display transform for the stack: the whole stack's (as installed) subject p99.5 luminance to 0.9
    lum = []
    for i in range(len(rois(wr))):
        R = load(wr, i)
        lum.append(np.percentile(R @ np.array([0.2126, 0.7152, 0.0722], np.float32), 99.5))
    out['meta']['gain'] = float(0.9 / max(lum))
    RES.joinpath(prefix).mkdir(parents=True, exist_ok=True)
    (RES / prefix / 'select.json').write_text(json.dumps(out) + '\n')
    print('gain', out['meta']['gain'])


def pair(prefix, ref, tags):
    sel = json.loads((RES / prefix / 'select.json').read_text())
    g = sel['meta']['gain']
    for tag in tags:
        res = dict(ref=ref, tag=tag, rois={})
        for i in range(len(rois(ref))):
            R, X = load(ref, i), load(tag, i)
            gm = geom(R, X)
            rows = []
            for t in sel['rois'][str(i)]['tiles']:
                y, x = t['y'], t['x']
                FX = TL.cut(X, gm, y, x)
                if FX is None:
                    continue
                FR = TL.spec(R[y:y + TL.T, x:x + TL.T])
                C = TL.bandsum((FR * np.conj(FX)).real)
                PR = TL.bandsum(np.abs(FR) ** 2)
                PX = TL.bandsum(np.abs(FX) ** 2)
                row = dict(y=y, x=x)
                for k in TL.BANDS:
                    row['T' + k] = float(C[k][1] / PR[k][1])
                    row['Ts' + k] = float(C[k].sum() / PR[k].sum())
                    row['P' + k] = float(PX[k][1] / PR[k][1])
                # display difference, whole-pixel placement (the fraction is under 0.5 px)
                sy, sx = TL.shift_at(gm, y + TL.T / 2, x + TL.T / 2)
                iy, ix = int(round(sy)), int(round(sx))
                a = srgb(g * R[y:y + TL.T, x:x + TL.T]) * 255
                b = srgb(g * X[y + iy:y + iy + TL.T, x + ix:x + ix + TL.T]) * 255
                dd = (b - a)
                row['rms'] = float(np.sqrt(np.mean(dd ** 2)))
                blk = np.sqrt((dd ** 2).reshape(8, 32, 8, 32, 3).mean((1, 3, 4)))
                row['blk'] = float(blk.max())
                rows.append(row)
            res['rois'][i] = dict(geom=gm, tiles=rows)
        (RES / prefix / ('pair-%s-%s.json' % (ref, tag))).write_text(json.dumps(res) + '\n')
        summarize(prefix, ref, tag, sel, res)


def window(prefix, tag):
    """(lo, hi) focus units of the tiles a windowed arm can be read on: its plane span less 40 units at each end
    (two coherent widths); None for an arm over the whole capture."""
    cap = pathlib.Path((RES / prefix / 'capture.txt').read_text().strip())
    fp = json.loads((cap / 'manifest.json').read_text(encoding='utf-8'))['focus_positions']
    lo, hi = None, None
    for t in (tag,):
        arm = t.rsplit('-', 1)[0]
        p = SCR / 'logs' / ('selection-%s.json' % arm)
        if p.exists():
            tg = json.loads(p.read_text())['targets']
            if tg[0] > fp[0] + 30 or tg[-1] < fp[-1] - 30:
                lo, hi = tg[0] + 40, tg[-1] - 40
    return (lo, hi, fp) if lo is not None else (None, None, fp)


def targets_of(prefix, wtag):
    """The focus positions of a render's planes: its arm's selection, else the capture's own."""
    p = SCR / 'logs' / ('selection-%s.json' % wtag.rsplit('-', 1)[0])
    if p.exists():
        return json.loads(p.read_text())['targets']
    cap = pathlib.Path((RES / prefix / 'capture.txt').read_text().strip())
    return json.loads((cap / 'manifest.json').read_text(encoding='utf-8'))['focus_positions']


def in_window(prefix, tags, t):
    for tag in tags:
        lo, hi, fp = window(prefix, tag)
        if lo is None:
            continue
        if t.get('focus') is None:
            return False
        f = t['focus']
        if not lo <= f <= hi:
            return False
    return True


def summarize(prefix, ref, tag, sel, res):
    line = ['%-10s vs %-8s' % (tag, ref)]
    for i, rr in res['rois'].items():
        cls = {(t['y'], t['x']): t for t in sel['rois'][str(i)]['tiles']}
        rr = dict(rr, tiles=[r for r in rr['tiles'] if in_window(prefix, (ref, tag), cls[(r['y'], r['x'])])])
        if not rr['tiles']:
            line.append('roi%s: no tile inside the window' % i)
            continue
        tx = [r for r in rr['tiles'] if cls[(r['y'], r['x'])]['textured']]
        lo = [r for r in rr['tiles'] if cls[(r['y'], r['x'])]['low']]
        s = 'roi%s tex %d: ' % (i, len(tx))
        for k in ('B1', 'B2', 'B3'):
            v = np.array([r['T' + k] for r in tx])
            s += '%s %.3f [p10 %.3f] ' % (k, np.median(v), np.percentile(v, 10)) if len(v) else ''
        if lo:
            s += '| low %d own P B2 %.2f B3 %.2f ' % (len(lo), np.median([r['PB2'] for r in lo]),
                                                       np.median([r['PB3'] for r in lo]))
        # the least structured subject tiles (bottom fifth of cn_B3): own power, mostly noise there
        sub = [r for r in rr['tiles'] if cls[(r['y'], r['x'])]['subject']]
        if len(sub) >= 5:
            q = np.percentile([cls[(r['y'], r['x'])]['cn']['B3'] for r in sub], 20)
            lq = [r for r in sub if cls[(r['y'], r['x'])]['cn']['B3'] <= q]
            s += '| quiet %d own P B3 %.2f ' % (len(lq), np.median([r['PB3'] for r in lq]))
        gr = [r for r in rr['tiles'] if not cls[(r['y'], r['x'])]['subject']]
        if gr:
            s += '| ground %d own P B3 %.2f ' % (len(gr), np.median([r['PB3'] for r in gr]))
        s += '| disp rms %.2f blk max %.1f p90 %.1f' % (np.median([r['rms'] for r in rr['tiles']]),
                                                        max(r['blk'] for r in rr['tiles']),
                                                        np.percentile([r['blk'] for r in rr['tiles']], 90))
        s += ' (geom rms %.2f)' % rr['geom']['rms']
        line.append(s)
    print('\n    '.join(line), flush=True)
    with open(RES / prefix / 'pairs.log', 'a', encoding='utf-8') as f:
        f.write('\n    '.join(line) + '\n')


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'select':
        select(*sys.argv[2:7])
    elif c == 'pair':
        pair(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif c == 'resum':
        prefix = sys.argv[2]
        sel = json.loads((RES / prefix / 'select.json').read_text())
        for f in sorted((RES / prefix).glob('pair-*.json')):
            r = json.loads(f.read_text())
            summarize(prefix, r['ref'], r['tag'], sel, r)
    else:
        raise SystemExit(__doc__)
