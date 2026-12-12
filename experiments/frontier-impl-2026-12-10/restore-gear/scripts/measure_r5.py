"""Lane restore-gear, round 5, item 5: the candidate on B5, B6, B7 and B2 under both gates, on each plausible store.

  python measure_r5.py > results/round5/evidence.txt      (also evidence.json)

Per arm, against the same capture's unrestored render under the same gate (o-<s>-C under windows-first; r-b7-A,
r-b2-A today, which today does not restore): whether it restored and on what (the log), the designed green noise
rise (the log), R3's ring reading (the annulus 3-8 px outside glint cores darkened below half the unrestored), the
amplitude ratio on textured, smooth and ground tiles per ring (measure5.same), the ground's level and banding
(measure5.ground). Today's own ring for B5 (r-b5-A against r-b5-Aoff) is the bound.

The worst places the review named (`reviews/restore-gear/results/pass2/worst.txt`): B5's lamellae at origin
(y 5936, x 5463) and B7's head edge at (y 4691, x 8210), 400 px windows. There, the review's rim measure
(findplace.py): pixels 1-6 px outside the unrestored render's subject mask darkened by more than 5 % of the local
subject level, counted, and the 1st percentile of the change over the local level.
"""
import importlib.util
import json
import pathlib
import re

import numpy as np
from scipy.ndimage import binary_dilation, binary_erosion, uniform_filter

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE.parents[0] / 'results' / 'round5'
OUT = pathlib.Path('C:/strehl-scratch/impl/restore-gear/out')


def load(name, file):
    s = importlib.util.spec_from_file_location(name, HERE / file)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


r3 = load('r3', 'r3_settle.py')
m5 = load('m5', 'measure5.py')


def log_facts(tag):
    t = (OUT / tag / 'log.txt').read_text(encoding='utf-8', errors='replace')
    rise = re.search(r'G: noise power in 0.30-0.50 cycles/px x([0-9.]+) designed', t)
    cut = re.search(r'cutoffs R/G/B ([0-9.]+)/([0-9.]+)/([0-9.]+): (\S+ \S+ \S+ \S+)', t)
    ev = re.search(r'event=optical-restore (.*)', t)
    chk = re.search(r'cutoff check    : (.*)', t)
    off = re.search(r'NOT APPLIED -- (.*)', t)
    return dict(rise=float(rise.group(1)) if rise else None, green=float(cut.group(2)) if cut else None,
                event=ev.group(1).strip() if ev else None, check=chk.group(1)[:300] if chk else None,
                not_applied=off.group(1)[:300] if off else None)


def rim(base, arm, y0, x0, px=400, pad=40):
    def win(tag):
        m = r3.tifffile.memmap(str(OUT / tag / 'master.tiff'))
        return np.asarray(m[y0 - pad:y0 + px + pad, x0 - pad:x0 + px + pad, :3], np.float32).mean(2)
    U = win(base)
    X = win(arm)
    full = r3.green(base)
    top = np.percentile(full[::4, ::4], 99)
    del full
    s = U > m5.M.GROUND_FRAC * top
    s = binary_erosion(binary_dilation(s, iterations=4), iterations=4)
    band = binary_dilation(s, iterations=6) & ~binary_dilation(s, iterations=1)
    lvl = uniform_filter(np.where(s, U, 0).astype(np.float32), 15) / np.maximum(
        uniform_filter(s.astype(np.float32), 15), 1e-6)
    d = (X - U) / np.maximum(lvl, 1e-6)
    inner = np.zeros_like(band)
    inner[pad:pad + px, pad:pad + px] = True
    b = band & inner
    return dict(darkened=int((d[b] < -0.05).sum()), p1=float(np.percentile(d[b], 1)) if b.any() else None,
                band_px=int(b.sum()))


def main():
    res = {}
    arms = []
    for st in ('P', 'G'):
        for s in ('b5', 'b6', 'b7', 'b2'):
            arms.append(('s%s-%s-C' % (st, s), 'o-%s-C' % s, st, s, 'windows-first'))
        for s in ('b7', 'b2'):
            arms.append(('s%s-%s-A' % (st, s), 'r-%s-A' % s, st, s, 'today'))
    print('| Arm | Store | Gate | Restored on (green) | Designed rise | Ring | Textured rings 1-4 | Smooth r3 | Ground r3 | Check |')
    print('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
    rings = {}
    for arm, ref, st, s, gate in arms:
        f = log_facts(arm)
        u = r3.green(ref)
        body = r3.body_level(u)
        ring = r3.ring_reading(u, r3.green(arm), body)
        del u, body
        same_p = RES / ('same-%s.json' % arm)
        m5.same(str(same_p), ref, [arm])
        sm = json.loads(same_p.read_text())[arm]
        gr_p = RES / ('ground-%s.json' % arm)
        m5.ground(str(gr_p), ref, [arm])
        res[arm] = dict(store=st, gate=gate, ref=ref, log=f, ring=ring, same=sm,
                        ground=json.loads(gr_p.read_text()))
        tex = ' / '.join('%.3f' % sm['textured'][k][0] for k in range(4))
        print('| %s | %s | %s | %s | %s | %.2f %% | %s | %.3f | %.3f | %s |' % (
            arm, st, gate, '%.3f' % f['green'] if f['green'] else ('not restored' if f['not_applied'] else '-'),
            'x%.2f' % f['rise'] if f['rise'] else '-', 100 * ring['darkened_half'], tex,
            sm['smooth'][2][0], sm['ground'][2][0],
            (f['event'] or '').split('check=')[-1] if f['event'] and 'check=' in f['event'] else '-'))
    # Today's bound on B5.
    u = r3.green('r-b5-Aoff')
    body = r3.body_level(u)
    res['today-b5'] = r3.ring_reading(u, r3.green('r-b5-A'), body)
    print('today B5 (r-b5-A over r-b5-Aoff): ring %.2f %%' % (100 * res['today-b5']['darkened_half']))
    del u, body
    # The worst places.
    places = {'b5 lamellae': (5936, 5463, [('today', 'r-b5-Aoff', 'r-b5-A'), ('candidate P', 'o-b5-C', 'sP-b5-C'),
                                           ('candidate G', 'o-b5-C', 'sG-b5-C')]),
              'b7 head edge': (4691, 8210, [('candidate P, windows-first', 'o-b7-C', 'sP-b7-C'),
                                            ('candidate G, windows-first', 'o-b7-C', 'sG-b7-C'),
                                            ('candidate P, today gate', 'r-b7-A', 'sP-b7-A')])}
    res['rims'] = {}
    for name, (y0, x0, pairs) in places.items():
        for lab, base, arm in pairs:
            r = rim(base, arm, y0, x0)
            res['rims']['%s / %s' % (name, lab)] = r
            print('rim at %s (y %d x %d), %s (%s over %s): %d darkened band pixels of %d, 1st percentile %.3f' % (
                name, y0, x0, lab, arm, base, r['darkened'], r['band_px'], r['p1'] if r['p1'] is not None else float('nan')))
    (RES / 'evidence.json').write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main()
