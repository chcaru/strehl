"""The scarab's new price, my own count on the whole masters.   python -B glints.py <subject>
Fixed before it was run. A glint: a joined patch of px over a quarter of white in green in the FIRST picture, 9 to 2,000 px. Its light: the sum of green over the patch itself, on both pictures
(the first form took the box's edge light off; in crowded places that left nothing on either side, so it was given up); ratio cure / first. WEAK: under half. The other way round (patches of the CURE, ratio first / cure) shows glints that the cure lit: a scene that merely moved
would give both alike. TORN: px of a patch that lost over 80 % while others of the same patch kept over 80 %, over a tenth of the patch each. Must fail: the first picture with every tenth glint cut to a third."""
from lib import *
import tifffile
from scipy import ndimage as nd
n = sys.argv[1]; D = pathlib.Path('G:/strehl-work/qf-pitcard/whole'); A, B = (np.rot90(tifffile.memmap(D / f'{n}-{a}' / 'master.tiff', mode='r')) for a in ('unset', 'cure')); print(n, A.shape, A.dtype)
x0, y0, WW, HH = frame(n); G = lambda a: np.asarray(a[..., 1], 'f4'); a, b = G(A), G(B); top = 1.; print('greatest', a.max(), b.max())
def count(p, q, plant=False):
    lab, k = nd.label(p > .25 * top); box = nd.find_objects(lab); size = np.bincount(lab.ravel(), minlength=k + 1); out = []
    for i in range(1, k + 1):
        if not 9 <= size[i] <= 2000: continue
        s = tuple(slice(max(t.start - 4, 0), t.stop + 4) for t in box[i - 1]); u, v, m = p[s], q[s], lab[s] == i; v = v / 3 if plant and i % 10 == 0 else v; f = v[m] / np.maximum(u[m], 1e-9)
        out.append((v[m].sum() / u[m].sum(), min((f < .2).mean(), (f > .8).mean()) > .1, box[i - 1][1].start, box[i - 1][0].start, size[i], u.max(), v[m].max()))
    return np.array(out)
for what, r in (('cure over first', count(a, b)), ('first over cure', count(b, a)), ('must fail', count(a, a, True))):
    w = r[r[:, 0] < .5]; print('%s: %d glints, middle ratio %.3f, 1 %% point %.2f, under half %d, over twice %d, torn %d' % (what, len(r), np.median(r[:, 0]), np.percentile(r[:, 0], 1), len(w), (r[:, 0] > 2).sum(), r[:, 1].sum()))
    if what != 'must fail': [print('    x,y %d,%d  %d px  light %.2f  peak %.0f to %.0f %s' % (q[2], q[3], q[4], q[0], q[5] * 14848, q[6] * 14848, 'torn' if q[1] else '')) for q in w[np.argsort(w[:, 0])][:14]]
