"""Is the lane's way back from the master's colours to the camera's exact? The plain finish (no layer, no restoration) of my own merge of today against that
merge. The master cannot hold a colour outside its own: such px are held at 0, and a fit over them is bent."""
from rv import *
name = 'scarab-3'; w = inner(name); a = np.load(R / 'out' / f'{name}-merge-today.npy')
with render.held('review scarabfine colours', need=14):
    p = bench.finish(w, {'STREHL_GLINT_LAYER': 'off', 'STREHL_GLINT_LAYER_RING': 'layer'}, light=a, measured=R / 'out' / 'numbers-scarab-off.json', filled_by=w.build).light
np.save(R / 'out' / 'plain-scarab-3.npy', p)
q = a.reshape(-1, 3)[::11].astype(float); r = p.reshape(-1, 3)[::11].astype(float)
print('px held at 0 in red, green, blue:', (r <= 1e-9).mean(0).round(4), ' under 0:', (r < 0).mean(0).round(4), 'light range', r.min(0), r.max(0))
ok = (r > 1e-6).all(1) & (q.max(1) < 8000)
for _ in range(3):
    m = np.linalg.lstsq(q[ok], r[ok], rcond=None)[0]; e = np.abs(q @ m - r).max(1); ok &= e < np.quantile(e[ok], .98)
back = np.linalg.inv(m); print('forward', m, 'back', back, sep='\n'); print('forward miss, of the light: middle', np.median(e[ok] / r[ok].max(1)), ' px that miss by over 1 %:', (e > .01 * r.max(1)).mean())
lane = np.load('G:/strehl-work/qf-scarabfine/out/back-scarab.npy')
for n, b in (('mine by inverse', back), ('the lane', lane)):
    d = r @ b - q; print(n, 'green off by, share of the light: middle', np.median(np.abs(d[:, 1]) / np.maximum(q[:, 1], 5)).round(4), 'a tenth over', np.quantile(np.abs(d[:, 1]) / np.maximum(q[:, 1], 5), .9).round(4), 'a hundredth over', np.quantile(np.abs(d[:, 1]) / np.maximum(q[:, 1], 5), .99).round(4), '| red, blue middle', np.median(np.abs(d[:, [0, 2]]) / np.maximum(q[:, [0, 2]], 5), 0).round(4))
np.save(R / 'out' / 'forward-scarab.npy', m.astype(np.float32))
