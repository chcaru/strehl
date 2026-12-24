"""The gain in a finished picture, by the bar's own recorded recipe of the black jewel beetle.    python -B finished.py <the bar's recipe> <a recipe with the shadows up> <program> <out folder>    under render.py cmd

The finished master of the window run is the base. In its window the replay's change is added: camera colour goes to the master's by a 3 x 3 fitted on the calm px of that window (fold
as the card left it against the master, both Gauss 3 px). Then the whole master is turned upright and developed by `strehl develop` with the recipe, as the bar was.
WHAT IT IS NOT: the restoration for lens blur, the glint layer and the haze and strike switches are not run again on the changed px. New grain is therefore a little softer than a real
render would show it. The master is the installed settings', without the ring switch the bar was made with."""
import json
import pathlib
import subprocess
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

import choice
import fold
import stage

rec, lifted, exe, out = *sys.argv[1:4], pathlib.Path(sys.argv[4])
out.mkdir(parents=True, exist_ok=True)
S = fold.opened('beP')
RCF, F5 = stage.RCF, dict(floor=stage.F5)
HELD = dict(hold=('depth', 0, 4), floorheld=1)
ARMS = {'today': {}, 'least-held': HELD, 'cf': RCF, 'cf-least-held': RCF | HELD, 'cf-f5-least-held': RCF | F5 | HELD}
if len(sys.argv) > 5:          # the forms of choice.py
    ARMS = {q: choice.SETS['three'][p] for q, p in (('today', 'today'), ('cf', 'rule cf'), ('cf-1-sure', 'cf 1, sure'), ('all-foreign', 'all, foreign .1'))}
g = {n: fold.picture(v) for n, v in fold.fold(S, ARMS, stage.depth(S))[0].items()}
with tifffile.TiffFile('G:/strehl-work/qf-pitfloor/window/be/master.tiff') as t:
    m, p = t.asarray(), t.pages[0]
c = np.s_[2 * S.y:2 * (S.y + S.h), 2 * S.x:2 * (S.x + S.w)]
A, B = (np.stack([gaussian_filter(q, 3) for q in u]) for u in (fold.picture(S.device()), np.moveaxis(m[c].astype(np.float32), 2, 0)))
ok = (A[1] > 20) & (A[1] < 2000)
ok[:80], ok[-80:], ok[:, :80], ok[:, -80:] = 0, 0, 0, 0
w = 1 / A[1][ok]
M = np.linalg.lstsq((A[:, ok] * w).T, (B[:, ok] * w).T, rcond=None)[0].T
off = np.abs(np.tensordot(M, A, 1) - B)[:, ok] / np.maximum(B[1][ok], 1e-6)
print('camera to master 3 x 3:', M.round(7).tolist(), 'left over, share of the green light: median %.3f, 90 %% %.3f' % (np.median(off), np.percentile(off, 90)))
f = np.ones((S.h * 2, S.w * 2), np.float32)       # eased in over 64 px at the window's border, where the replay parts from the program
e = np.minimum.reduce([a for a in np.meshgrid(*[np.minimum(np.arange(n), np.arange(n)[::-1]) for n in f.shape], indexing='ij')])
f = np.clip((e - 64) / 64, 0, 1)
for n, u in g.items():
    v = m.copy()
    v[c] += (np.moveaxis(np.tensordot(M, u - g['today'], 1), 0, 2) * f[..., None]).astype(v.dtype)
    up = np.ascontiguousarray(np.rot90(v))
    tifffile.imwrite(out / 'up.tiff', up, photometric='rgb', description=p.tags[270].value, metadata=None, software=p.tags[305].value, iccprofile=p.tags[34675].value, rowsperstrip=9)
    for k, r in (('bar', rec), ('lifted', lifted)):
        x = subprocess.run([exe, 'develop', str(out / 'up.tiff'), '--recipe', str(r), '--seed-ground-key', '--without-side-files', '--out', str(out / ('%s-%s.tiff' % (k, n)))], capture_output=True, text=True)
        print(n, k, 'exit', x.returncode, x.stderr[-300:] if x.returncode else '')
        z = tifffile.imread(out / ('%s-%s.tiff' % (k, n)))
        np.save(out / ('%s-%s.npy' % (k, n)), z[9504 - 2 * (S.x + S.w):9504 - 2 * S.x, 2 * S.y:2 * (S.y + S.h)])
        (out / ('%s-%s.tiff' % (k, n))).unlink()
json.dump(dict(first_uy=9504 - 2 * (S.x + S.w), first_ux=2 * S.y), open(out / 'where.json', 'w'))
(out / 'up.tiff').unlink()
