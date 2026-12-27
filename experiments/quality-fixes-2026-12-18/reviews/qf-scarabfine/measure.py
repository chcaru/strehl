"""My measure on the whole renders' finished masters and its controls: python -B measure.py <window>
The master's own colours are taken to the camera's by the lane's kept matrix (read only)."""
from rv import *
import tifffile
name = sys.argv[1]
WHOLE = pathlib.Path('G:/strehl-work/qf-pitcard/whole')
sub = name.split('-')[0]
d = np.load(R / 'out' / f'pairs-{name}.npz')
floor = 0.0
use = (d['best'] > .5) & (d['alike'] > .9) & (d['rim'] < .25)
g, w = Grid(name), wide(name)
bend = J._steady(w)
A, B = spectra(d['p_a']), spectra(d['p_b'])
r = np.random.default_rng(7)
print('##', name, 'cells', int(use.sum()), '| wave, px:', ' '.join(f'{1/F[k+1]:.1f}-{1/F[k]:.1f}' for k in range(len(F) - 1)))


def row(label, p):
    m, t, _ = strength(spectra(p), A, B, use)
    print(f'{label:<34} middle', ' '.join(f'{x:5.2f}' for x in m), ' | together', ' '.join(f'{x:5.2f}' for x in t), flush=True)


mean = (d['p_a'] + d['p_b']) / 2
row('flat, and grain of a shot', np.float32(20 + r.standard_normal(mean.shape)))
row('one shot alone', d['p_a'])
row('mean of the two', mean)
row('plane before and behind, mean', (d['p_before'] + d['p_behind']) / 2)
soft = lambda p, s: np.stack([blur(q, s) for q in p])
row('mean of the two, blurred 0.7', soft(mean, .7))
row('mean of the two, drawn 1.10', mean + .10 * (mean - soft(mean, 6)))
row('mean, and grain of a whole shot', mean + np.float32(r.standard_normal(mean.shape)))
row('the next cell', np.roll(mean, 1, 0))
S = J._photograph(WHOLE / f'{sub}-unset' / 'master.tiff')
back = np.load(f'G:/strehl-work/qf-scarabfine/out/back-{sub}.npy')
x0, y0 = w.where(0, 0)
h, wd = w.shape
for arm in ('unset', 'cure', 'cure3'):
    f = WHOLE / f'{sub}-{arm}' / 'master.tiff'
    if f.exists():
        up = np.rot90(J.ph.opened(f), S.turn)[y0:y0 + h, x0:x0 + wd]
        green = bend(np.float32(np.asarray(up, np.float32) @ back[:, 1]))
        row('master ' + arm, g.cut(green))
        if arm == 'unset':
            row('master, and grain of a shot', g.cut(green) + np.float32(r.standard_normal(mean.shape)))
row('own merge of the window', g.cut(bend(np.ascontiguousarray(w.whole)[..., 1])))
np.save(R / 'out' / f'use-{name}.npy', use)
