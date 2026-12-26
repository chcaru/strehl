"""The places of the record's tables on the WHOLE renders: the first picture of a pair and the cure, against the shots of the kept window.
    python -B mine.py whole-places <subject>
TWELVE: strength and likeness of fine green detail against the sharp plane, 48 px, moved up to 3 px (twelve.py). HUNTED: share of a 64 px square
over the brightest or under the darkest of the 11 planes round the sharp one (hunted.py). RIM: the glint's ring over and under them (rims.py).
The light is the master's, brought back to the camera's colours. Must fail: the first picture with its middle 16 px lit by half and 10 DN."""
import cv2
import tifffile
from common import *
from scipy import ndimage as nd
name = sys.argv[1]
BACK = np.linalg.inv(np.load('G:/strehl-work/qf-review-joinblack/r4/matrix-%s.npy' % name))
A = {a: np.rot90(tifffile.memmap(G / 'whole' / ('%s-%s' % (name, os.environ.get('CURE_ARM', 'cure') if a == 'cure' else a)) / 'master.tiff', mode='r')) for a in ('unset', 'cure')}
light = lambda a, x, y, h: (np.asarray(A[a][y - h:y + h, x - h:x + h], 'f8') @ BACK).astype('f4')
w = opened(name).wide
x0, y0, W, H = corner(w)
b = lambda a, s: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), s, borderType=cv2.BORDER_REPLICATE)
narrow = lambda a: b(a, .8) - b(a, 3)
TWELVE = {(4276, 4444): 134, (3950, 3940): 142, (4137, 4517): 140, (4484, 5320): 124, (4371, 4937): 131, (3990, 4785): 144, (4190, 5240): 138, (4290, 4640): 134,
          (3960, 4561): 142, (3889, 5698): 142, (4866, 4974): 91, (4500, 4720): 126} if name == 'scarab' else {(2960, 3570): 0} if name == 'dragonfly' else {}
HUNTED = {'dragonfly': {(2628, 2984): 73, (1824, 3471): 69, (2212, 4552): 64, (3163, 5371): 73, (2843, 3018): 102, (2828, 3200): 101, (2778, 3037): 0, (2797, 3015): 0,
                        (2874, 3578): 0, (2869, 3489): 0, (2329, 5289): 0, (3130, 3520): 0, (3330, 5000): 0},
          'scarab': {(5025, 5356): 0, (4989, 5615): 0, (4137, 4517): 140, (4257, 5309): 0},
          'beetle': {(3603, 3811): 0, (3759, 3168): 100, (4208, 3504): 0, (4336, 3152): 0, (4288, 4104): 0, (5198, 3032): 0, (4953, 3593): 0, (4193, 3913): 0, (4025, 3593): 0}}[name]
RIM = {'scarab': {(4320, 4863): 134, (4454, 4786): 128, (4488, 4631): 124, (4275, 5312): 0}, 'dragonfly': {(3089, 4084): 0}, 'beetle': {}}[name]
places = {**{p: 48 for p in HUNTED}, **{p: 48 for p in TWELVE}, **{p: 48 for p in RIM}}
cube = {p: [] for p in places}
for k in range(len(w.frames)):
    v = w.planes[k]
    for (x, y) in places:
        t, l = max(y - 48, y0), max(x - 48, x0)
        cube[x, y].append(np.array(v[t - y0:y + 48 - y0, l - x0:x + 48 - x0], 'f4'))


def keen(p):
    """The plane with most detail of 1 to 4 px over its noise at the middle."""
    return int(np.argmax([fine(band(v[..., 1].astype('f8'))[24:-24, 24:-24]) / noise(np.median(v[24:-24, 24:-24, 1])) for v in cube[p]]))


for (x, y), n in TWELVE.items():
    k = w.numbers.index(n) if n else keen((x, y))
    p = cube[x, y][k][..., 1]
    said = []
    for a in A:
        v = light(a, x, y, 48)[96 - p.shape[0]:, 96 - p.shape[1]:, 1]
        f, g, c = narrow(v)[24:-24, 24:-24], narrow(p), []
        for i in range(-3, 4):
            for j in range(-3, 4):
                z = g[24 + i:g.shape[0] - 24 + i, 24 + j:g.shape[1] - 24 + j]
                c.append((np.corrcoef(f.ravel(), z.ravel())[0, 1], f.std() / z.std()))
        said.append('%s %.2f/%.2f' % (a, *max(c)[::-1]))
    print('detail %d,%d plane %d, strength/likeness: %s' % (x, y, w.numbers[k], ', '.join(said)))
soft = lambda a: np.stack([nd.gaussian_filter(a[..., c], 2.) for c in range(3)], -1)[16:-16, 16:-16]
for (x, y), n in HUNTED.items():
    c = cube[x, y]
    k = w.numbers.index(n) if n else keen((x, y))
    near = np.array([soft(v) for v in c[max(k - 5, 0):k + 6]])
    hi, lo = near.max(0), near.min(0)
    said = []
    for a in ('unset', 'cure', 'must fail'):
        v = light('unset' if a == 'must fail' else a, x, y, 48)
        if a == 'must fail':
            v[40:56, 40:56] = v[40:56, 40:56] * 1.5 + 10
        s = soft(v)
        said.append('%s %.1f/%.1f, %s DN' % (a, 100 * (s > hi * 1.25 + 5).any(-1).mean(), 100 * (s < lo * .75 - 5).any(-1).mean(), s.mean((0, 1)).round(0).astype(int)))
    print('light %d,%d plane %d (%s DN), too light/too dark %%: %s' % (x, y, w.numbers[k], soft(c[k]).mean((0, 1)).round(0).astype(int), ' | '.join(said)))
yy, xx = np.indices((96, 96)) - 48
for (x, y), n in RIM.items():
    c = np.array(cube[x, y])[..., 1]
    k = w.numbers.index(n) if n else int(np.argmax([(narrow(v)[36:60, 36:60] ** 2).mean() for v in c]))
    near, plane = c[max(k - 5, 0):k + 6], c[k]
    core = plane > .5 * plane[45:52, 45:52].max()
    ring = (nd.distance_transform_edt(~core) > 3) & (np.hypot(yy, xx) <= 19)
    print('rim %d,%d plane %d: %s' % (x, y, w.numbers[k], ' | '.join('%s +%.1f -%.1f %%' % (a, *(100 * np.maximum(d, 0)[ring].mean() / max(plane[ring].mean(), 1) for v in (light(a, x, y, 48)[..., 1],)
                                                                    for d in (v - near.max(0), near.min(0) - v))) for a in A)))
