import sys; sys.path.insert(0, 'G:/strehl-work/qf-review-stripes/probes'); from base import *
import importlib; p1 = importlib.import_module('p1-count')
P = json.load(open('G:/strehl-work/qf-stripes/out/places.json')); on = np.load(R / 'out/changed.npy').shape; print('changed.npy', on)
for n, f in (('newer', NEW), ('candidate', CAND)):
    s = stripes(pic(f)); a = p1.first(f); e = p1.first(f, True); print(n, 'call', s.count, 'first', len(a), 'each colour', len(e))
    print('  call:', sorted(((c['x'], c['y'], round(c['strength'], 1), round(c['steps'], 1)) for c in s.cells), key=lambda c: -c[2]))
    print('  first, strongest:', sorted(((*p, round(v, 1), any(abs(p[0] - 44 - q[0]) < 14 and abs(p[1] + 181 - q[1]) < 14 for q in P)) for p, v in e.items()), key=lambda c: -c[2])[:26])
