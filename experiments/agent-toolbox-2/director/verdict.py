"""What a handful of single frames says about the staging before the long capture, against what the long capture says.

    python -B verdict.py RAWS_DIR OUT_DIR

RAWS_DIR holds the .npz files of cells.py. The outline is found from fine detail over the noise (the best frame at each
cell) and closed; the long capture's outline is found the same way from all its planes and stands as the truth here, as
does the light of its sharp cells. A cell is 16 px. The program prints one line a set and writes verdict.json.
"""
import json
import pathlib
import sys
import time

import numpy as np
from scipy import ndimage as nd

CELL = 16


def outline(det):
    """Mask from the best detail over the frames. The threshold is set from the ground's own noise in the same picture."""
    top = nd.median_filter(det, 3)
    lo = np.log(np.maximum(top, 1e-3))
    h, e = np.histogram(lo, 120)
    h = nd.gaussian_filter1d(np.pad(h.astype(float), 1), 2)      # padded, so that a peak in the first bin counts
    # the ground is the lowest peak of the histogram that holds at least a fifth of the highest peak
    peaks = [i for i in range(1, 121) if h[i] >= h[i - 1] and h[i] > h[i + 1] and h[i] > h.max() / 5]
    k = peaks[0] if peaks else int(h.argmax())
    m0 = e[k - 1]
    below = lo[lo < m0]
    sd = max(float(np.sqrt(np.mean((below - m0) ** 2))), .02)
    m = lo > m0 + max(5 * sd, .22)
    m = nd.binary_closing(np.pad(m, 8, 'edge'), nd.generate_binary_structure(2, 2), 4)[8:-8, 8:-8]
    m = nd.binary_opening(m, nd.generate_binary_structure(2, 2), 1)
    # holes: ground that cannot reach the frame's edge
    lab, n = nd.label(~m)
    size = np.bincount(lab.ravel())
    rim = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    for i in range(1, n + 1):
        if i not in rim or size[i] < 150:
            m |= lab == i
    lab, n = nd.label(m, np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    size[0] = 0
    return np.isin(lab, np.nonzero(size > 400)[0]), float(np.exp(m0))


def cuts(m, focus=None):
    """Runs of the subject on each side of the frame: [(side, first px, last px)], by the sensor's own sides."""
    out = []
    for name, line in (('top', m[:3].any(0)), ('bottom', m[-3:].any(0)), ('left', m[:, :3].any(1)), ('right', m[:, -3:].any(1))):
        lab, n = nd.label(nd.binary_closing(np.pad(line, 6), np.ones(7))[6:-6])
        for i in range(1, n + 1):
            w = np.nonzero(lab == i)[0]
            if len(w) >= 4:
                out.append({'side': name, 'from': int(w[0]) * CELL, 'to': int(w[-1] + 1) * CELL,
                            'share_of_side': round(len(w) / len(line), 3)})
    return out


def depth(cells, focus, m):
    """Focus of the best detail over tiles of 8 cells, where a tile has detail. (map, 2nd and 98th percentile)"""
    n = 8
    d = cells[:, 3]
    h, w = d.shape[1] // n, d.shape[2] // n
    t = np.percentile(d[:, :h * n, :w * n].reshape(len(d), h, n, w, n).transpose(0, 1, 3, 2, 4).reshape(len(d), h, w, -1), 80, axis=3)
    inside = m[:h * n, :w * n].reshape(h, n, w, n).mean((1, 3)) > .6
    ok = inside & (t.max(0) > 1.3 * np.median(t, 0)) & (t.max(0) > 1)
    at = np.array(focus, float)[t.argmax(0)]
    if ok.sum() < 10:
        return at, ok, None
    lo, hi = np.percentile(at[ok], (2, 98))
    return at, ok, (float(lo), float(hi))


def load(p, long_only=True):
    z = np.load(p)
    s, f, c = z['seconds'], z['focus'], z['cells']
    keep = s >= s.max() * .5 if long_only else np.ones(len(s), bool)
    order = np.argsort(f[keep], kind='stable')
    return f[keep][order], s[keep][order], c[keep][order]


def spread(focus, n):
    """n frames spread evenly in focus."""
    want = np.linspace(focus.min(), focus.max(), n)
    return sorted({int(np.abs(focus - x).argmin()) for x in want})


def iou(a, b):
    return float((a & b).sum() / (a | b).sum())


def tell(name, focus, secs, cells, truth):
    t = time.perf_counter()
    m, floor = outline(cells[:, 3].max(0))
    took = time.perf_counter() - t
    _, ok, rng = depth(cells, focus, m)
    k = cuts(m)
    r = {'set': name, 'frames': len(focus), 'share': round(float(m.mean()), 3), 'cuts': k, 'depth': rng, 'verdict_s': round(took, 2)}
    if truth is not None:
        tm = truth['mask']
        r['iou'] = round(iou(m, tm), 3)
        r['missed_of_truth'] = round(float((tm & ~m).sum() / tm.sum()), 3)
        r['cuts_found'] = [sum(any(c['side'] == q['side'] and c['from'] < q['to'] and q['from'] < c['to'] for c in k) for q in truth['cuts']),
                           len(truth['cuts'])]
        r['false_cuts'] = sum(not any(c['side'] == q['side'] and c['from'] < q['to'] and q['from'] < c['to'] for q in truth['cuts']) for c in k)
    return r, m


def main(raws, out):
    raws, out = pathlib.Path(raws), pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    res = []
    for tag, survey, full, extra in (('second beetle', 'survey', 'passA', ['look3', 'coarse', 'fine', 'look1']), ('first beetle', 'jsurvey', 'jpass1', [])):
        f, s, c = load(raws / (full + '.npz'))
        m, _ = outline(c[:, 3].max(0))
        _, _, rng = depth(c, f, m)
        truth = {'mask': m, 'cuts': cuts(m), 'depth': rng}
        res.append({'subject': tag, 'set': 'long capture', 'frames': len(f), 'share': round(float(m.mean()), 3), 'cuts': truth['cuts'], 'depth': rng})
        np.save(out / (full + '-mask.npy'), m)
        f, s, c = load(raws / (survey + '.npz'))
        for n in (1, 2, 3, 5, 7, 9, 13, 17, 33, len(f)):
            i = spread(f, n) if n < len(f) else list(range(len(f)))
            if n == 1:
                i = [int(np.argmax([np.percentile(x, 95) for x in c[:, 3]]))]
            r, m = tell(survey, f[i], s[i], c[i], truth)
            res.append({'subject': tag, **r})
            np.save(out / ('%s-%d-mask.npy' % (survey, n)), m)
        for x in extra:
            f, s, c = load(raws / (x + '.npz'), long_only=False)
            if x.startswith('look'):
                for j in range(len(f)):
                    r, m = tell('%s, %.3g s, focus %d' % (x, s[j], f[j]), f[j:j + 1], s[j:j + 1], c[j:j + 1], truth)
                    res.append({'subject': tag, **r})
            else:
                r, m = tell(x, f, s, c, truth)
                res.append({'subject': tag, **r})
    for r in res:
        print(r['subject'], '|', r['set'], '| n', r['frames'], '| share', r['share'], '| iou', r.get('iou'), '| missed', r.get('missed_of_truth'),
              '| cuts', r.get('cuts_found'), 'false', r.get('false_cuts'), '| depth', r['depth'])
    (out / 'verdict.json').write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
