"""The file with both changes: its TIFF is the array measured, and so are the other three; what moved, how far from which change; the ground; line 2 on both sides; the JPGs; the hashes of the record."""
from base3 import *
import tifffile, hashlib; from PIL import Image; Image.MAX_IMAGE_PIXELS = None
T = {'newer': F / 'green-scarab-a2-glints.tif', 'nogrid': F / 'green-scarab-CANDIDATE-no-grid/green-scarab-a2-no-grid-CANDIDATE.tif', 'candidate-3': F / 'green-scarab-CANDIDATE-mended/green-scarab-a2-mended-CANDIDATE.tif', BOTH: A / BOTH / 'green-scarab-a2-no-grid-and-mended-CANDIDATE.tif'}; side = {}; ext = {}
for n, f in T.items():
    t = tifffile.imread(f); v = arr(n); d = sum(int((np.asarray(v[y:y + 512]) != t[y:y + 512, 44:44 + v.shape[1]]).any(-1).sum()) for y in range(0, len(v), 512)); print(n, t.shape, t.dtype, 'px that differ from the array', d, 'sha', hashlib.sha256(f.read_bytes()).hexdigest()[:12], flush=True); side[n] = [t[:, :44].copy(), t[:, 44 + v.shape[1]:].copy(), t[len(v):].copy()]
    with tifffile.TiffFile(f) as q: ext[n] = {k.name: (k.value if len(str(k.value)) < 60 else len(k.value)) for k in q.pages[0].tags if k.name not in ('StripOffsets', 'StripByteCounts')}
print('rims equal to the newer final', {n: all(np.array_equal(a, b) for a, b in zip(side['newer'], side[n])) for n in T}); print('tags alike', {n: {k for k in ext['newer'] if ext['newer'][k] != ext[n].get(k)} for n in T})
J = np.asarray(Image.open(str(T[BOTH])[:-4] + '.jpg')); d = m = 0.
for y in range(0, len(t), 512): e = np.abs(np.float32(t[y:y + 512]) / 257 - J[y:y + 512]); d += float(e.sum(dtype=np.float64)); m = max(m, float(e.max()))
S = Image.open(str(T[BOTH])[:-4] + '-2400.jpg'); s = cv2.resize(J, S.size, interpolation=cv2.INTER_AREA); print('TIFF less JPG mean', round(d / t.size, 3), 'most', m, '| small', S.size, round(float(np.abs(np.float32(s) - np.asarray(S)).mean()), 3)); del t, J
rec = json.loads(pathlib.Path(str(T[BOTH]) + '.made.json').read_text('utf-8')); print('the record holds', list(rec)); print({k: hashlib.sha256((T[BOTH].parent / k).read_bytes()).hexdigest() == h for k, h in rec['files'].items()} if isinstance(rec.get('files'), dict) else '')
