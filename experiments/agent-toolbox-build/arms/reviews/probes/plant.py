"""Point 4: faults of the reviewer's put into a real merge, one at a time; which rows of `price` move, and does another row move that should not?"""
from rev import *
import bench, cv2, re
from bench import arms, price
n = sys.argv[1]; w = opened(n).wide; more = dict(filled_by=w.build, camera=None if w.about.get('noise') else 'ILCE-7CR:100')
a = arms(w, {'today': {}}, **more)['today'].light
p0 = price(w, a, a.copy()); d = w._measured['drawn', 40]; x0, y0 = w.where(0, 0); rng = np.random.default_rng(6)
big = sorted((g for g in p0.glints), key=lambda g: -g['before'])[len(p0.glints) // 3]; gi, gj = big['y'] - y0, big['x'] - x0
i, j = np.indices(a.shape[:2]); disc = lambda r, q=(gi, gj): np.hypot(i - q[0], j - q[1]) < r
cells = np.argwhere(p0.judged & (np.asarray(d.top) < 8)); ci, cj = cells[len(cells) // 2] * 40 + 20
dark = d.inside & (d.top < .7) & (a[:d.pair.shape[0] * 40, :d.pair.shape[1] * 40, 1].reshape(d.pair.shape[0], 40, -1, 40).mean((1, 3)) < 60)
A = {}
def put(name, f):
    v = a.copy(); f(v); A[name] = v
put('the same', lambda v: None)
put('ground and all +0.15 DN', lambda v: v.__iadd__(.15))
put('a veil of 80 DN, 60 px, at a plain sharp cell', lambda v: v.__setitem__(np.s_[ci-30:ci+30, cj-30:cj+30], v[ci-30:ci+30, cj-30:cj+30] + .6 * v[ci-30:ci+30, cj-30:cj+30].mean() + 80))
put('a hole: 0.3 of the light, 60 px, there', lambda v: v.__setitem__(np.s_[ci-30:ci+30, cj-30:cj+30], v[ci-30:ci+30, cj-30:cj+30] * .3 - 5))
put('one glint at 0.8', lambda v: v.__setitem__(disc(6), v[disc(6)] * .8))
put('one glint, red 1.3', lambda v: v.__setitem__((disc(6), 0), v[..., 0][disc(6)] * 1.3))
put('one glint, all its light green', lambda v: v.__setitem__((disc(6), 1), v[..., 1][disc(6)] * 1.3))
put('a halo of 1.5 round one glint, 5 to 12 px', lambda v: v.__setitem__(disc(12) & ~disc(5), v[disc(12) & ~disc(5)] * 1.5 + 200))
full = np.zeros(a.shape[:2], bool); full[:dark.shape[0] * 40, :dark.shape[1] * 40] = dark.repeat(40, 0).repeat(40, 1)
var = np.asarray(w._both(len(w.numbers) // 2)[1])
put('grain of half a shot in dark cells', lambda v: v.__setitem__(full, v[full] + (.5 * np.sqrt(var) * rng.standard_normal(var.shape))[full][:, None]))
put('mesh of 4 % round all glints', lambda v: v.__imul__((1 + .04 * (-1.) ** (i + j) * np.isin(cv2.dilate(np.isin(i * 100000 + j, [(g['y'] - y0) * 100000 + g['x'] - x0 for g in p0.glints]).astype('u1'), np.ones((61, 61), 'u1')), 1))[..., None].astype('f4')))
put('all blurred by 0.6 px', lambda v: v.__setitem__(slice(None), cv2.GaussianBlur(v, (0, 0), .6)))
put('a red tint of 5 % everywhere', lambda v: v.__setitem__((..., 0), v[..., 0] * 1.05))
v = price(w, a, A)
print('glint at', big['x'], big['y'], '| plain cell at', x0 + cj, y0 + ci, '| dark cells', int(dark.sum()))
print(repr(v).split('Look at')[0]); print('Look at' + repr(v).split('Look at')[1][:6000])
