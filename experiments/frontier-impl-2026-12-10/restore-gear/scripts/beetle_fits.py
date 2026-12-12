"""Lane restore-gear, second subject (rig night 3, the harlequin beetle at focus 62 739, f/8): each stack's own fits
against the DERIVED physical cutoff and against the scarab family's trend, the screen, and the repeatability.

  python beetle_fits.py > results/night3/fits.txt

Inputs: the beetle probes `results/night3/probes/n<i>-<A|C>.json.gz` (STREHL_RESTORE_GEAR_PROBE, each usable tile's
radial spectra) with their `own` rows (`results/night3/own.jsonl`, the offline tool's `own` mode: the engine's
functions); the scarab family's round 2 probes and own rows for the trend (the rich f/8 stacks the screen passes:
product, g, held, furnace, dense 1 to 4; today's gate, arm A).

Fits are floor.py's (the review's numpy ports, VERIFIED to equal the engine's) in three arms: today (grid 0.40-0.90),
low (floor 0.15), low+snr (floor 0.15 and R1 step 7's window). Control first: the `today` arm must equal the engine's
own rows. The screen is restore-gear.rs `screen` (SCREEN_VERSION 1, after 5b14031b0/f1288bc53): reject when the joint
fit is within 0.008 of 0.400 or 0.900, green's own fit within 0.008 of 0.900, red's own over green's own above 1.10,
fewer than 8 effective tiles by green reference power in bins 20-44, or green's pooled reference signal-to-noise from
the joint fit to 0.47 over 1. The engine's own verdict is in each render's log (results/night3/lines.txt).

The trend: a straight line in focus through the eight scarab stacks' values (each arm, joint and green own), its
residual standard deviation, and its value at each beetle stack's focus. Two scarab focus clusters (56 270-56 490 and
59 598-60 052) set the line, so the beetle at 62 739 is an extrapolation of about 2 700 units beyond the second.
"""
import gzip
import importlib.util
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE.parents[0] / 'results'


def load_module(name, file):
    s = importlib.util.spec_from_file_location(name, HERE / file)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


F = load_module('floor', 'floor.py')
SO = load_module('screen_offline', 'screen_offline.py')
C = F.C
SCARAB = ['prod-A', 'g-A', 'held-A', 'furn-A', 'dn1-A', 'dn2-A', 'dn3-A', 'dn4-A']
BEETLE = ['n1-A', 'n3-A', 'n2-A', 'n4-A', 'n1-C', 'n3-C', 'n2-C', 'n4-C']
SHUTTER = {'n1': '1 s', 'n3': '1 s', 'n2': '3.2 s', 'n4': '3.2 s'}


def own_rows(path):
    out = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        if r.get('tag') == 'own':
            out[r['probe']] = r
    return out


def probe(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def fits(v):
    T = v['tiles']
    sig = [np.mean([np.array(t['reference'][c]['signal']) for t in T], axis=0) for c in range(3)]
    noi = [np.mean([np.array(t['reference'][c]['noise']) for t in T], axis=0) for c in range(3)]
    row = {}
    for arm, lo, snr in (('today', 0.40, False), ('low', 0.15, False), ('low+snr', 0.15, True)):
        ms = [F.window(sig[c], noi[c], snr) for c in range(3)]
        g = F.fit_cutoff(sig[1], lo, ms[1])[0]
        r = F.fit_cutoff(sig[0], lo, ms[0])[0]
        b = F.fit_cutoff(sig[2], lo, ms[2])[0]
        j = F.fit_joint(sig, lo, ms[1])
        row[arm] = dict(joint=j, R=r, G=g, B=b)
    return row, sig, noi


def screen(T, joint, own):
    powers = np.clip(np.array([np.mean(t['reference'][1]['signal'][20:45]) for t in T]), 0, None)
    neff = powers.sum() ** 2 / max((powers ** 2).sum(), 1e-300) if powers.sum() > 0 else 0.0
    sig = np.mean([t['reference'][1]['signal'] for t in T], axis=0)
    noi = np.mean([t['reference'][1]['noise'] for t in T], axis=0)
    m = (C >= joint) & (C < 0.47)
    past = float((SO.COUNT[m] * sig[m]).sum() / max((SO.COUNT[m] * np.maximum(noi[m], 0)).sum(), 1e-30)) \
        if m.any() else None
    reasons = []
    if abs(joint - 0.400) <= 0.008 + 1e-9 or abs(joint - 0.900) <= 0.008 + 1e-9:
        reasons.append('joint %.3f at a grid end' % joint)
    if abs(own[1] - 0.900) <= 0.008 + 1e-9:
        reasons.append('green own at the ceiling')
    if own[0] / own[1] > 1.10:
        reasons.append('red/green %.2f' % (own[0] / own[1]))
    if neff < 8:
        reasons.append('n_eff %.1f' % neff)
    if past is not None and past > 1.0:
        reasons.append('signal past cutoff %.2f' % past)
    return neff, past, reasons


def main():
    own_s = own_rows(RES / 'round2' / 'own.jsonl')
    own_b = own_rows(RES / 'night3' / 'own.jsonl')
    rows = {}
    for n in SCARAB:
        v = probe(RES / 'round2' / 'probes' / (n + '.json.gz'))
        rows[n] = dict(focus=v['source']['focus'], tiles=len(v['tiles']), fits=fits(v)[0], own=own_s[n], v=v)
    for n in BEETLE:
        p = RES / 'night3' / 'probes' / (n + '.json.gz')
        if not p.exists():
            print('%s: no probe (no usable tile)' % n)
            continue
        v = probe(p)
        if not v['tiles']:
            print('%s: probe has no tiles' % n)
            continue
        rows[n] = dict(focus=v['source']['focus'], tiles=len(v['tiles']), fits=fits(v)[0], own=own_b.get(n), v=v)

    print('Control: the `today` arm against the engine\'s own rows (joint green; own R / G / B)')
    for n, r in rows.items():
        o = r['own']
        if o is None:
            print('  %-7s no own row' % n)
            continue
        t = r['fits']['today']
        same = abs(t['joint'] - o['joint_g']) < 1e-9 and all(
            abs(t[k] - o['own_fit'][c]) < 1e-9 for c, k in enumerate('RGB'))
        print('  %-7s %s' % (n, 'EQUAL' if same else 'DIFFERS: port %.3f %.3f/%.3f/%.3f, engine %.3f %s' % (
            t['joint'], t['R'], t['G'], t['B'], o['joint_g'], o['own_fit'])))

    print()
    print('Trend through the eight scarab stacks (value = a + b (focus - 60000)); residual sd; value at 62 739')
    trend = {}
    for arm in ('today', 'low', 'low+snr'):
        for q in ('joint', 'G', 'R'):
            x = np.array([rows[n]['focus'] for n in SCARAB]) - 60000.0
            y = np.array([rows[n]['fits'][arm][q] for n in SCARAB])
            b, a = np.polyfit(x, y, 1)
            sd = float(np.std(y - (a + b * x), ddof=2))
            trend[(arm, q)] = (a, b, sd)
            at = a + b * 2739.0
            print('  %-8s %-5s a %.4f  slope %+.3f per 1000 units (%+.1f %% per 3 400)  sd %.4f  at 62 739: %.3f' % (
                arm, q, a, b * 1000, 100 * b * 3400 / (a + b * (58000 - 60000)), sd, at))

    print()
    lo_p, hi_p = F.physical(62739.0)
    print('DERIVED physical cutoff at 62 739 (restoration.md R1, held at its 62 700 value): green %.3f-%.3f, red '
          '%.3f-%.3f' % (lo_p, hi_p, lo_p * 0.535 / 0.6, hi_p * 0.535 / 0.6))
    print()
    print('%-6s %-5s %5s %6s | %-8s %6s %6s %6s %6s | %9s %7s %7s |' % (
        'stack', 'exp', 'focus', 'tiles', 'arm', 'joint', 'R', 'G', 'B', 'G/phys', 'G/trend', 'J/trend'))
    out = {}
    for n in BEETLE:
        if n not in rows:
            continue
        r = rows[n]
        f = r['focus']
        res = dict(focus=f, tiles=r['tiles'], arms={})
        for arm in ('today', 'low', 'low+snr'):
            q = r['fits'][arm]
            aj, bj, _ = trend[(arm, 'joint')]
            ag, bg, _ = trend[(arm, 'G')]
            tj, tg = aj + bj * (f - 60000), ag + bg * (f - 60000)
            res['arms'][arm] = dict(q, G_over_physical=[q['G'] / hi_p, q['G'] / lo_p], G_over_trend=q['G'] / tg,
                                    joint_over_trend=q['joint'] / tj, trend_G=tg, trend_joint=tj)
            print('%-6s %-5s %5.0f %6d | %-8s %6.3f %6.3f %6.3f %6.3f | %.2f-%.2f %7.3f %7.3f |' % (
                n, SHUTTER[n[:2]], f, r['tiles'], arm, q['joint'], q['R'], q['G'], q['B'], q['G'] / hi_p,
                q['G'] / lo_p, q['G'] / tg, q['joint'] / tj))
        t = r['fits']['today']
        neff, past, reasons = screen(r['v']['tiles'], t['joint'], [t['R'], t['G'], t['B']])
        res['screen'] = dict(n_eff=neff, past=past, red_over_green=t['R'] / t['G'], reasons=reasons,
                             verdict='PASS' if not reasons else 'fail')
        print('       screen (today arm): n_eff %.1f, red/green %.2f, past %s: %s' % (
            neff, t['R'] / t['G'], '%.2f' % past if past is not None else '-',
            'PASS' if not reasons else 'fail: ' + '; '.join(reasons)))
        out[n] = res

    print()
    print('Repeatability (the same plan and shutter, a repeat of the capture): relative difference, today / low+snr')
    for gate in ('A', 'C'):
        for a, b in (('n1', 'n3'), ('n2', 'n4')):
            x, y = out.get('%s-%s' % (a, gate)), out.get('%s-%s' % (b, gate))
            if not x or not y:
                continue
            parts = []
            for arm in ('today', 'low+snr'):
                for q in ('joint', 'G', 'R'):
                    u, w = x['arms'][arm][q], y['arms'][arm][q]
                    parts.append('%s %s %.3f/%.3f (%+.1f %%)' % (arm, q, u, w, 100 * (w - u) / u))
            print('  %s vs %s (%s): %s' % (a, b, gate, '; '.join(parts)))
    (RES / 'night3' / 'fits.json').write_text(json.dumps(dict(
        trend={'%s/%s' % k: v for k, v in trend.items()}, physical=[lo_p, hi_p], stacks=out), indent=1) + '\n')


if __name__ == '__main__':
    main()
