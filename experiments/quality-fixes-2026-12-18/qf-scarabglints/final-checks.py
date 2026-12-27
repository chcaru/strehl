"""The final against the owner's chosen picture and against the trial, all finished files: python -B final-checks.py <final .tif> <trial .tif> <folder for old.npy (chosen), trial.npy, new.npy>
Ground: no light over 8 of 255 of the chosen picture within 24 px. Each count is also made with one px planted on the ground.
The windows: where the final holds the very px of the trial, what was measured on the trial there (the reader's p12-truth.log) is measured on the final."""
from base import *
import tifffile
Z = pathlib.Path(sys.argv[3]); Z.mkdir(parents=True, exist_ok=True); CHOSEN = 'G:/strehl-work/finals-2026-12-26/green-scarab-a2.tif'; P = {}
for k, f in (('old', CHOSEN), ('trial', sys.argv[2]), ('new', sys.argv[1])):
    with tifffile.TiffFile(f) as t: p = t.pages[0]; tags = {n: (p.tags[n].value if n in p.tags else None) for n in ('BitsPerSample', 'Compression', 'Photometric', 'XResolution', 'Orientation')}; icc = p.tags['InterColorProfile'].value if 'InterColorProfile' in p.tags else b''; P[k] = p.asarray()
    import hashlib; print(k, P[k].shape, P[k].dtype, tags, 'profile', len(icc), hashlib.sha256(icc).hexdigest()[:12]); np.save(Z / f'{k}.npy', P[k])
top = {k: v.max(2) for k, v in P.items()}; H, W = top['old'].shape; ani = (top['old'] > 8 * 257).astype(np.uint8); far = cv2.distanceTransform(1 - ani, cv2.DIST_L2, 5) > 24; d = cv2.distanceTransform((top['old'] == 0).astype(np.uint8), cv2.DIST_L2, 5)
def ground(t, k):
    q = far & (t > 0); black = (top['old'] == 0) & (t > 0); print(f'{k}: ground of {int(far.sum())} px, lit {int(q.sum())}, the most {t[q].max() / 257 if q.any() else 0:.2f} of 255 | black in the chosen and lit here: {int(black.sum())}, over 1 of 255 {int((black & (t > 257)).sum())}, the most {t[black].max() / 257 if black.any() else 0:.1f}, more than 24 px off {int((black & (d > 24)).sum())}')
for k in ('old', 'trial', 'new'): ground(top[k], k)
t = top['new'].copy(); y, x = np.argwhere(far)[1000]; t[y, x] = 257; ground(t, 'new with one px planted')
D = np.zeros((H, W), np.float32)
for y in range(0, H, 512): D[y:y + 512] = np.abs(P['new'][y:y + 512].astype(np.float32) - P['trial'][y:y + 512]).max(2) / 257
n, l, s, c = cv2.connectedComponentsWithStats(cv2.dilate((D > 0).astype(np.uint8), np.ones((25, 25), np.uint8)), None, None, None, 8, cv2.CV_32S); print(f'final against trial: {int((D > 0).sum())} px differ, over 1 of 255 {int((D > 1).sum())}, over 8 {int((D > 8).sum())}, in {n - 1} places:')
for i in range(1, n): q = (l == i) & (D > 0); yy, xx = np.nonzero(q); print(f'   x {xx.min() - 44} to {xx.max() - 44}, y {yy.min() + 181} to {yy.max() + 181} of the merge: {int(q.sum())} px, the most {D[q].max():.2f} of 255, over 1: {int((q & (D > 1)).sum())}')
for name in ('scarab-1', 'scarab-2', 'scarab-3'):
    w = arms.place(name, 256); (x, y), (h, wd) = w.where(0, 0), w.shape; print(f'{name}: px of the final that are not the trial\'s: {int((D[max(0, y - 181):y - 181 + h, max(0, x + 44):x + 44 + wd] > 0).sum())} of {h * wd}')
out = D.copy()
for x0, y0, x1, y1 in ((1887, 7853, 1903, 7869), (4978, 6079, 5021, 6183)): out[y0 - 181 - 12:y1 - 181 + 13, x0 + 44 - 12:x1 + 44 + 13] = 0
yy, xx = np.unravel_index(int(out.argmax()), out.shape); print(f'final against trial, more than 12 px from the px that the mends moved in the merge: {int((out > 0).sum())} px, over .1 of 255: {int((out > .1).sum())}, over 1: {int((out > 1).sum())}, the most {out.max():.3f} of 255 at {xx - 44},{yy + 181}')
i = {k: tifffile.TiffFile(f).pages[0].tags['InterColorProfile'].value for k, f in (('old', CHOSEN), ('new', sys.argv[1]))}; print('bytes of the two profiles that differ:', [n for n, (a, b) in enumerate(zip(i['old'], i['new'])) if a != b], '(24 to 35 hold the date of making, 84 to 99 its own hash)')
