"""The places of the second defect hunt (qf-hunt2.md) under this lane's arms: how much of a square of 64 px is light that no shot near the
sharp one has, and a sheet to look at. RULE, that of falselight.py but finer: each colour blurred by 2 px; TOO LIGHT over the brightest of the
11 planes round the sharp one by a quarter and 5 DN, TOO DARK under the darkest by as much. The sharp plane: the hunt's own where
it names one, else most detail of 1 to 4 px over its noise. Must-fail: today's merge with its middle 16 px lit by half and 10 DN.
    python -B mine.py hunted <subject> <arm> ..."""
import cv2
from common import *
from folds import folder, slug
from scipy import ndimage as nd
PLACES = {'dragonfly': {'ball 2628,2984': 73, 'ball 1824,3471': 69, 'fails 2212,4552': 64, 'fails 3163,5371': 73, 'facet 2843,3018': 102, 'facet 2828,3200': 101,
                        'red 2778,3037': 0, 'new red 2797,3015': 0, 'new veins 2874,3578': 0, 'notch 2836,3009': 0, 'green 2869,3489': 0, 'haze 2329,5289': 0, 'met 3130,3520': 0},
          'scarab': {'violet 5025,5356': 0, 'violet hair 4989,5615': 0, 'met 4137,4517': 140}, 'beetle': {'red 3603,3811': 0, 'fog 3759,3168': 100, 'veil 4208,3504': 0, 'veil 4336,3152': 0, 'worse 4288,4104': 0}}
name, *arms = sys.argv[1:]
WHOLE = arms[0] == 'whole'                                                      # the folds of wholes.py, and only the place it was made for
arms = arms[WHOLE:]
f, w, H = folder(name), opened(name).wide, 48
x0, y0, W, h_ = corner(w)
arms = [a for a in arms if (f / (('all-' if WHOLE else '') + slug(a) + '.npy')).exists()]
at = {p: tuple(map(int, p.split()[-1].split(','))) for p in PLACES[name] if not WHOLE or '1824,3471' in p}
crop = lambda a, x, y, off=0: np.ascontiguousarray(a[y - y0 - off - H:y - y0 - off + H, x - x0 - off - H:x - x0 - off + H]).astype(np.float32)
soft = lambda a: np.stack([nd.gaussian_filter(a[..., c], 2.) for c in range(3)], -1)[16:-16, 16:-16]
cubes = {p: [] for p in at}
for k in range(len(w.frames)):
    v = w.planes[k]
    for p, (x, y) in at.items():
        cubes[p].append(crop(v, x, y))
A = {a: np.load(f / (('all-' if WHOLE else '') + slug(a) + '.npy'), mmap_mode='r') for a in arms}
rows = []
for p, (x, y) in at.items():
    c = cubes[p]
    keen = [fine(band(v[..., 1].astype(np.float64))[24:-24, 24:-24]) / noise(np.median(v[24:-24, 24:-24, 1])) for v in c]
    k = w.numbers.index(PLACES[name][p]) if PLACES[name][p] else int(np.argmax(keen))
    near = np.array([soft(v) for v in c[max(k - 5, 0):k + 6]])
    hi, lo = near.max(0), near.min(0)
    print('%s, sharp plane %d (%.1f times its noise), its light %s' % (p, w.numbers[k], keen[k], soft(c[k]).mean((0, 1)).round(1)))
    shown = [c[k]]
    if min(x - x0, y - y0) < (0 if WHOLE else 256) + H:
        print('   too near the cut edge for these folds')
        continue
    for a in (*arms, 'must fail'):
        v = crop(A['today' if a == 'must fail' else a], x, y, 0 if WHOLE else 256)
        if a == 'must fail':
            v[H - 8:H + 8, H - 8:H + 8] = v[H - 8:H + 8, H - 8:H + 8] * 1.5 + 10
        s = soft(v)
        over, under = (s > hi * 1.25 + 5), (s < lo * .75 - 5)
        print('   %-14s too light %4.1f %%, too dark %4.1f %% (red %.0f, green %.0f, blue %.0f); light %s' % (
            a, 100 * over.any(-1).mean(), 100 * under.any(-1).mean(), *(100 * under[..., q].mean() for q in range(3)), s.mean((0, 1)).round(1)))
        if a != 'must fail':
            shown.append(v)
    top = float(np.clip(np.percentile(np.stack(shown) * (2, 1, 1.6), 98), 40, 4000))
    draw = lambda v: (255 * np.clip(v * (2, 1, 1.6) / top, 0, 1) ** (1 / 2.2)).astype(np.uint8).repeat(3, 0).repeat(3, 1)
    rows.append(np.concatenate([np.pad(draw(v), ((0, 6), (0, 6), (0, 0)), constant_values=90) for v in shown], 1))
for s in range(0, len(rows), 4):
    cv2.imwrite(str(f / (('whole-' if WHOLE else '') + 'hunted-%d.png' % (s // 4 + 1))), np.concatenate(rows[s:s + 4])[..., ::-1])
print('columns: the sharp plane,', ', '.join(arms))
