"""Which plane wins at a place, at each size of detail, with the new rule and today. For the striped glint of the scarab.
    python -B winners.py <subject> <x,y>"""
from fin import *

name, at = sys.argv[1:3]
x, y = map(int, at.split(','))
i, j = (v // 2 for v in where(name, x, y))
_, _, W, H = head(name)['rect']
np.set_printoptions(linewidth=150)
for a in ('today', 'rule'):
    out = OUT / name / 'winner'
    cmd = [PROGRAM, 'window', KEPT[name], '--on', 'processor', '--winner', '--out', out, '--filled-by', head(name)['build'], '--camera', 'ILCE-7CR:100']
    for k, v in NAMES[a].items():
        cmd += ['--set', '%s=%s' % (k, v)]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')} | {'STREHL_CACHE_DIR': str(OUT / 'cache'), 'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
    with render.held('winner-' + name, 14):
        done = subprocess.run([str(c) for c in cmd], env=env, capture_output=True, text=True, errors='replace')
    assert done.returncode == 0, done.stderr[-1500:]
    m = np.fromfile(out / 'light-processor.f32', '<f4').reshape(-1, H, W)
    print(name, a, 'the merge\'s green there, DN (rows of the lying picture):\n', (.5 * (m[1] + m[2]))[i - 6:i + 7, j - 6:j + 7].astype(int))
    w, h = W, H
    for k in range(4):
        f = out / ('winner-%d.i32' % k)
        won = np.fromfile(f, '<i4')
        assert won.size == w * h, (won.size, w, h)
        r = max(6 >> k, 2)
        print('  size %d, winners:\n' % k, won.reshape(h, w)[(i >> k) - r:(i >> k) + r + 1, (j >> k) - r:(j >> k) + r + 1])
        w, h = (w + 1) // 2, (h + 1) // 2
F = {}
for q, v in planes(name):
    F[q] = .5 * (v[1] + v[2])[i - 6:i + 7, j - 6:j + 7]
best = sorted(F, key=lambda q: -F[q][4:9, 4:9].max())[:6]
print('planes brightest there:', {q: int(F[q][4:9, 4:9].max()) for q in best})
print('the sharp plane %d:\n' % best[0], F[best[0]].astype(int))
