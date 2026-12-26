"""Why a veil comes: which plane wins in the dark gap, today and with the rule, at each size; and what that plane holds there.
    python -B gaps.py <subject> <x,y> ...
For each place, over a disc of 12 px: the most frequent winner at each size; then for each winner its green, the share of the disc's px whose noise is a shorter exposure's (over 1.02 of the long one's), and the nearest such px.
First: the most frequent ratio of each kept plane's noise to the injected model, as the rule takes it (of_plane). Under 1 it would weigh a plane below the model."""
from collections import Counter

from scipy import ndimage as nd

from fin import *

READ2, GAIN = 1.7795560359954834, .40400001406669617
name, at = sys.argv[1], [tuple(map(int, p.split(','))) for p in sys.argv[2:]]
_, _, W, H = head(name)['rect']
won = {}
for a in ('today', 'rule'):
    out = OUT / name / 'winner'
    cmd = [PROGRAM, 'window', KEPT[name], '--on', 'processor', '--winner', '--out', out, '--filled-by', head(name)['build'], '--camera', 'ILCE-7CR:100']
    for k, v in NAMES[a].items():
        cmd += ['--set', '%s=%s' % (k, v)]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')} | {'STREHL_CACHE_DIR': str(OUT / 'cache'), 'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
    with render.held('gaps-' + name, 14):
        done = subprocess.run([str(c) for c in cmd], env=env, capture_output=True, text=True, errors='replace')
    assert done.returncode == 0, done.stderr[-1500:]
    w, h, k, won[a] = W, H, 0, []
    while (out / ('winner-%d.i32' % k)).exists():
        won[a].append(np.fromfile(out / ('winner-%d.i32' % k), '<i4').reshape(h, w))
        w, h, k = (w + 1) // 2, (h + 1) // 2, k + 1
own = lambda l: .5 * (READ2 + GAIN * np.maximum(l, 0))
R, F, G_ = [], {}, {}
want = {}
for p in at:
    i, j = (v // 2 for v in where(name, *p))
    want[p] = {}
    for a in won:
        want[p][a] = []
        for k, m in enumerate(won[a]):
            r = max(6 >> k, 1)
            ci, cj = i >> k, j >> k
            want[p][a].append(Counter(m[max(ci - r, 0):ci + r + 1, max(cj - r, 0):cj + r + 1].ravel().tolist()).most_common(1)[0][0])
n = W * H
with open(KEPT[name] / 'planes.bin', 'rb') as f:
    for fr in head(name)['frames']:
        got = []
        for b, listed, _ in (fr['blocks'][1], fr['blocks'][2], fr['blocks'][12]):
            f.seek(b)
            if listed > n:
                v = np.frombuffer(f.read(4 * n), '<f4')
            else:
                raw = f.read(2 * n + 8 * listed)
                v = np.frombuffer(raw, '<u2', n).astype('f4')
                v[np.frombuffer(raw, '<u4', listed, 2 * n)] = np.frombuffer(raw, '<f4', listed, 2 * n + 4 * listed)
            got.append(v.reshape(H, W))
        l, v = .5 * (got[0] + got[1]), got[2]
        q = v / own(l)
        c = np.histogram(q[q < 3], np.arange(0, 3.01, .01))[0]
        R.append(.01 * c.argmax() + .005)
        mine = [p for p in at if any(fr['plane'] in w for w in want[p].values())]
        if mine:
            filled = q > 1.02
            far = 2 * nd.distance_transform_edt(~filled) if filled.any() else np.full(l.shape, 9e9)
            for p in mine:
                i, j = (u // 2 for u in where(name, *p))
                disc = np.hypot(*np.ogrid[-i:H - i, -j:W - j]) <= 6
                F[p, fr['plane']] = 'light %.0f DN, filled %.0f %%, nearest filled px %.0f off' % (np.median(l[disc]), 100 * filled[disc].mean(), far[i, j])
R = np.array(R)
print('%s: the most frequent noise over the model\'s: %.2f to %.2f over %d planes, under 0.98 in %d' % (name, R.min(), R.max(), len(R), (R < .98).sum()))
for p in at:
    print('%s %d,%d, %d px from a side. Winners by size, fine to coarse: today %s | rule %s' % (name, *p, cut_edge(name, *p), want[p]['today'], want[p]['rule']))
    for q in sorted({*want[p]['today'], *want[p]['rule']}):
        if (p, q) in F:
            print('    plane %d: %s' % (q, F[p, q]))
