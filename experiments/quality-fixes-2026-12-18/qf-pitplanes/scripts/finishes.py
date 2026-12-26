"""The mixes at the merge, carried through the bench's finish. python -B finishes.py <window>
Leaves data/<window>/<place>-fin-<arm>.npy, 160 x 160 px: cure (limit 3), chosen, mine, placebo, hard (mine by a hard mask), disc (mine over the whole disc, added later), shot."""
from common import *
import folds
from bench import render
n = sys.argv[1]; w = folds.inner(n); O = D / n; P_ = folds.pits(n); x0, y0 = w.where(0, 0); F = 80
LAYER = {'STREHL_GLINT_LAYER_RING': 'layer'}; K3 = LAYER | {'STREHL_GLINT_LAYER_CONSERVE': '3'}
cure = np.load(O / 'cure.npy')
yy, xx = np.mgrid[-64:64, -64:64]; DISC = blur((np.hypot(yy, xx) <= 40).astype('f4'), 5.)     # ADDED AFTER THE FIRST FIGURES: the whole disc, glints and all
def mixed(arm, hard=False, disc=False):
    a = cure.copy()
    for p in P_:
        s = f"{p['x']}-{p['y']}"; z = np.load(D / f'mask-{n}-{s}.npz'); m = (z['hard'].astype('f4') if hard else DISC if disc else z['soft'])[..., None]; i, j = p['y'] - y0, p['x'] - x0
        c = a[i - 64:i + 64, j - 64:j + 64]; c[:] = c * (1 - m) + np.load(O / f'{s}-{arm}.npy') * m
    return a
def shots():
    a = cure.copy()
    for p in P_:
        i, j = p['y'] - y0, p['x'] - x0; a[i - 80:i + 80, j - 80:j + 80] = w.planes[p['judge']][i - 80:i + 80, j - 80:j + 80]
    return a
jobs = {'cure': (lambda: cure, K3), 'mine': (lambda: mixed('mine'), K3), 'placebo': (lambda: mixed('placebo'), K3), 'hard': (lambda: mixed('mine', True), K3), 'disc': (lambda: mixed('mine', disc=True), K3),
        'chosen': (lambda: np.load(O / 'chosen.npy'), LAYER), 'shot': (shots, {'STREHL_GLINT_LAYER': 'off'})}
for arm, (light, r) in jobs.items():
    if all((O / f"{p['x']}-{p['y']}-fin-{arm}.npy").exists() for p in P_): continue
    v = light(); folds.quiet()
    with render.held(f'pit planes, finish of {n}', need=14): a = bench.finish(w, r, light=v, **folds.by(w))
    print(arm, a, flush=True)
    for p in P_:
        i, j = p['y'] - y0, p['x'] - x0; np.save(O / f"{p['x']}-{p['y']}-fin-{arm}.npy", np.array(a.light[i - F:i + F, j - F:j + F]))
    if arm == 'cure':
        import tifffile
        m = np.rot90(tifffile.memmap('G:/strehl-work/qf-pitcard/whole/scarab-cure3/master.tiff', mode='r'))
        d = np.array([np.abs(np.asarray(m[p['y'] - 40:p['y'] + 40, p['x'] - 40:p['x'] + 40]) - a.light[p['y'] - y0 - 40:p['y'] - y0 + 40, p['x'] - x0 - 40:p['x'] - x0 + 40]).ravel() * 65535 for p in P_])
        print('against the whole master cure3, of 65535: middle %.2f, 99 %% %.1f, most %.0f' % (np.median(d), np.percentile(d, 99), d.max()), flush=True)
    del a, v
