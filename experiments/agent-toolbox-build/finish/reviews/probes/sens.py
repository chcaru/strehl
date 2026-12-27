import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# sens.py: how large a red spot must be in each source before `copied` asks: its own function on a small folder
import json, numpy as np, pathlib, tifffile
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-finish\scripts\bench'); sys.dont_write_bytecode = True
import rows
F = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-finish\finishes\green-scarab-a2\chosen'); K = json.load(open(F / 'things.json'))['things']['crumbs']; Z = np.load(F / 'round-the-fills.npz'); W = pathlib.Path('G:/strehl-work/tb-review-finish/tmp'); W.mkdir(exist_ok=True)
for M, name in (('scarab-unset', 'chosen'), ('scarab-cure3', 'newer')):
    m = tifffile.memmap('G:/strehl-work/qf-pitcard/whole/%s/master.tiff' % M, mode='r')
    for t in K:
        h, w = Z[t['name'] + ' source'].shape[:2]; x, y = (t['corner'][k] + 34 + t['source'][k] for k in (0, 1))
        a = np.rot90(np.asarray(m[x:x + w, 9503 - (y + h) + 1:9503 - y + 1]), 1).copy(); s = f"{name} {t['name']} {w}x{h}"
        def ask(v): np.save(W / 'u.npy', v); return rows.copied(W, dict(file='u.npy', chosen=str(F / 'round-the-fills.npz'), things={t['name']: [0, 0]}))['things'][0]['like']
        s += f' as it is {ask(a)}'
        if name == 'chosen':
            for r in (3, 5, 7, 9, 13):
                b = a.copy(); q = b[h // 2 - r // 2:h // 2 - r // 2 + r, w // 2 - r // 2:w // 2 - r // 2 + r]; q[:] = np.median(a, (0, 1)) * [4, 1, 1]; s += f' | {r} px {ask(b)}'
        print(s)
