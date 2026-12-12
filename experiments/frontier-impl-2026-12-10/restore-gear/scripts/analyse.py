"""Lane restore-gear, round 2: the restoration's estimators re-made on subsets of a render's usable tiles.

  python analyse.py own                 every probe's own design, beside the engine's (the copy's control)
  python analyse.py thin <name>...      item 1: 8/16/32/64 tiles, DRAWS draws each
  python analyse.py split <name>...     item 2: which measured quantity moves the target under thinning
  python analyse.py swap <A> <B> [g]    item 2: A's and B's cutoff, blend transfer and spectra combined

Probes: C:/strehl-scratch/impl/restore-gear/probes/<name>.json (STREHL_RESTORE_GEAR_PROBE). The tool is
restore-gear-probe.exe (crates/strehl-core/examples/restore-gear-probe.rs): it calls strehl-core's own fit, blend
transfer, model and target choice. Outputs: JSON lines under results/round2/.
"""
import json
import pathlib
import subprocess
import sys

import numpy as np

TOOL = 'C:/strehl-scratch/impl/restore-gear/bin/v1/restore-gear-probe.exe'
PR = pathlib.Path('C:/strehl-scratch/impl/restore-gear/probes')
RES = pathlib.Path(__file__).resolve().parents[1] / 'results' / 'round2'
RES.mkdir(parents=True, exist_ok=True)
SIZES = [8, 16, 32, 64]
DRAWS = 40
STORED_SCARAB = 0.768  # the seed the scarab's renders take (its own fit runs to its ceiling)


def engine(name):
    v = json.loads((PR / (name + '.json')).read_text())
    return v.get('result'), v


def given(name):
    r, v = engine(name)
    if r is not None and r.get('event', '').startswith('state=stored'):
        return r['cutoffs'][1]
    return None


def run(args):
    out = subprocess.run([TOOL] + args, capture_output=True, text=True, check=True).stdout
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def cut_args(name):
    g = given(name)
    return ['--cutoff', str(g)] if g is not None else []


def own(names):
    rows = []
    for n in names:
        r = run(['own', str(PR / (n + '.json'))] + cut_args(n))
        for x in r:
            x['probe'] = n
        rows += r
    return rows


def q(v, p):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    return float(np.percentile(v, p)) if len(v) else float('nan')


def spread(v):
    """Half the 16-84 % range: a robust one-sigma."""
    return (q(v, 84) - q(v, 16)) / 2


QUANT = [('cutoff_g', lambda r: r['cutoff_g']), ('blend_g02', lambda r: r['blend_g'][0]),
         ('blend_g03', lambda r: r['blend_g'][1]), ('alpha_g', lambda r: r['alpha_g']),
         ('sigma', lambda r: r['sigma']), ('gain_g03', lambda r: r['gain_g'][1] if r['gain_g'] else None),
         ('rise', lambda r: r['rise'])]


def thin(names, mode='thin'):
    summary = {}
    for n in names:
        rows = run([mode, str(PR / (n + '.json')), ','.join(map(str, SIZES)), str(DRAWS), '20261211'] + cut_args(n))
        (RES / ('%s-%s.jsonl' % (mode, n))).write_text(''.join(json.dumps(r) + '\n' for r in rows))
        full = rows[0]
        N = full['tiles']
        s = {'N': N, 'mass': full['mass'], 'full': {k: f(full) for k, f in QUANT}, 'sizes': {}}
        for k in SIZES:
            d = [r for r in rows[1:] if r['tiles'] == k]
            if not d:
                continue
            ok = [r for r in d if r['cutoff_g'] is not None and r['sigma'] is not None]
            e = {'draws': len(d), 'unmeasurable': len(d) - len(ok), 'mass_median': q([r['mass'] for r in d], 50)}
            fpc = (N - 1) / (N - k) if N > k else float('inf')  # without-replacement correction of variance
            for key, f in QUANT:
                vals = [f(r) for r in ok]
                med = q(vals, 50)
                sd = spread(vals)
                fv = s['full'][key]
                e[key] = {'median': med, 'sd': sd, 'rel_sd': sd / abs(fv) if fv else float('nan'),
                          'rel_sd_iid': (sd * np.sqrt(fpc)) / abs(fv) if fv and np.isfinite(fpc) else None,
                          'p5': q(vals, 5), 'p95': q(vals, 95)}
            if mode == 'split':
                for part in ('cutoff', 'blend', 'spectra'):
                    sig = [r.get('only_%s_sigma' % part) for r in ok]
                    gn = [r.get('only_%s_gain' % part) for r in ok]
                    e['only_' + part] = {'sigma_sd': spread(sig), 'sigma_median': q(sig, 50),
                                         'gain03_rel_sd': spread(gn) / s['full']['gain_g03']}
            s['sizes'][k] = e
        summary[n] = s
    (RES / ('%s-summary.json' % mode)).write_text(json.dumps(summary, indent=1) + '\n')
    return summary


def main():
    mode = sys.argv[1]
    if mode == 'own':
        names = sorted(p.stem for p in PR.glob('*.json'))
        rows = own(names)
        (RES / 'own.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
        for r in rows:
            print(json.dumps(r))
    elif mode in ('thin', 'split'):
        print(json.dumps(thin(sys.argv[2:], mode), indent=1))
    elif mode == 'swap':
        a, b = sys.argv[2], sys.argv[3]
        extra = ['--cutoff', sys.argv[4]] if len(sys.argv) > 4 else []
        rows = run(['swap', str(PR / (a + '.json')), str(PR / (b + '.json'))] + extra)
        (RES / ('swap-%s-%s.jsonl' % (a, b))).write_text(''.join(json.dumps(r) + '\n' for r in rows))
        for r in rows:
            print(json.dumps(r))


if __name__ == '__main__':
    main()
