"""Score the engine's own row terms (STREHL_HIGHLIGHT_ROW_TERM_TRACE lines) at the glints.

  python engine-terms.py <render log> <glints.npz> ...

The engine measures each short member's row term by registering strips of rows (block luma, no
glint centroids); glints.py measured the same members' displacement at each glint independently.
Per member: the glints' displacement against (a) the engine's whole-frame fit alone (today's
placement), (b) the fit plus the engine's row term (`rows`), (c) the fit minus it (`negate`, the
placebo). Pooled rms per axis and the per-member mean squared improvement over (a), with a
bootstrap over members. Every glint is held out: the engine never saw the centroids.
"""
import json
import re
import sys

import numpy as np

rng = np.random.default_rng(5)
line_re = re.compile(r'^row term\s+: (\S+) fits (\[.*?\]\]) terms \[(.*)\]\s*$')
terms = {}
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    m = line_re.match(line.strip())
    if not m:
        continue
    name = m.group(1).replace('\\', '/').split('/')[-1].replace('.straw', '')
    fits = json.loads(m.group(2))
    ts = [None if t.strip() == 'none' else np.array(json.loads(t)) for t in m.group(3).split('; ')]
    terms[name] = (fits, ts)
print('row terms traced for', len(terms), 'groups')
pair_re = re.compile(r'^row term pair\s+: (\S+) against (\S+) shift (\[[^\]]*\]) term (.*)$')
pairs = {}
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    m = pair_re.match(line.strip())
    if not m:
        continue
    name = m.group(1).replace('\\', '/').split('/')[-1].replace('.straw', '')
    t = m.group(4).strip()
    pairs[name] = (np.array(json.loads(m.group(3)), float), None if t == 'none' else np.array(json.loads(t)))
print('ladder pair terms traced for', len(pairs), 'groups')


def at(knots, y, h):
    t = np.clip(y / h, 0, 1) * (len(knots) - 1)
    i = np.minimum(np.floor(t).astype(int), len(knots) - 2)
    f = t - i
    return knots[i] * (1 - f)[:, None] + knots[i + 1] * f[:, None]   # (n, 2) as (x, y)


report = {}
for path in sys.argv[2:]:
    z = np.load(path)
    by_tier = {}
    ladder = []
    for j in range(int(z['n'])):
        names = json.loads(str(z['%03d_names' % j]))
        partners = json.loads(str(z['%03d_partners' % j]))
        if names[0] in pairs and 'longer' in partners and pairs[names[0]][1] is not None:
            # The ladder's shorter rung against the longer rung's member 1, about the median
            # (the engine's whole shift is measured on a different footing): the term's sign is
            # read from the whole shift's, so the placebo is the other sign.
            b = partners.index('longer')
            shift, knots = pairs[names[0]]
            cen, ok, pcen, pok = z['%03d_cen' % j], z['%03d_ok' % j], z['%03d_pcen' % j], z['%03d_pok' % j]
            m = ok[0] & pok[b]
            if m.sum() >= 60:
                D = (pcen[b] - cen[0])[m]
                med = np.median(D, 0)
                keep = (np.abs(D - med) < 1.0).all(1)
                D, y = D[keep], z['%03d_iy' % j][m][keep].astype(float)
                r = at(knots, y, float(z['%03d_H' % j]))[:, ::-1]
                r = r - r.mean(0)
                ladder.append((D, r, shift[::-1], med))
    if ladder:
        # The term is the shorter rung's displacement measured against the longer rung's member 1
        # (measure_shift_rows: anchor = the longer, member = the shorter), as a member's is
        # against member 1; D here is longer minus shorter, so the term enters with sign -1.
        # Check: the engine's whole shift against the glints' median offset (dot < 0 agrees).
        sgn = -1.0
        dot = sum(float(np.dot(s, md)) for _, _, s, md in ladder)
        out = {'pairs': len(ladder), 'glints': int(sum(len(a) for a, _, _, _ in ladder)), 'shift_dot_median': round(dot, 3)}
        e = {lab: np.concatenate([(D - np.median(D, 0) - s * r) ** 2 for D, r, _, _ in ladder])
             for lab, s in (('median_alone', 0.0), ('median_plus_term', sgn), ('placebo_reversed', -sgn))}
        for lab, P in e.items():
            out[lab] = {'rms_y': round(float(np.sqrt(P[:, 0].mean())), 4), 'rms_x': round(float(np.sqrt(P[:, 1].mean())), 4)}
        g0 = np.array([((D - np.median(D, 0)) ** 2).sum(1).mean() for D, r, _, _ in ladder])
        g1 = np.array([((D - np.median(D, 0) - sgn * r) ** 2).sum(1).mean() for D, r, _, _ in ladder])
        out['better_pairs'] = int((g1 < g0).sum())
        key = '%s ladder pair' % path.split('g-')[-1].replace('.npz', '')
        report[key] = out
        print(key, json.dumps(out))
    for j in range(int(z['n'])):
        names = json.loads(str(z['%03d_names' % j]))
        if names[0] not in terms:
            continue
        fits, ts = terms[names[0]]
        H = float(z['%03d_H' % j])
        cen, ok, iy = z['%03d_cen' % j], z['%03d_ok' % j], z['%03d_iy' % j]
        tier = round(float(z['%03d_shutter' % j]), 5)
        for k in (1, 2, 3):
            m = ok[0] & ok[k]
            if m.sum() < 60:
                continue
            d = (cen[k] - cen[0])[m]                      # (y, x)
            whole = np.array(fits[k - 1], float)[::-1]    # (y, x)
            med = np.median(d - whole, 0)
            keep = (np.abs(d - whole - med) < 1.0).all(1)
            d, y = d[keep], iy[m][keep].astype(float)
            r = np.zeros((len(y), 2)) if ts[k - 1] is None else at(ts[k - 1], y, H)[:, ::-1]
            e0 = ((d - whole) ** 2)
            e1 = ((d - whole - r) ** 2)
            e2 = ((d - whole + r) ** 2)
            by_tier.setdefault(tier, []).append((e0, e1, e2, ts[k - 1] is not None))
    for tier, rows in sorted(by_tier.items()):
        g0 = np.array([a.sum(1).mean() for a, _, _, _ in rows])
        out = {'members': len(rows), 'with_term': int(sum(r[3] for r in rows)), 'glints': int(sum(len(r[0]) for r in rows))}
        for label, idx in (('fit_alone', 0), ('fit_plus_term', 1), ('placebo_reversed', 2)):
            P = np.concatenate([r[idx] for r in rows])
            g = np.array([r[idx].sum(1).mean() for r in rows])
            gain = g0 - g
            boot = [gain[rng.integers(0, len(gain), len(gain))].mean() for _ in range(2000)]
            out[label] = {'rms_y': round(float(np.sqrt(P[:, 0].mean())), 4), 'rms_x': round(float(np.sqrt(P[:, 1].mean())), 4),
                          'removed_px': round(float(np.sign(gain.mean()) * np.sqrt(abs(gain.mean()))), 4),
                          'gain_ci95_px2': [round(float(v), 5) for v in np.percentile(boot, [2.5, 97.5])],
                          'better_members': int((gain > 0).sum())}
        key = '%s @ %g s' % (path.split('g-')[-1].replace('.npz', ''), tier)
        report[key] = out
        print(key, json.dumps(out))
