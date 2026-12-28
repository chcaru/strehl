"""689 or 692: the count of pieces and the share at each reading of the mask, by scipy, and of the final's mask. And the newcomer's master: is the outside `ground` bit for bit, and is nothing left on the outline?"""
from common import *
import scipy.ndimage as nd, tifffile
line = cv2.imread('C:/strehl-scratch/impl/wt/tb-review-masters/finishes/green-scarab-a2/chosen/outline.png', 0)
print('outline: values', len(np.unique(line)), 'over 127', int((line > 127).sum()), 'over 0', int((line > 0).sum()))
for name in ('mixed-TRIAL-3', 'mixed-final'):
    m = np.rot90(np.load(W + f'qf-scarabglints/{name}/mask.npy'), 1)
    for lo in (127, 128, 129): print(name, 'from', lo, nd.label(m >= lo, np.ones((3, 3)))[1], 'by corners;', nd.label(m >= lo)[1], 'by sides; of the animal', f'{(m >= lo)[line > 127].mean():.3%}', f'{(m >= lo)[line > 0].mean():.3%}', flush=True)
o = line > 127; p8 = pieces(m, animal=line); pb = pieces(m, animal=o); print('animal= in 8 bits:', f'{p8.of_animal:.3%}', sum(r['on edge'] for r in p8.rows), '; as true and false:', f'{pb.of_animal:.3%}', sum(r['on edge'] for r in pb.rows))
F = next((R / 'try/out').glob('*/master.tiff')); a, b, n = (tifffile.memmap(f, mode='r') for f in (F, R / 'try/ground/master.tiff', R / 'try/q/master.tiff')); k = np.load(F.with_name('mask.npy')); bad = 0; ld = np.rot90(k, -1); e = 0.
for y in range(0, len(a), 512):
    s = np.s_[y:y + 512]; z = ld[s] == 0; bad += int((np.asarray(a[s])[z] != np.asarray(b[s])[z]).sum()); f = ld[s] == 255; e = max(e, float(np.abs(np.asarray(a[s])[f] - np.asarray(n[s])[f]).max()) if f.any() else 0)
band = cv2.dilate(o.astype(np.uint8), np.ones((3, 3))) != cv2.erode(o.astype(np.uint8), np.ones((3, 3))); print('newcomer: px outside the mask that are not the ground:', bad, '; full px off q by at most', e, '; mask px on the outline', int((k[band] > 0).sum())); q = pieces(k, animal=o); print(q.count, f'{q.of_animal:.2%}', sum(r['on edge'] for r in q.rows))
