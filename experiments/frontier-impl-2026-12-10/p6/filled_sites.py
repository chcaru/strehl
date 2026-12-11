"""P6: the blue rows the camera fills in. Measure the row list, write it as a profile map, check a map.

    python -I filled_sites.py rows  <capture folder> [--border N] [--json OUT]
    python -I filled_sites.py check <map json> <capture folder> [--shift K]
    python -I filled_sites.py hits  <map json> <capture folder> [--json OUT]   (4-sigma rates, filled against plain)
    python -I filled_sites.py members <capture folder> [--json OUT]      (one row list per pixel-shift member)
    python -I filled_sites.py byshutter <capture folder> [--json OUT]    (one row list per shutter and member)

The row rule is the one of experiments/frontier-2026-12-10/exposure/pdaf_rows.py (re-implemented here, not
imported, so that the check is a second piece of code): frames of one exposure (and, in a four-shot capture,
one pixel-shift member) are taken in disjoint consecutive pairs (A, B). Per CFA plane: D = A - k B with k the
ratio of plane means, minus D's 33 x 33 box mean; e = D / sqrt(1 + k^2) is one frame's temporal residual and
m = (A + k B) / 2 the level. Sites within 6 sigma of a line fitted to e^2 against m are kept; a border of
`--border` plane samples is left out (40, as the original). A row's statistic `rel` is its variance over level
divided by the running median of its 19 neighbours; a blue row is FILLED when rel < 0.80. A second statistic,
`relz`, divides each kept site's e^2 by the fitted line at its own level first (so it also works on darks and
dim frames, where variance over level is meaningless); the same 0.80 threshold applies.

Coordinates. Decoding is rawpy (an independent decoder; raw_image copied inside the context). The map is
written in SENSOR rows: rows of the decoder's full buffer (rawpy raw_image, 9600 x 6376 on the ILCE-7CR,
top margin 0), the same rows strehl-raw calls its buffer rows. Measurement uses only the active area (rawpy's
crop margins, which equal strehl-raw's active area on this body: 9504 x 6336 at (32, 20)); the map records it.

Restores one archived RAW at a time with the installed strehl-raw-archive.exe into SCRATCH and deletes it.
"""
import json
import os
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy
from scipy import ndimage

SCRATCH = pathlib.Path('C:/strehl-scratch/impl/p6/raw')
ARCHIVE = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'strehl-raw-archive.exe'
PIN = 16383
THRESHOLD = 0.80
PLANES = ('R', 'G1', 'G2', 'B')


def frames_of(folder):
    """(name, group_id, member_index, shutter) per RAW from the capture's events.jsonl, in name order."""
    rows = []
    for line in open(pathlib.Path(folder) / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        code = (e['data'].get('exposure') or {}).get('shutter')
        sh = round((code >> 16) / (code & 0xFFFF), 4) if code else None   # Sony's numerator << 16 | denominator
        for f in e['data']['response']['files']:
            rows.append((f['name'], f['group_id'], f['member_index'], sh))
    rows.sort()
    return rows


def decode(folder, name):
    out = SCRATCH / (pathlib.Path(folder).name + '-' + name)
    out.mkdir(parents=True, exist_ok=True)
    straw = pathlib.Path(folder) / (name + '.straw')
    subprocess.run([str(ARCHIVE), 'restore', str(straw), '--output-dir', str(out)], check=True, capture_output=True)
    arw = out / name
    try:
        with rawpy.imread(str(arw)) as raw:
            img = raw.raw_image.copy()
            s = raw.sizes
            area = (s.crop_left_margin, s.crop_top_margin, s.crop_width, s.crop_height)
            pattern = raw.raw_pattern.copy()
            colours = raw.color_desc.decode()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            model = raw.model if hasattr(raw, 'model') else None
    finally:
        arw.unlink()
        out.rmdir()
    assert s.top_margin == 0 and s.left_margin == 0, s
    assert [colours[pattern[y, x]] for y in (0, 1) for x in (0, 1)] == ['R', 'G', 'G', 'B'], (pattern, colours)
    x0, y0, w, h = area
    assert x0 % 2 == 0 and y0 % 2 == 0, area
    a = img[y0:y0 + h, x0:x0 + w]
    clip = a >= PIN - 64
    cfa = a.astype(np.float32)
    for y in (0, 1):
        for x in (0, 1):
            cfa[y::2, x::2] -= black[pattern[y, x]]
    P = {'R': cfa[0::2, 0::2], 'G1': cfa[0::2, 1::2], 'G2': cfa[1::2, 0::2], 'B': cfa[1::2, 1::2]}
    C = {'R': clip[0::2, 0::2], 'G1': clip[0::2, 1::2], 'G2': clip[1::2, 0::2], 'B': clip[1::2, 1::2]}
    return ({c: np.ascontiguousarray(P[c]) for c in PLANES}, {c: np.ascontiguousarray(C[c]) for c in PLANES},
            {'active_area': [int(v) for v in area], 'buffer': [int(img.shape[1]), int(img.shape[0])], 'model': model})


def pair_rows(A, CA, B, CB, border, filled=None, factor=1.0):
    """Per plane: per plane-row sums of kept count, e^2, m, e^2 / line(m), and (blue, when `filled` is given: a
    bool per blue plane row) the line fitted on the other rows only and per row the count of sites past 4 sigma
    under that line (as today's one-gain model judges them) and under the line times `factor` on filled rows (the
    model with the map), with the count of sites tested."""
    out = {}
    for c in PLANES:
        k = float(A[c].mean() / max(B[c].mean(), 1e-6))
        d = A[c] - k * B[c]
        d -= ndimage.uniform_filter(d, 33, mode='nearest')
        e2 = d * d / np.float32(1 + k * k)
        m = 0.5 * (A[c] + k * B[c])
        lo, hi = np.percentile(m[::7, ::7], [1, 99])
        if hi - lo < 1.0:
            hi = lo + 1.0
        edges = np.linspace(lo, hi, 25)
        idx = np.clip(np.digitize(m[::3, ::3].ravel(), edges) - 1, 0, 23)
        v = e2[::3, ::3].ravel()
        n = np.bincount(idx, minlength=24).astype(np.float64)
        sv = np.bincount(idx, weights=np.minimum(v, np.percentile(v, 99.9)), minlength=24)
        sm = np.bincount(idx, weights=m[::3, ::3].ravel(), minlength=24)
        if c == 'B' and filled is not None:
            plain = ~filled[::3]
            mm, vv = m[::3, ::3][plain].ravel(), e2[::3, ::3][plain].ravel()
            idx = np.clip(np.digitize(mm, edges) - 1, 0, 23)
            n = np.bincount(idx, minlength=24).astype(np.float64)
            sv = np.bincount(idx, weights=np.minimum(vv, np.percentile(vv, 99.9)), minlength=24)
            sm = np.bincount(idx, weights=mm, minlength=24)
        ok = n > 500
        if ok.sum() >= 2:
            a, b = np.polyfit(sm[ok] / n[ok], sv[ok] / n[ok], 1)
        else:
            a, b = 0.0, float(np.median(v))
        sig2 = np.maximum(a * m + b, 1.0)
        keep = (e2 < 36.0 * sig2) & ~CA[c] & ~CB[c]
        keep[:border] = False
        keep[-border:] = False
        keep[:, :border] = False
        keep[:, -border:] = False
        kf = keep.astype(np.float32)
        out[c] = np.stack([kf.sum(1, dtype=np.float64), (e2 * kf).sum(1, dtype=np.float64),
                           (m * kf).sum(1, dtype=np.float64), (e2 / sig2 * kf).sum(1, dtype=np.float64)])
        if c == 'B' and filled is not None:
            test = ~CA[c] & ~CB[c]
            test[:border] = False
            test[-border:] = False
            test[:, :border] = False
            test[:, -border:] = False
            scale = np.where(filled, np.float32(factor), np.float32(1.0))[:, None]
            out[c] = np.vstack([out[c], np.stack([test.sum(1, dtype=np.float64),
                                                  ((e2 > 16.0 * sig2) & test).sum(1, dtype=np.float64),
                                                  ((e2 > 16.0 * sig2 * scale) & test).sum(1, dtype=np.float64)])])
    return out


def rel_of(q):
    q = np.where(np.isfinite(q) & (q > 0), q, 1.0)
    return q / ndimage.median_filter(q, 19, mode='nearest')


def classify(S, border):
    """S: plane -> 4 x rows sums. Returns per-plane rel, relz and the blue rows inside the measured range."""
    n_rows = S['B'].shape[1]
    lo, hi = border + 10, n_rows - border - 10
    res = {'measured plane rows': [lo, hi - 1]}
    for c in PLANES:
        n, v, m, z = S[c][:4]
        with np.errstate(invalid='ignore', divide='ignore'):
            rel = rel_of(v / np.maximum(m, 1e-6))
            relz = rel_of(z / np.maximum(n, 1))
        res[c] = {'rel': rel, 'relz': relz,
                  'rows under 0.93 (rel)': int((rel[lo:hi] < 0.93).sum()), 'rows under 0.93 (relz)': int((relz[lo:hi] < 0.93).sum()),
                  'mean level DN': float(m[lo:hi].sum() / max(n[lo:hi].sum(), 1))}
    r = np.arange(n_rows)
    inside = (r >= lo) & (r < hi)
    for key in ('rel', 'relz'):
        res['filled ' + key] = np.where((res['B'][key] < THRESHOLD) & inside)[0]
    return res


def pairs_by(folder, key):
    by = {}
    for name, gid, member, sh in frames_of(folder):
        by.setdefault(key(gid, member, sh), []).append(name)
    return {k: [(v[i], v[i + 1]) for i in range(0, len(v) - 1, 2)] for k, v in by.items()}


def sums(folder, pairs, border, geom, filled=None, factor=1.0):
    T = None
    for p in pairs:
        with ThreadPoolExecutor(2) as ex:
            (A, CA, ga), (B, CB, gb) = ex.map(lambda nm: decode(folder, nm), p)
        assert ga == gb
        geom.update(ga)
        S = pair_rows(A, CA, B, CB, border, filled, factor)
        T = S if T is None else {c: T[c] + S[c] for c in PLANES}
        print('  pair %s %s done' % p, flush=True)
    return T


def plane_to_sensor(rows, geom):
    """Blue plane row of the active area -> sensor (buffer) row."""
    y0 = geom['active_area'][1]
    return [int(y0 + 2 * r + 1) for r in rows]


def summary(cl, geom, label):
    B = cl['B']
    f = cl['filled rel']
    other = np.setdiff1d(np.arange(cl['measured plane rows'][0], cl['measured plane rows'][1] + 1), f)
    o = {'label': label, 'measured sensor rows (blue)': plane_to_sensor(cl['measured plane rows'], geom),
         'filled rows (rel)': len(f), 'filled rows (relz)': len(cl['filled relz']),
         'rel and relz classes agree': bool(np.array_equal(f, cl['filled relz'])),
         'rel of filled rows, percentiles 5 50 95': np.percentile(B['rel'][f], [5, 50, 95]).round(4).tolist() if len(f) else None,
         'rel of other rows, percentiles 5 50 95 (and min)': np.percentile(B['rel'][other], [5, 50, 95]).round(4).tolist() + [round(float(B['rel'][other].min()), 4)],
         'relz of filled rows, percentiles 5 50 95': np.percentile(B['relz'][f], [5, 50, 95]).round(4).tolist() if len(f) else None,
         'relz of other rows, percentiles 5 50 95 (and min)': np.percentile(B['relz'][other], [5, 50, 95]).round(4).tolist() + [round(float(B['relz'][other].min()), 4)],
         'controls: rows under 0.93 (rel, relz)': {c: [cl[c]['rows under 0.93 (rel)'], cl[c]['rows under 0.93 (relz)']] for c in ('R', 'G1', 'G2')},
         'blue level DN': round(cl['B']['mean level DN'], 1),
         'filled sensor rows': plane_to_sensor(f.tolist(), geom)}
    print('%s: %d filled (rel), %d (relz), classes agree %s; rel filled %s other %s; relz filled %s other %s; controls %s; level %.0f DN' % (
        label, o['filled rows (rel)'], o['filled rows (relz)'], o['rel and relz classes agree'], o['rel of filled rows, percentiles 5 50 95'],
        o['rel of other rows, percentiles 5 50 95 (and min)'], o['relz of filled rows, percentiles 5 50 95'],
        o['relz of other rows, percentiles 5 50 95 (and min)'], o['controls: rows under 0.93 (rel, relz)'], o['blue level DN']), flush=True)
    return o


def variance_factor(T, cl):
    """Pooled variance over level of the filled rows over that of the blue rows not in their third."""
    n, v, m, z = T['B'][:4]
    lo, hi = cl['measured plane rows']
    r = np.arange(len(n))
    inside = (r >= lo) & (r <= hi)
    f = np.zeros(len(n), bool)
    f[cl['filled rel']] = True
    third = int(np.bincount(cl['filled rel'] % 3, minlength=3).argmax())
    plain = inside & (r % 3 != third)
    return float((v[f].sum() / m[f].sum()) / (v[plain].sum() / m[plain].sum())), \
        float((z[f].sum() / n[f].sum()) / (z[plain].sum() / n[plain].sum()))


def cmd_rows(folder, border, out):
    geom = {}
    res = {'capture': str(folder), 'border': border, 'sets': []}
    sets, per = {}, {}
    for key, pl in sorted(pairs_by(folder, lambda g, mbr, sh: sh).items()):
        T = sums(folder, pl, border, geom)
        cl = classify(T, border)
        o = summary(cl, geom, 'shutter %s s, %d pairs' % (key, len(pl)))
        o['variance factor (rel, relz)'] = [round(x, 4) for x in variance_factor(T, cl)]
        res['sets'].append(o)
        sets[key] = set(o['filled sensor rows'])
        per[key] = (T, cl)
    keys = list(sets)
    res['geometry'] = geom
    res['same rows in every set'] = all(sets[k] == sets[keys[0]] for k in keys)
    print('same rows in every set: %s' % res['same rows in every set'])
    if len(keys) >= 2:
        res['photon-transfer slope, DN per electron'] = slopes(per[keys[-1]], per[keys[0]], '%s s against %s s' % (keys[-1], keys[0]))
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')
    return res


def slopes(hi_set, lo_set, label):
    """Difference of variances over difference of levels between two exposures (no read-noise figure), by class:
    blue's filled rows, blue's other rows, and each other plane. The class is taken from the brighter set."""
    T1, cl = hi_set
    T2 = lo_set[0]
    lo, hi = cl['measured plane rows']
    r = np.arange(T1['B'].shape[1])
    inside = (r >= lo) & (r <= hi)
    f = np.zeros(len(r), bool)
    f[cl['filled rel']] = True

    def one(c, sel):
        a = [T[c][:, sel].sum(1) for T in (T1, T2)]
        v1, m1 = a[0][1] / a[0][0], a[0][2] / a[0][0]
        v2, m2 = a[1][1] / a[1][0], a[1][2] / a[1][0]
        return round(float((v1 - v2) / (m1 - m2)), 4)
    out = {'exposures': label, 'B filled rows': one('B', f), 'B other rows': one('B', inside & ~f),
           'R': one('R', inside), 'G1': one('G1', inside), 'G2': one('G2', inside)}
    g = 0.5 * (out['G1'] + out['G2'])
    out['B other rows over green'] = round(out['B other rows'] / g, 4)
    out['B all rows over green (today: one fit over both kinds)'] = round(one('B', inside) / g, 4)
    out['B filled over B other'] = round(out['B filled rows'] / out['B other rows'], 4)
    print('slopes %s: %s' % (label, out), flush=True)
    return out


def load_map(map_path):
    mp = json.loads(pathlib.Path(map_path).read_text(encoding='utf-8'))
    return mp, mp['filled_sites']


def cmd_hits(map_path, folder, out):
    """Sites past 4 sigma on a flat pair, filled rows against plain rows, under today's model (one line for blue,
    fitted on the plain rows only) and under the model with the map (the line times the factor on filled rows)."""
    mp, fs = load_map(map_path)
    factor = float(fs['variance_factor'])
    geom = {}
    res = {'capture': str(folder), 'map': str(map_path), 'variance factor': factor, 'sets': []}
    for key, pl in sorted(pairs_by(folder, lambda g, mbr, sh: sh).items()):
        x0, y0, w, h = fs['active_area']
        rows = set(fs['rows'])
        filled = np.array([(y0 + 2 * r + 1) in rows for r in range(h // 2)])
        lo, hi = fs['measured_rows']
        measured = np.array([lo <= (y0 + 2 * r + 1) <= hi for r in range(h // 2)])
        T = sums(folder, pl, 40, geom, filled, factor)
        tested, today, mapped = T['B'][4], T['B'][5], T['B'][6]
        o = {'label': 'shutter %s s, %d pairs' % (key, len(pl))}
        for name, sel in (('filled rows', filled & measured), ('plain rows', ~filled & measured)):
            n = tested[sel].sum()
            o[name] = {'sites tested': int(n), 'rate past 4 sigma, today': float(today[sel].sum() / n),
                       'rate past 4 sigma, with the map': float(mapped[sel].sum() / n)}
        o['filled over plain, today'] = round(o['filled rows']['rate past 4 sigma, today'] / o['plain rows']['rate past 4 sigma, today'], 4)
        o['filled over plain, with the map'] = round(o['filled rows']['rate past 4 sigma, with the map'] / o['plain rows']['rate past 4 sigma, with the map'], 4)
        print(o, flush=True)
        res['sets'].append(o)
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')


def cmd_check(map_path, folder, shift):
    mp = json.loads(pathlib.Path(map_path).read_text(encoding='utf-8'))
    fs = mp['filled_sites']
    stored = sorted(int(r) + shift for r in fs['rows'])
    lo, hi = fs['measured_rows']
    border = fs.get('measurement', {}).get('border', 40)
    geom = {}
    ok = True
    for key, pl in sorted(pairs_by(folder, lambda g, mbr, sh: sh).items()):
        T = sums(folder, pl, border, geom)
        cl = classify(T, border)
        assert geom['active_area'] == fs['active_area'], (geom, fs['active_area'])
        got = plane_to_sensor(cl['filled rel'].tolist(), geom)
        mlo, mhi = plane_to_sensor(cl['measured plane rows'], geom)
        a, b = max(lo, mlo), min(hi, mhi)
        want = [r for r in stored if a <= r <= b]
        have = [r for r in got if a <= r <= b]
        extra = sorted(set(have) - set(want))
        missing = sorted(set(want) - set(have))
        same = not extra and not missing
        ok &= same
        print('shutter %s s: compared sensor rows %d..%d: stored %d, measured %d, measured not stored %d, stored not measured %d -> %s' % (
            key, a, b, len(want), len(have), len(extra), len(missing), 'SAME' if same else 'DIFFERENT'))
    print('map %s (shift %+d) against %s: %s' % (map_path, shift, folder, 'AGREES' if ok else 'DISAGREES'))
    return 0 if ok else 1


def cmd_groups(folder, key, label, out, border=40):
    geom = {}
    res = {'capture': str(folder), 'border': border, 'sets': []}
    sets = {}
    for k, pl in sorted(pairs_by(folder, key).items(), key=lambda kv: str(kv[0])):
        if not pl:
            continue
        T = sums(folder, pl, border, geom)
        cl = classify(T, border)
        o = summary(cl, geom, label(k) + ', %d pairs' % len(pl))
        o['variance factor (rel, relz)'] = [round(x, 4) for x in variance_factor(T, cl)] if len(cl['filled rel']) else None
        o.pop('filled sensor rows')
        o['filled sensor rows (rel)'] = plane_to_sensor(cl['filled rel'].tolist(), geom)
        o['filled sensor rows (relz)'] = plane_to_sensor(cl['filled relz'].tolist(), geom)
        res['sets'].append(o)
        sets[str(k)] = (set(o['filled sensor rows (rel)']), set(o['filled sensor rows (relz)']))
    res['geometry'] = geom
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')
    return res


if __name__ == '__main__':
    a = sys.argv[1:]

    def opt(flag, default, conv=str):
        if flag in a:
            i = a.index(flag)
            v = conv(a[i + 1])
            del a[i:i + 2]
            return v
        return default
    border = opt('--border', 40, int)
    out = opt('--json', None)
    shift = opt('--shift', 0, int)
    if a[:1] == ['rows'] and len(a) == 2:
        cmd_rows(pathlib.Path(a[1]), border, out)
    elif a[:1] == ['check'] and len(a) == 3:
        sys.exit(cmd_check(a[1], pathlib.Path(a[2]), shift))
    elif a[:1] == ['hits'] and len(a) == 3:
        cmd_hits(a[1], pathlib.Path(a[2]), out)
    elif a[:1] == ['members'] and len(a) == 2:
        cmd_groups(pathlib.Path(a[1]), lambda g, mbr, sh: mbr, lambda k: 'member %s' % k, out, border)
    elif a[:1] == ['byshutter'] and len(a) == 2:
        cmd_groups(pathlib.Path(a[1]), lambda g, mbr, sh: (sh, mbr), lambda k: 'shutter %s s member %s' % k, out, border)
    else:
        raise SystemExit(__doc__)
