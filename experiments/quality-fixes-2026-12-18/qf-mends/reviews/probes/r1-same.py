"""The arrays that the lane measured are its files; what moved, where, how far; the ground; the files among themselves."""
from base import *
import tifffile, hashlib; from PIL import Image; Image.MAX_IMAGE_PIXELS = None
c = {}
for n in WINDOWS: w = win(n); c[n] = [int(v) for v in w.where(0, 0)]; print(n, c[n], w.shape, len(w.numbers), 'planes', w.numbers[0], w.numbers[-1])
(O / 'corners.json').write_text(json.dumps(c)); N, C = pic('newer'), pic('candidate'); import base; base.CORNER = c; CT = A / ('candidate-2' if TWO else 'candidate') / 'green-scarab-a2-mended-CANDIDATE.tif'
for v, f in ((N, F / 'green-scarab-a2-glints.tif'), (C, CT)):
    t = tifffile.imread(f); print(f.name, t.shape, t.dtype, 'px that differ from the array measured', sum(int((np.asarray(v[y:y + 512]) != t[y:y + 512, 44:44 + v.shape[1]]).any(-1).sum()) for y in range(0, len(v), 512))); side = [t[:, :44].copy(), t[:, 44 + v.shape[1]:].copy()]; c[f.name] = side
a, b = (c[k] for k in list(c)[-2:]); print('px beside the arrays that differ', int((a[0] != b[0]).any(-1).sum() + (a[1] != b[1]).any(-1).sum())); J = np.asarray(Image.open(str(CT)[:-4] + '.jpg')); d = m = 0
for y in range(0, len(t), 512): e = np.abs(np.float32(t[y:y + 512]) / 257 - J[y:y + 512]); d += float(e.sum(dtype=np.float64)); m = max(m, float(e.max()))
print('TIFF less JPG, mean', round(d / t.size, 3), 'most', m); S = Image.open(str(CT)[:-4] + '-2400.jpg'); s = cv2.resize(J, S.size, interpolation=cv2.INTER_AREA); print('small JPG', S.size, 'less the JPG made small, mean', round(float(np.abs(np.float32(s) - np.asarray(S)).mean()), 3))
del t, J; rec = json.loads(pathlib.Path(str(CT) + '.made.json').read_text('utf-8')); print('hashes of the record', {k: hashlib.sha256((CT.parent / k).read_bytes()).hexdigest() == h for k, h in rec['files'].items()}, 'newer final', hashlib.sha256((F / 'green-scarab-a2-glints.tif').read_bytes()).hexdigest() == rec['made of']['the newer final'])
who, rows = parts(); D = np.zeros(who.shape, np.float32); black = [0, 0, 0]
for y in range(0, len(D), 512):
    p, q = np.asarray(N[y:y + 512]), np.asarray(C[y:y + 512]); D[y:y + 512] = np.abs(np.float32(p) - q).max(2) / 257; black[0] += int((p.max(2) == 0).sum()); black[1] += int(((p.max(2) == 0) & (q.max(2) > 0)).sum()); black[2] += int(((p.max(2) > 0) & (q.max(2) == 0)).sum())
np.save(O / 'moved.npy', D); on = who >= 0; far = cv2.distanceTransform((~on).astype(np.uint8), cv2.DIST_L2, 5); print('mends', len(rows), 'px of parts', int(on.sum()), 'black before, lit after, black anew', black)
for lo, hi in ((0, 1), (1, 3), (3, 6), (6, 12), (12, 24), (24, 48), (48, 100), (100, 1e9)): s = D[(far > lo) & (far <= hi) & ~on]; print(f'{lo} to {hi} px off a part: moved at all {int((s > 0).sum())}, over .5 {int((s > .5).sum())}, over 1 {int((s > 1).sum())}, over 2 {int((s > 2).sum())}, most {s.max():.2f}')
i, j = np.nonzero((D > .5) & ~on); lum = np.asarray(N)[i, j].max(1) / 257; print('of those over .5: light of the newer there, quarters', np.percentile(lum, [5, 25, 50, 75, 95]).round())
k = np.argsort(-D[i, j])[:12]; print('the most', [(int(j[q]), int(i[q]) + Y, round(float(D[i[q], j[q]]), 1)) for q in k])
