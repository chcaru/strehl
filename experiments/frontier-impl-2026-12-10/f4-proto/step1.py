"""Lane f4-proto, step 1: count where today's master loses a near hair that crosses detail behind it, with
the counter's controls.

  python step1.py <tag> <name> [<name> ...]

Per crop (hairs.py for the definitions: hair pixels, crossings, LOST pixels, BREAKS):
- the count on today's master;
- PLANTED BREAK (must be found): at up to 8 crossings with no break, in a copy of the master, the crossing
  skeleton pixels within 8 px of the crossing's middle (dilated 2 px) are replaced by the back plane's
  colour-fitted content (what the fold shows when it follows the back). Skipped where the front and back
  planes' bands correlate by 0.3 or more there (the same structure sharp in both: a plant of the back cannot
  break it). The counter must mark at least 5 LOST pixels within 1 px of the plant. Reported: found / planted.
- PLANTED WHOLE (must not be found): at every break, in a copy of the master, the break's pixels (dilated
  2 px) are replaced by the front plane's content scaled by s_ref about the local mean (the hair as today's
  master draws a hair it follows); fewer than 5 of the break's LOST pixels may stay LOST. It uses the planes the counter reads, so it tests the
  counter's arithmetic, not the planes.
s_ref is held at today's value in both plants.
Writes C:/strehl-scratch/impl/f4-proto/step1/<tag>-<name>.json and -maps.npz.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import f4lib as L  # noqa: E402
import hairs as Hh  # noqa: E402

tag = sys.argv[1]
od = L.ROOT / 'step1'
od.mkdir(parents=True, exist_ok=True)
D2 = np.ones((5, 5), bool)


def recount(a, sk, master_rgb, s_ref):
    ml = (master_rgb @ L.LUMA).astype(np.float32)
    mb = L.band(ml)
    cf, slope = L.local_corr(mb, L.gather(a['tl']['bp'], a['kr']))
    cb, _ = L.local_corr(mb, L.gather(a['tl']['bp'], a['jb']))
    return Hh.breaks(a, sk, cf, cb, slope, s_ref)


def run(d, a):
    sk = Hh.skeleton(a['hair'])
    c = Hh.breaks(a, sk)
    s_ref = c['s_ref']
    agree, _ = L.local_corr(L.gather(a['tl']['bp'], a['kr']), L.gather(a['tl']['bp'], a['jb']))
    X = sk & a['crosses']
    st = np.ones((3, 3), bool)
    xl, nx = ndi.label(ndi.binary_dilation(X, st) & ndi.binary_dilation(sk, st), st)
    yy, xx = np.mgrid[:X.shape[0], :X.shape[1]]
    found = planted = skipped = 0
    back = L.gather(d['P'], a['jb'])
    for i in range(1, nx + 1):
        m = (xl == i) & X
        if m.sum() < 5 or (m & c['lost']).any():
            continue
        ys, xs = np.nonzero(m)
        k = len(ys) // 2
        near = m & (np.hypot(xx - xs[k], yy - ys[k]) <= 8)
        if np.median(agree[near]) >= 0.3:
            skipped += 1
            continue
        if planted >= 8:
            break
        planted += 1
        reg = ndi.binary_dilation(near, D2)
        m2 = d['master'].copy()
        m2[reg] = back[reg]
        c2 = recount(a, sk, m2, s_ref)
        found += int((c2['lost'] & ndi.binary_dilation(near, np.ones((3, 3), bool))).sum() >= 5)
    still = 0
    front = L.gather(d['P'], a['kr'])
    loc = np.stack([L.g2(front[..., j], 3.0) for j in range(3)], axis=-1)
    for b in c['records']:
        core = c['lost'] & (np.hypot(xx - b['cx'], yy - b['cy']) <= 4 + b['px'])
        reg = ndi.binary_dilation(core, D2)
        m2 = d['master'].copy()
        m2[reg] = (loc + s_ref * (front - loc))[reg]
        c2 = recount(a, sk, m2, s_ref)
        still += int((c2['lost'] & core).sum() >= 5)
    c['planted_break'] = [found, planted, skipped]
    c['planted_whole'] = [still, len(c['records'])]
    return c, sk


if __name__ == '__main__':
    for name in sys.argv[2:]:
        d = L.load(tag, name)
        a = Hh.analyse(d)
        c, sk = run(d, a)
        line = ('%s %s | crossings %d, breaks %d | crossing px whole %.0f %% lost %.0f %% | s_ref %.2f | planted break '
                'found %d / %d (skipped %d) | planted whole still flagged %d / %d' % (
                    tag, name, c['crossings'], c['breaks'], 100 * c['crossing_F_px'] / max(c['crossing_px'], 1),
                    100 * c['lost_px'] / max(c['crossing_px'], 1), c['s_ref'], *c['planted_break'],
                    *c['planted_whole']))
        print(line, flush=True)
        lost = c.pop('lost')
        c['line'] = line
        (od / ('%s-%s.json' % (tag, name))).write_text(json.dumps(c, indent=1) + '\n')
        np.savez(od / ('%s-%s-maps.npz' % (tag, name)), kr=a['kr'], jb=a['jb'], hair=a['hair'], crosses=a['crosses'],
                 cf=a['cf'], cb=a['cb'], slope=a['slope'], sk=sk, lost=lost)
