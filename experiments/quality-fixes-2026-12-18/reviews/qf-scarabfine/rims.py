"""The finished master of today: cells with and without the rims of blurred light, and with a pair at better or worse focus (the pair one further out is
weaker by how much: a coarse step makes the reference soft)."""
from rv import *
for name in ('scarab-1', 'scarab-2', 'scarab-3'):
    d = np.load(R / 'out' / f'pairs-{name}.npz'); g, w = Grid(name), wide(name); bend = J._steady(w)
    S = J._photograph(pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-unset/master.tiff')); x0, y0 = w.where(0, 0); h, wd = w.shape
    up = np.rot90(J.ph.opened('G:/strehl-work/qf-pitcard/whole/scarab-unset/master.tiff'), S.turn)[y0:y0 + h, x0:x0 + wd]
    P = spectra(g.cut(bend(np.float32(np.asarray(up, np.float32) @ np.load('G:/strehl-work/qf-scarabfine/out/back-scarab.npy')[:, 1])))); A, B = spectra(d['p_a']), spectra(d['p_b'])
    real = (d['best'] > .5) & (d['alike'] > .9); i = np.arange(g.n); filled = np.maximum(d['clip'][d['pair'], i], d['clip'][d['pair'] + 1, i])
    for label, use in (('all real cells', real), ('without rims', real & (d['rim'] < .25)), ('rims alone', real & (d['rim'] >= .25)), ('no rim, no clipped px in the pair', real & (d['rim'] < .25) & (filled == 0)), ('no rim, clipped px in the pair', real & (d['rim'] < .25) & (filled > 0))):
        m, t, _ = strength(P, A, B, use); print(f'{name} {label:<36}{int(use.sum()):>5} middle', ' '.join(f'{x:5.2f}' for x in m), '| together', ' '.join(f'{x:5.2f}' for x in t), flush=True)
