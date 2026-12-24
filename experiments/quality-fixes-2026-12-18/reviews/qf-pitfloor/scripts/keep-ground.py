"""The true ground of the beetle's kept window, by the 'grain' outline of ground2.py: the engine's folds, and the replay beside them.    python -B keep-ground.py      (light)
DN of the green. The engine's per-level clamp is the ungated one with its margin of 2 sigma; the form's part 2 is gated and has no margin, and only the replay has it."""
import json
import numpy as np
import own
K = own.OUT + 'keep/'
x, y, w, h = json.load(open('G:/strehl-work/tb3-window/store2/beetle/window.json'))['rect']
g = {'ENGINE today': 'off/light-card', 'ENGINE haze rule': 'haze/light-card', 'ENGINE per-level': 'level/light-processor'}
g = {n: own.pic(np.fromfile(K + 'beetle-%s.f32' % p, '<f4').reshape(12, h, w)) for n, p in g.items()}
z = np.load(K + 'beetle-replay.npz')
g |= {n: z[n][1] for n in z.files}
far = np.load(own.OUT + 'gr/far-grain.npy', mmap_mode='r')[2 * y:2 * (y + h), 2 * x:2 * (x + w)]
far = np.array(far, np.int32)
far[:32], far[-32:], far[:, :32], far[:, -32:] = [0] * 4
R = ((0, 20), (20, 60), (60, 150))
print('beetle, kept window; px: ' + ', '.join('%d to %d: %d' % (a, b, ((far > a) & (far <= b)).sum()) for a, b in R) + ' | mean, median, 99 %, 99.9 %; share up by over 1 DN from the engine today, %')
for n, v in g.items():
    t = ''
    for a, b in R:
        m = (far > a) & (far <= b)
        t += ' | %5.2f %5.2f %5.1f %5.1f; %5.2f' % (v[m].mean(), np.median(v[m]), *np.percentile(v[m], (99, 99.9)), 100 * (v[m] - g['ENGINE today'][m] > 1).mean())
    print('  %-20s%s' % (n, t))
