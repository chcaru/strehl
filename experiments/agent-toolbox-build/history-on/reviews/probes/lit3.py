"""Point 4: the layer in every export of my first made trial, by a sum of my own; and the trial's own check on three wrong inputs, which it has to call WRONG."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(4)
import pathlib, numpy as np; from PIL import Image; import tifffile
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-history-on\experiments\agent-toolbox-build\history-on'); import trial
run = pathlib.Path(r'G:\strehl-work\tb-review-history-on\tmp\trial-r3-1\run'); L = lambda n: next(run.rglob(n))
rd = lambda p: (tifffile.imread(p) / 257. if p.suffix == '.tiff' else np.asarray(Image.open(p))[..., :3]).astype('f4')
w, h = 900, 600; s = 60; x, y = int(w * .62), int(h * .68)
for k, (_, e) in trial.EXPORTS.items():
    a, b = rd(L(f'layer-{k}{e}')), rd(L(f'trial-{k}{e}')); d = np.abs(a - b).max(-1); box = np.zeros(d.shape, bool); box[y:y+s, x:x+s] = True
    print(f'{k:10} {a.shape} inside, mean of 255: {d[box].mean():6.1f}; outside: mean {d[~box].mean():.4f}, most {d[~box].max():.1f}; colour inside with it {a[box].mean(0).round()}')
t, l = L('trial-png.png'), L('layer-png.png')
trial.is_lit('CONTROL the same picture twice', t, t, (x, y, s)); trial.is_lit('CONTROL the box 200 px off', l, t, (x - 200, y - 200, s))
c = np.asarray(Image.open(l)).copy(); c[10:14, 10:14] = 255; p = run.parent / 'crumb.png'; Image.fromarray(c).save(p); trial.is_lit('CONTROL four pixels elsewhere', p, t, (x, y, s)); print('wrong called', len(trial.WRONG), 'of 3')
