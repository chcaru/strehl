"""Line C2 from the engine's own planes, joined with STREHL_HIGHLIGHT_EDGE=colour, and the engine against the numpy form.
    python -B built.py <folder>:<plane> ...        folders of join.py, joined with `colour`"""
from forms import *

OWN = 'G:/strehl-work/qf-joinblack/out/'
total = np.zeros(2, int)
for a in sys.argv[1:]:
    f, k = a.split(':')
    P = Place(f, int(k))
    v = np.fromfile(OWN + '%s/joined-%s.f32' % (f, k), '<f4').reshape(P.shape).astype(float)
    base = np.fromfile(OWN + '%s/base-%s.f32' % (f, k), '<f4').reshape(P.shape).astype(float)
    at = (ramp(P.window) > 0) & (P.sixteen_own < LO)
    off = at & (np.abs(v - base) > 4 * noise(base))
    d = np.abs(v - told_apart(P))
    under, over = P.lineA(v)
    total += [off.sum(), at.sum()]
    print('%s: line C2 %.2f %% within (%d of %d off); against numpy: over 1 DN at %d of %d changed sites, median %.3f, most %.2f DN; dark faults %d, bright %d' % (
        a, 100 - 100 * off.sum() / max(at.sum(), 1), off.sum(), at.sum(), (d > 1).sum(), (ramp(P.window) > 0).sum(), np.median(d[ramp(P.window) > 0]), d.max(), under.sum(), over.sum()), flush=True)
print('LINE C2 together %.2f %% within (%d of %d off)' % (100 - 100 * total[0] / total[1], *total))
