"""The review's two counts on the WHOLE renders, and what a whole pair can say without its shots.
    python -B mine.py whole-counts <subject> cells       extent.py and cost.py as they are: the same cells and the same shots, but the light is
                                                         that of the whole masters; 'today' is the pair's own first picture. Beside it the finished windows
    python -B mine.py whole-counts <subject> all         every cell of the picture, no shots: light added, light taken, drawing back, drawing gone
RULE of `all`, fixed before it was run. Cells of 40 px on the window's grid, colours of the camera in DN. ADDED: over 15 % of the cell some colour, blurred by
4 px, lies over the other picture's by over a quarter and 10 DN (cost.py's numbers); TAKEN: the other way round. BACK: the green detail of extent.py is
over 3 times the noise's in the cure, and the first picture holds under half of it (slope); GONE: the other way round. In the kept window the shots say
what such a cell was. Must fail: a pair of one picture with itself gives 0 four times; its middle 20 px lit by half and 20 DN gives ADDED nearly everywhere lit."""
import json
import os
import pathlib
import runpy
import shutil
import sys
import cv2
import numpy as np
import tifffile
name, what = sys.argv[1:3]
MINE, REVIEW = pathlib.Path(os.environ['PITCARD']), pathlib.Path(os.environ['REVIEW'])
sys.path.insert(0, str(REVIEW))
import lib                                                                      # noqa: E402
ARM = os.environ.get('CURE_ARM', 'cure')                                        # `cure3`: the scarab's cure with the glint limit at 3
OUT, M = MINE / ('review-whole' + ARM[4:]), lib.matrix(name)
BACK = np.linalg.inv(M.astype('f8')).astype('f4')
WINDOW = {'dragonfly': ('today', 'reviewed'), 'beetle': ('haze', 'pits-from-1'), 'scarab': ('haze', 'reviewed')}[name]
master = {a: np.rot90(tifffile.memmap(MINE / 'whole' / ('%s-%s' % (name, ARM if a == 'cure' else a)) / 'master.tiff', mode='r')) for a in ('unset', 'cure')}
camera = lambda v: np.ascontiguousarray(v, dtype='f4') @ BACK
x0, y0, WW, HH = lib.frame(name)
inner = np.s_[y0 + 256:y0 + HH - 256, x0 + 256:x0 + WW - 256]


def light(n, arm):
    if arm.startswith('window '):
        return camera(np.load(MINE / 'out' / n / ('finished-%s.npy' % WINDOW[arm == 'window cure']), mmap_mode='r'))
    return camera(master['cure' if arm == 'cure' else 'unset'][inner])


if what == 'cells':
    a, b = light(name, 'window unset'), np.load(MINE / 'out' / name / (WINDOW[0] + '.npy'), mmap_mode='r')
    print('camera colours again: the finished window over its merge, median of each colour', np.round([np.median(a[::7, ::7, c] / np.maximum(b[::7, ::7, c], 20.)) for c in range(3)], 3))
    for arm in ('unset', 'cure'):
        u, v = np.asarray(master[arm][inner]), np.load(MINE / 'out' / name / ('finished-%s.npy' % WINDOW[arm == 'cure']), mmap_mode='r')
        d = np.abs(u - v).max(-1) * 14848
        print('whole %-5s against the finished window: %.3f %% of px over 1 DN apart, %.3f %% over 10 DN; median %.4f DN' % (arm, 100 * (d > 1).mean(), 100 * (d > 10).mean(), np.median(d)))
    del a, u, v, d
    lib.OUT, lib.arm = OUT, light
    (OUT / name).mkdir(parents=True, exist_ok=True)
    if not (OUT / name / 'extent.npz').exists():
        shutil.copy2(MINE / 'review' / name / 'extent.npz', OUT / name / 'extent.npz')
    for script in ('extent', 'cost'):
        sys.argv = [script + '.py', name, 'cure', 'window unset', 'window cure']
        runpy.run_path(str(REVIEW / (script + '.py')), run_name='__main__')
    raise SystemExit

Z, P = 40, 24
GX, GY = (x0 + 13) % Z, (y0 + 13) % Z                                         # the window's own cells, carried on over the picture
gb = lambda a, s: cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE)
band = lambda g: gb(g, .8) - gb(g, 2.5)
r = np.random.default_rng(3).standard_normal((512, 512)).astype('f4')
LEFT = float(band(r)[40:-40, 40:-40].std())
H, W = master['unset'].shape[:2]
ny, nx = (H - GY) // Z, (W - GX) // Z


def row_of(j, plant=None):
    """What one row of cells says: added, taken, back, gone, and its light."""
    y = GY + j * Z
    lo = max(y - P, 0)
    v = {a: camera(master[a][lo:min(y + Z + P, H)]) for a in master}
    if plant:
        v['cure'] = v['unset'].copy()
        if plant == 'lit':
            q = v['cure'][y - lo + 10:y - lo + 30, GX:GX + nx * Z].reshape(20, nx, Z, 3)
            q[:, :, 10:30] = q[:, :, 10:30] * 1.5 + 20
    cells = lambda a: a[y - lo:y - lo + Z, GX:GX + nx * Z].reshape(Z, nx, Z, -1).swapaxes(0, 1).reshape(nx, Z * Z, -1)
    s = {a: cells(gb(v[a], 4.)) for a in v}
    more = lambda a, b: (s[a] > s[b] * 1.25 + 10).any(-1).mean(-1)
    l = 1.8 + .4 * np.maximum((cells(gb(v['unset'][..., 1], 3.)) + cells(gb(v['cure'][..., 1], 3.))) / 2, 0)[..., 0]
    f = {a: cells(band(v[a][..., 1]))[..., 0] for a in v}
    top = {a: np.sqrt((f[a] ** 2 / l).mean(-1)) / LEFT for a in v}
    slope = lambda a, b: (f[a] * f[b] / l).sum(-1) / np.maximum((f[b] ** 2 / l).sum(-1), 1e-9)     # how much of b's drawing a holds
    return more('cure', 'unset'), more('unset', 'cure'), np.where(top['cure'] > 3, slope('unset', 'cure'), 9), np.where(top['unset'] > 3, slope('cure', 'unset'), 9), np.median(s['unset'][..., 1], -1)


def say(t, a):
    print('%-9s of %d cells, %d lit over 20 DN: added %d, taken %d, drawing back %d, drawing gone %d' % (t, a[0].size, (a[4] > 20).sum(), (a[0] > .15).sum(), (a[1] > .15).sum(), (a[2] < .5).sum(), (a[3] < .5).sum()), flush=True)


some = range(0, ny, 9)
for plant in ('itself', 'lit'):
    say(plant, np.stack([row_of(j, plant) for j in some], 1))
A = np.stack([row_of(j) for j in range(ny)], 1)
say('the pair', A)
OUT.mkdir(exist_ok=True)
np.save(OUT / ('all-%s.npy' % name), A)
flags = {'added': A[0] > .15, 'taken': A[1] > .15, 'back': A[2] < .5, 'gone': A[3] < .5}
cx, cy = np.meshgrid(GX + np.arange(nx) * Z + Z // 2, GY + np.arange(ny) * Z + Z // 2)
z, c = np.load(OUT / name / 'extent-1.npz'), np.load(OUT / name / 'cost-1.npz')
iy, ix = (z['y'] - GY) // Z, (z['x'] - GX) // Z
F = {k: v[np.clip(iy, 0, ny - 1), np.clip(ix, 0, nx - 1)] for k, v in flags.items()}
S, R = z['strong'] & z['inside'], z['real'] & z['inside']
od = {k: c[k] > .15 for k in ('today_o', 'today_d', 'cure_o', 'cure_d')}
print('what such a cell was, by the shots, in the window (%d cells):' % S.sum())
for k in ('added', 'taken'):
    q = S & F[k]
    print('   %-5s %4d: of them new false light %d, too dark before and not now %d, false light gone %d, new too dark %d, neither %d' % (k, q.sum(), (q & od['cure_o'] & ~od['today_o']).sum(),
          (q & od['today_d'] & ~od['cure_d']).sum(), (q & od['today_o'] & ~od['cure_o']).sum(), (q & od['cure_d'] & ~od['today_d']).sum(),
          (q & (od['cure_o'] == od['today_o']) & (od['cure_d'] == od['today_d'])).sum()))
for k, (a, b) in {'back': ('today', 'cure'), 'gone': ('cure', 'today')}.items():
    q = R & F[k]
    print('   drawing %-4s %4d real cells: %d were under half and are now over, by the shots' % (k, q.sum(), (q & (z[a] < .5) & (z[b] >= .5)).sum()) if k == 'back' else
          '   drawing %-4s %4d real cells: %d were over half and are now under, by the shots' % (k, q.sum(), (q & (z['today'] >= .5) & (z['cure'] < .5)).sum()))
out = ~((cx > x0) & (cx < x0 + WW) & (cy > y0) & (cy < y0 + HH))
print('outside the window: ' + ', '.join('%s %d' % (k, (v & out).sum()) for k, v in flags.items()))
print('strongest there: ' + json.dumps({k: [[int(cx[p]), int(cy[p])] for p in zip(*np.unravel_index(np.argsort(np.where(out, -A[i] if i < 2 else A[i], 9), axis=None)[:12], cx.shape))] for i, k in enumerate(flags)}))
