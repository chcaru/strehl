"""Line E for the new form: sites that the shorter exposure does not touch must be the long exposure's own bits. Must fail: the sites that it does touch, told to be untouched.
    python -B untouched.py <folder>:<plane> ...        as built.py"""
from forms import *

OWN, sums = 'G:/strehl-work/qf-joinblack/out/', np.zeros(4, int)
for a in sys.argv[1:]:
    f, k = a.split(':')
    P = Place(f, int(k))
    v, base = (np.fromfile(OWN + '%s/%s-%s.f32' % (f, n, k), '<f4').reshape(P.shape) for n in ('joined', 'base'))
    at = ramp(P.window) == 0
    row = np.array([(v != base)[at].sum(), at.sum(), (v != base)[~at].sum(), (~at).sum()])
    sums += row
    print(a, 'untouched sites changed: %d of %d | must fail, the touched ones: %d of %d' % tuple(row))
print('together: %d of %d | %d of %d' % tuple(sums))
