"""Done-line 1: the torn glint of the first uses. python -B glint.py [radius]

First the two inputs that must fail, then the one call. All in the merge, in the camera's green, sensor steps."""
from setup import *                                                             # noqa: F403
X, Y, R, PLANE = 4137, 4517, float(sys.argv[1]) if len(sys.argv) > 1 else 24., 140
w = window(KEPT / SCARAB[0], at=(X, Y), size=400)
shot = w.planes[w.numbers.index(PLANE)]


def told(name, a, part):
    """The lines a and b of the done-lines."""
    v = getattr(a, 'light', a)
    q = drawing(w, a, cell=20).at(X, Y, size=60, plane=PLANE)
    a_, b_ = float((v[..., 1] * part).sum() / (shot[..., 1] * part).sum()), (q['kept'], q['alike'])
    ok = .85 <= a_ <= 1.15, b_[0] >= .8 and b_[1] >= .9
    print(f'{name}: a {a_:.3f} {"holds" if ok[0] else "FAILS"}; b kept {b_[0]}, alike {b_[1]} {"holds" if ok[1] else "FAILS"}', flush=True)
    return all(ok)


with card('the torn glint'):
    today = fold(w, filled_by=w.build)
    a = fold(w, inside=(X, Y, R), filled_by=w.build)
    wrong = fold(w, inside=(X, Y, R), planes=range(116, 121), into=today, filled_by=w.build)
    near = fold(w, planes=a.near[0].planes, filled_by=w.build)
part = a.laid > .5
print('must fail:')
assert not told('  the merge of today', today, part) and not told('  the same place of planes 116 to 120', wrong, part)
print(f'the call, r={R:g}:', a, a.near)
told('  mended', a, part)
for glint in (2000, 60000):
    s = seam(a, a.laid, near, glint=glint)
    print(f'  c with glint={glint}: {len(s.step)} pieces judged, {s.dropped} left out; step {np.median(s.step) if len(s.step) else np.nan:.4f} beside {np.median(s.beside) if len(s.beside) else np.nan:.4f}')
    print('   ', s)
i, j = np.indices(w.shape)
x0, y0 = w.where(0, 0)
far = np.hypot(i + y0 - Y, j + x0 - X) > R + 4
print('  d values that differ beyond:', int((a.light != today.light)[far].sum()))
np.savez(OUT / 'glint.npz', today=today.light, mended=a.light, wrong=wrong.light, near=near.light, laid=a.laid, shot=shot)
