"""The candidate's files against each other: TIFF, JPG, small JPG, record."""
from base import *
import hashlib, tomllib, re
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
B = pathlib.Path('G:/strehl-work/qf-stripes/final'); N = 'green-scarab-a2-no-grid-CANDIDATE'; sha = lambda f: hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()
J, S = Image.open(B / (N + '.jpg')), Image.open(B / (N + '-2400.jpg')); print('JPG', J.size, 'profile', len(J.info.get('icc_profile', b'')), 'small', S.size, len(S.info.get('icc_profile', b'')), 'same profile', J.info.get('icc_profile') == S.info.get('icc_profile'))
F = T._Read(CAND); j = np.asarray(J); n = 0; tot = 0.; mx = 0
C = pic(CAND)
for y in range(0, C.shape[0], 512):
    d = np.abs(np.float32(C[y:y + 512]) / 257 - j[y:y + 512]); tot += float(d.sum(dtype=np.float64)); n += d.size; mx = max(mx, float(d.max()))
print('TIFF', C.shape, C.dtype, '; TIFF - JPG mean', round(tot / n, 3), 'most', round(mx, 1))
P = np.load(R / 'out/changed.npy') if (R / 'out/changed.npy').exists() else None
s = np.asarray(S); t = cv2.resize(j, (S.size[0], S.size[1]), interpolation=cv2.INTER_AREA); d = np.abs(np.float32(t) - s); print('small JPG - JPG made small: mean', round(float(d.mean()), 3))
bj = np.asarray(Image.open(B / (N + '-before-specks.jpg'))); bs = np.asarray(Image.open(B / (N + '-before-specks-2400.jpg')))
for x, y in ((3143, 2451), (2780, 5079), (2144, 5302), (2152, 5309)):
    k = np.s_[y - 4:y + 5, x - 4:x + 5]; q = S.size[0] / J.size[0]; u = np.s_[round(y * q) - 1:round(y * q) + 2, round(x * q) - 1:round(x * q) + 2]
    print((x, y), 'largest light TIFF', round(float(C[k].max()) / 257), 'JPG', int(j[k].max()), 'JPG before', int(bj[k].max()), '| small', int(s[u].max()), 'before', int(bs[u].max()))
del j, bj
t = (B / (N + '.tif.made.toml')).read_text('utf-8'); H = {sha(B / (N + e)): e for e in ('.tif', '.jpg', '-2400.jpg')} | {sha(f): 'merge/' + f.name for f in (B / 'merge').iterdir() if f.is_file()}
print({v: k[:12] for k, v in H.items()}); seen = set(re.findall(r'[0-9a-f]{64}', t)); print('hashes in the record', len(seen), '; that are of these files:', [H[h] for h in seen if h in H])
sh = {h[:16] for h in re.findall(r'[0-9a-f]{16,}', t)}; print('by 16 letters:', [v for k, v in H.items() if k[:16] in sh]); print('top keys', list(tomllib.loads(t)))
