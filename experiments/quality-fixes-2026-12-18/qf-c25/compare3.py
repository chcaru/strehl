"""The three switches together on the jewel beetle's pass 2: does each still do what it does alone?
    python -B compare3.py        reads the masters of u-p2, s-rule-p2, s-both-p2 (candidate 24's two switches) and s-three-1
Channel values of the linear master, 1 is white. A repair is one line entry of the speck test in the main fold."""
import json, pathlib, re      # noqa: E401
import numpy as np
import tifffile
R = pathlib.Path('C:/strehl-scratch/impl/qf-c25/runs')
get = lambda n: tifffile.imread(R / n / 'master.tiff').astype(np.float32)      # noqa: E731
u, r, b, t = (get(n) for n in ('u-p2', 's-rule-p2', 's-both-p2', 's-three-1'))
out = {'pixels': int(u.shape[0] * u.shape[1])}
def row(name, d):
    m = np.abs(d).max(axis=2)
    out[name] = {'over': {str(x): int((m > x).sum()) for x in (1e-6, 1e-4, 1e-3, 1e-2)}, 'largest': float(m.max()), 'rms': float(np.sqrt(np.mean(np.square(d, dtype=np.float64))))}
    return m
a, a3, c, c3 = r - u, t - b, b - u, t - r
row('the rule alone (rule less unset)', a); row('the rule beside the two repairs (three less both)', a3)
mc = row('the two repairs alone (both less unset)', c); row('the two repairs beside the rule (three less rule)', c3)
row('what differs between the two: neither effect cancelled if small', a3 - a)
cor = lambda x, y: float(np.corrcoef(x.ravel()[::7], y.ravel()[::7])[0, 1])      # noqa: E731
out['correlation of the rule\'s effect alone and beside'] = cor(a, a3)
at = np.argsort(mc, axis=None)[-1000:]
out['the 1,000 pixels the repairs change most'] = {'alone, mean': float(mc.ravel()[at].mean()), 'beside the rule, mean': float(np.abs(c3).max(axis=2).ravel()[at].mean())}
def specks(n):
    s = open(R / n / 'render.log', encoding='utf-8', errors='replace').read()
    return sorted(set(re.findall(r'(frame-\d+\.ARW\S*) \((\d+), (\d+)\) (\d+) ->', s)))
def hot(n): return sorted(set(re.findall(r'hot sites       : .*', open(R / n / 'render.log', encoding='utf-8', errors='replace').read())))
out['specks'] = {'both': len(specks('s-both-p2')), 'three': len(specks('s-three-1')), 'the same list': specks('s-both-p2') == specks('s-three-1')}
out['hot sites, both'] = [x[:160] for x in hot('s-both-p2')]; out['hot sites, three'] = [x[:160] for x in hot('s-three-1')]
out['record of three'] = {k: v for k, v in json.load(open(R / 's-three-1' / 'result.four-shot-groups.json')).items() if k in ('site_hits', 'hot_sites', 'coarse_evidence')}
print(json.dumps(out, indent=1)); (R.parent / 'compare3.json').write_text(json.dumps(out, indent=1))
