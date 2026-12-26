"""Where the +0.15 DN on the scarab's bare ground comes from: by colour, by size of the detail, and against the least and the mean of the planes.
    python -B mine.py blue scarab <arm> ..."""
from common import *
from folds import folder, slug
from bench.replay import gaussian, expand
name, *arms = sys.argv[1:]
f = folder(name)
x0, y0, _, _ = corner(opened(name).wide)
x, y = {'scarab': (4798, 5299), 'beetle': (5310, 2913)}[name]
i, j, m, h = y - y0 - 256, x - x0 - 256, 55, 90
s = np.s_[i - h:i + h, j - m:j + m]
t = np.load(f / 'today.npy')
lo = np.load(f / 'low.npy')
print(name, 'ground, today by colour', t[s].mean((0, 1)).round(2), 'the least of all planes', lo[s].mean((0, 1)).round(2), 'px at the least', (t <= lo)[s].mean((0, 1)).round(3))
free = np.load(f / 'no-clamp.npy') if (f / 'no-clamp.npy').exists() else t
print('  today without the last clamp', free[s].mean((0, 1)).round(2))
for a in arms:
    v = np.load(f / (slug(a) + '.npy'))
    d = v - t
    print('%-14s mean change %s; px at the least %s' % (a, d[s].mean((0, 1)).round(3), (v <= lo)[s].mean((0, 1)).round(3)))
    for c, colour in enumerate(('red', 'green', 'blue')):
        g = gaussian(np.ascontiguousarray(d[..., c]), 8)
        parts, up = [], []
        for k in range(8, -1, -1):                                              # what each size of the change adds to the mean over the ground
            b = g[k] - (expand(g[k + 1], g[k].shape) if k < 8 else 0)
            for n in range(k, 0, -1):
                b = expand(b, g[n - 1].shape)
            parts.append('%d px %+.3f' % (2 ** k, b[s].mean()))
        print('    %-5s by size: %s' % (colour, ', '.join(parts)))
