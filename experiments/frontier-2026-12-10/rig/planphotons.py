"""The capture plan tested at equal capture time: what two stacks of the same depth hold, summed over planes.

For a stack captured as chunks under one tag (captures.json), reduce every chunk with the audit's
measure_stack.py (still.py's unit: 256 px tiles, B1/B2/B3 contrast power) and, per tile and band, sum over
planes the signal-to-noise power of ONE member of each group:

    S_p = cross-spectrum of the member's two green lattices (signal power, noise-free in expectation)
    N_p = auto - cross                                      (noise power of one lattice)
    I   = sum over planes of S_p / N                        (N: the tile's median N_p over planes)

`I` is what a matched filter over the through-focus curve can deliver for that tile and band (fusion.md 1.1):
it counts photons and the blur inside each exposure, and does not depend on the fold or on member placement.
The comparison is `I` per capture second between two stacks over the same depth.

Controls (run on the first tag alone): odd planes against even planes must read 1.00; every second plane
against all planes must read 0.50. Both pass for any estimator that adds over planes, so they do not test
the noise term. The quarter-shutter stack does (the same light in four times the planes must not read
above 1), and `auto - cross` FAILED it: 1.07 / 1.38 / 1.35. Cause, seen plane by plane: `auto - cross`
holds signal the two lattices do not share (in B2 it rises 19-fold at the in-focus planes of a tile, in B3
8-fold, where the sensor noise cannot change), and 40 to 50 % of this stack's planes carry signal, so the
tile's median over planes is not a noise figure. The comparison that counts therefore takes the noise from
the sensor model, and checks the model against `auto - cross` on each tile's defocused planes only
(signal under a tenth of its peak): quarter over full shutter reads 4.15 / 3.87 / 3.85 against the model's
4.24. B3's signal term is weak for the same reason (most of it lands in `auto - cross`); read B1 and B2.

    python planphotons.py reduce <tag> [<tag> ...]
    python planphotons.py compare <out.json> <tag A> <tag B> [kA kB]   B over A, per capture second;
                                                                  kA, kB keep every k-th plane of A, B
"""
import json
import os
import pathlib
import subprocess
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
AUDIT = HERE.parents[1] / 'audit-2026-12-08' / 'capture'
CAPS = pathlib.Path('C:/strehl-scratch/frontier/rig/captures.json')
MDIR = pathlib.Path('C:/strehl-scratch/frontier/rig/m')
BANDS = ('B1', 'B2', 'B3')


def rows(tag):
    r = [x for x in json.loads(CAPS.read_text())['captures'] if x['tag'] == tag]
    if not r:
        raise SystemExit('no capture tagged ' + tag)
    return r


def reduce(tags, workers=3):
    env = dict(os.environ, AUDIT_SCRATCH='C:/strehl-scratch/frontier/rig/audit')
    for t in tags:
        for i, row in enumerate(rows(t)):
            out = MDIR / ('%s.%d' % (t, i))
            if (out / 'groups.json').exists() and len(list(out.glob('[0-9]*.npz'))) >= len(row['positions']):
                print(t, i, 'already reduced', flush=True)
                continue
            out.mkdir(parents=True, exist_ok=True)
            p = subprocess.run([sys.executable, str(AUDIT / 'measure_stack.py'), row['folder'], str(out),
                                '--workers', str(workers)], cwd=str(AUDIT), env=env, capture_output=True, text=True)
            print(t, i, 'exit', p.returncode, p.stdout.strip().splitlines()[-1:] or '',
                  p.stderr.strip().splitlines()[-2:], flush=True)


def load(tag):
    """-> positions (planes,), S (planes, ny, nx, 3), N (planes, ny, nx, 3), level, clip, seconds of capture."""
    pos, S, A, L, C, secs = [], [], [], [], [], 0.0
    for i, row in enumerate(rows(tag)):
        d = MDIR / ('%s.%d' % (tag, i))
        files = sorted(d.glob('[0-9][0-9][0-9][0-9].npz'))
        assert len(files) == len(row['positions']), (tag, i, len(files), len(row['positions']))
        for p, f in zip(row['positions'], files):
            r = np.load(f)
            pos.append(p)
            S.append(r['lat_cross'])
            A.append(r['lat_auto'])
            L.append(r['lat_level'])
            C.append(r['clip_frac'])
        secs += journal_seconds(row['folder'])
    S, A = np.stack(S), np.stack(A)
    return np.array(pos), S, A - S, np.stack(L), np.stack(C), secs


def journal_seconds(folder):
    """Capture time of a run from its journal: first focus_intent to the last capture_buffered."""
    t0 = t1 = None
    for line in (pathlib.Path(folder) / 'events.jsonl').open(encoding='utf-8'):
        if not line.strip():
            continue
        e = json.loads(line)
        if e['event'] == 'focus_intent' and t0 is None:
            t0 = e['unix_ms']
        if e['event'] == 'capture_buffered':
            t1 = e['unix_ms']
    return (t1 - t0) / 1000.0


def info(S, N, planes=None):
    """Sum over planes of S / N per tile and band; N is the tile's median over the planes used."""
    if planes is not None:
        S, N = S[planes], N[planes]
    n = np.nanmedian(N, 0)
    return np.nansum(S, 0) / n


def pooled(a, b, sel, boot=400, seed=1):
    """sum(b) / sum(a) over selected tiles per band, with a bootstrap interval over tiles."""
    rng = np.random.default_rng(seed)
    idx = np.argwhere(sel)
    out = []
    for k in range(3):
        va = a[..., k][sel]
        vb = b[..., k][sel]
        r = float(vb.sum() / va.sum())
        bs = []
        for _ in range(boot):
            j = rng.integers(0, len(va), len(va))
            bs.append(vb[j].sum() / va[j].sum())
        lo, hi = np.percentile(bs, [2.5, 97.5])
        out.append((r, float(lo), float(hi)))
    return out, len(idx)


def every(x, k):
    """Keep every k-th plane of a loaded stack; its capture time scales with the planes kept."""
    pos, S, N, L, C, secs = x
    if k <= 1:
        return x
    idx = np.arange(0, len(pos), k)
    return pos[idx], S[idx], N[idx], L[idx], C[idx], secs * len(idx) / len(pos)


def compare(out, ta, tb, ka=1, kb=1):
    pa, Sa, Na, La, Ca, ta_s = every(load(ta), ka)
    pb, Sb, Nb, Lb, Cb, tb_s = every(load(tb), kb)
    if ka > 1:
        ta = '%s every %d' % (ta, ka)
    if kb > 1:
        tb = '%s every %d' % (tb, kb)
    Ia, Ib = info(Sa, Na), info(Sb, Nb)
    # tiles: never clipped in either stack, lit, and holding in-focus detail inside the span (the peak plane's
    # B1 signal over 8x one plane's noise in stack A, the peak not at the span's ends)
    peak = np.nanargmax(Sa[..., 0], 0)
    snr_peak = np.nanmax(Sa[..., 0], 0) / np.nanmedian(Na[..., 0], 0)
    edge = max(1, round(0.04 * len(pa)))
    sel = (Ca.max(0) == 0) & (Cb.max(0) == 0) & (snr_peak > 8) & (peak >= edge) & (peak < len(pa) - edge)
    res = {'a': ta, 'b': tb, 'planes': [len(pa), len(pb)], 'seconds': [ta_s, tb_s],
           'level_median': [float(np.nanmedian(La[:, sel])), float(np.nanmedian(Lb[:, sel]))]}
    print('%s: %d planes, %.0f s;  %s: %d planes, %.0f s;  tiles %d of %d' % (
        ta, len(pa), ta_s, tb, len(pb), tb_s, int(sel.sum()), sel.size))
    print('median level (DN above black) A %.0f, B %.0f' % tuple(res['level_median']))
    even, odd = np.arange(0, len(pa), 2), np.arange(1, len(pa), 2)
    c1, _ = pooled(info(Sa, Na, even), info(Sa, Na, odd), sel)
    c2, _ = pooled(Ia, info(Sa, Na, even), sel)
    r, n = pooled(Ia, Ib, sel)
    res['control_odd_over_even'] = c1
    res['control_half_over_all'] = c2
    res['b_over_a'] = r
    res['b_over_a_per_second'] = [(v[0] * ta_s / tb_s, v[1] * ta_s / tb_s, v[2] * ta_s / tb_s) for v in r]
    res['tiles'] = n
    for name, v in (('control: odd planes over even planes of A (expect 1.00)', c1),
                    ('control: every second plane of A over all of A (expect 0.50)', c2),
                    ('B over A, summed signal-to-noise power', r),
                    ('B over A per capture second', res['b_over_a_per_second'])):
        print(name)
        for k, b in enumerate(BANDS):
            print('   %s  %.3f  [%.3f, %.3f]' % (b, *v[k]))
    # The same with the noise taken from the sensor model instead of auto - cross. Why: auto - cross of one
    # member's two green lattices also holds what the two lattices do not share of the scene (they sample
    # different places), a term proportional to the signal that does not fall with exposure. It puts a floor
    # under N on a well-exposed stack and biases the comparison toward the darker stack (the quarter-shutter
    # control reads 1.07 / 1.38 where at most 1 is possible). Model: contrast noise power of a tile is
    # proportional to (e + r^2) / e^2 with e = level / gain electrons (gain 0.400 DN/e-, r 3.3 e- at ISO 100).
    GAIN, READ = 0.400, 3.3

    def model_n(L):
        e = np.maximum(np.nanmedian(L, 0), 1.0) / GAIN
        return (e + READ ** 2) / e ** 2

    na, nb = model_n(La), model_n(Lb)
    sa, sb = np.nansum(Sa, 0), np.nansum(Sb, 0)
    sig, _ = pooled(sa, sb, sel)
    meas_n = [float(np.nanmedian((np.nanmedian(Nb, 0) / np.nanmedian(Na, 0))[..., k][sel])) for k in range(3)]
    mod_n = float(np.nanmedian((nb / na)[sel]))
    im, _ = pooled(sa / na[..., None], sb / nb[..., None], sel)
    res['signal_power_summed_b_over_a'] = sig
    res['noise_per_plane_b_over_a_measured'] = meas_n
    res['noise_per_plane_b_over_a_model'] = mod_n
    res['b_over_a_model_noise'] = im
    res['b_over_a_model_noise_per_second'] = [(v[0] * ta_s / tb_s, v[1] * ta_s / tb_s, v[2] * ta_s / tb_s) for v in im]
    print('signal contrast power summed over planes, B over A (planes ratio %.2f)' % (len(pb) / len(pa)))
    for k, b in enumerate(BANDS):
        print('   %s  %.3f  [%.3f, %.3f]' % (b, *sig[k]))
    print('noise per plane, B over A: measured (auto - cross) %s; model %.2f' % (' / '.join('%.2f' % v for v in meas_n), mod_n))

    def far(S, N, k):
        v = []
        for y, x in zip(*np.nonzero(sel)):
            m = S[:, y, x, k] < 0.1 * np.nanmax(S[:, y, x, k])
            v.append(np.nanmedian(N[:, y, x, k][m]) if m.sum() >= 4 else np.nan)
        return np.array(v)

    far_n = [float(np.nanmedian(far(Sb, Nb, k) / far(Sa, Na, k))) for k in range(3)]
    res['noise_defocused_planes_b_over_a'] = far_n
    print('check of the model: auto - cross on defocused planes only, B over A: %s (model %.2f)' % (
        ' / '.join('%.2f' % v for v in far_n), mod_n))
    for name, v in (('B over A with the model noise', im), ('B over A with the model noise, per capture second', res['b_over_a_model_noise_per_second'])):
        print(name)
        for k, b in enumerate(BANDS):
            print('   %s  %.3f  [%.3f, %.3f]' % (b, *v[k]))
    # by tone: the darkest and the brightest third of the selected tiles
    lv = np.nanmedian(La, 0)
    q1, q2 = np.percentile(lv[sel], [33.3, 66.7])
    for name, m in (('darkest third', sel & (lv <= q1)), ('brightest third', sel & (lv >= q2))):
        rr, nn = pooled(Ia, Ib, m)
        res['by_tone_' + name.split()[0]] = [(v[0] * ta_s / tb_s) for v in rr]
        print('%s (%d tiles), B over A per capture second: %s' % (
            name, nn, '  '.join('%s %.3f' % (b, v[0] * ta_s / tb_s) for b, v in zip(BANDS, rr))))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'reduce':
        reduce(sys.argv[2:])
    elif sys.argv[1] == 'compare':
        compare(sys.argv[2], sys.argv[3], sys.argv[4], *[int(v) for v in sys.argv[5:7]])
    else:
        raise SystemExit(__doc__)
