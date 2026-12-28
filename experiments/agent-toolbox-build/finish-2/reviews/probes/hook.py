import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# hook.py: the newest merge once more; after each row the grains at 5272,3960, and what the new fill copied.
import json, numpy as np, cv2; sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-finish2\scripts')
from bench import *; import bench; R = sys.modules['bench.remake']; O = 'G:/strehl-work/tb-review-finish2/'; was = R._Run.row; kept = {}
def row(self, r):
    was(self, r)
    if r['name'] == 'fill of a newer merge': print('USED', (self.work / 'used-3.json').read_text())
    for g in ('fills-3.npy', 'pink-off.npy', 'clean-deep.npy', 'pinks.npy', 'laid-patches.npy'):
        if g in r['gives']: kept[g] = np.array(np.load(self.work / g, mmap_mode='r')[3886:4034, 5198:5346])
R._Run.row = row; w = json.load(open('G:/strehl-work/tb-finish2/words.json', encoding='utf-8'))
remake('black-jewel-beetle-b-deep', on=stack('G:/strehl-work/qf-pitcard/whole/beetle-cure/master.tiff'), out=O + 'out/new/hook.tif', **w); np.savez(O + 'probes/hook.npz', **kept)
d = np.abs(kept['pink-off.npy'] - kept['fills-3.npy']).max(-1); on = kept['pinks.npy'] > 0; sh = lambda v, m: ' '.join(f'{t:.2f}' for t in v[m].mean(0) / v[m].mean())
hard = d > .3 * kept['fills-3.npy'].mean(-1); print('PX', int(on.sum()), int(hard.sum()))
for g in ('fills-3.npy', 'pink-off.npy', 'clean-deep.npy'): print('AT', g, sh(kept[g], on), '|', sh(kept[g], hard))
print('PATCHES touch', int((kept['laid-patches.npy'] > 0)[on].sum()), 'of these px')
