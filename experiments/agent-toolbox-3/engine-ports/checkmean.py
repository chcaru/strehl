"""Does `share` do what it says? The replay of programs/check-mean.wgsl beside the same mean worked out in numpy from the
kept window; and how far the edge of programs/check-edge.wgsl reaches.   python -B checkmean.py"""
import json
import numpy as np
G = 'G:/strehl-work/tb3-engine-ports/'
order = json.load(open(G + 'tap.json'))['planes']
tap = np.memmap(G + 'tap.f32', '<f4', 'r', shape=(len(order), 12, 768, 768))
got = np.fromfile(G + 'win/check-mean.f32', '<f4').reshape(12, 768, 768)
w = {p: 20 * np.exp(-.5 * ((p - 60) / 1.5) ** 2) for p in range(58, 63)}
want = sum(w[p] * np.asarray(tap[order.index(p)], 'f8') for p in w) / sum(w.values())
d = np.abs(got - want)
print('mean light %.1f DN; difference: median %.4f, 99 %% %.4f, largest %.3f DN' % (want.mean(), np.median(d), np.percentile(d, 99), d.max()))
print('by plane, median:', np.round(np.median(d, axis=(1, 2)), 4))
wrong = np.abs(got - np.asarray(tap[order.index(90)], 'f8'))
print('placebo (against plane 90): median %.3f' % np.median(wrong))
e = np.fromfile(G + 'win/check-edge.f32', '<f4').reshape(12, 768, 768)
a, b = (np.asarray(tap[order.index(p)], 'f8') for p in (30, 90))
for x in (0, 100, 200, 300, 350, 380, 387, 420, 500, 600, 700):
    print(x, 'median |to plane 30| %.2f  |to plane 90| %.2f' % tuple(np.median(np.abs(e[1, :, x:x + 8] - v[1, :, x:x + 8])) for v in (a, b)))
