"""Two faults counted alike in both finished pictures, under the mask only: python -B finished-faults.py <work folder of finished.py>
violet  px whose red or blue stands over green by 40 of 255 and by 40 more than the middle value of 7 x 7 px round it does; joined, 2 px or more
hole    px with under .6 of the light of the middle value of 7 x 7 px round it (as the file holds it), where that is over 90 of 255
Neither knows what is true: a gap between two glints is a hole too. So the largest are looked at, of each picture."""
from base import *
import json                                                                     # noqa: E401
Z = pathlib.Path(sys.argv[1]); m = np.load(Z / 'mask-in-file.npy') > 25; F = {k: np.load(Z / f'{k}.npy', mmap_mode='r') for k in ('old', 'new')}; H, W = m.shape; found = {}
for k, p in F.items():
    q = {'violet': np.zeros((H, W), np.uint8), 'hole': np.zeros((H, W), np.uint8)}
    for y in range(0, H, 500):
        a, b = max(0, y - 8), min(H, y + 508); v = (np.asarray(p[a:b]) / 257).round().astype(np.uint8); i = v.astype(np.int16); o = np.maximum(np.maximum(i[..., 0], i[..., 2]) - i[..., 1], 0).astype(np.uint8); g = v.max(2)
        mo, mg = cv2.medianBlur(o, 7), cv2.medianBlur(g, 7); s = slice(y - a, y - a + min(500, H - y)); blue = i[..., 2] > i[..., 1] + 25
        q['violet'][y:y + 500] = ((o > 40) & (o.astype(int) > mo.astype(int) + 40) & blue)[s] & m[y:y + 500]; q['hole'][y:y + 500] = ((g < .6 * mg) & (mg > 90))[s] & m[y:y + 500]
    for w, t in q.items():
        n, l, st, c = cv2.connectedComponentsWithStats(t, None, None, None, 8, cv2.CV_32S); big = [(int(st[i, 4]), int(c[i][0]) - 44, int(c[i][1]) + 181) for i in np.argsort(-st[1:, 4]) + 1 if st[i, 4] >= 2]; found[f'{w} {k}'] = big
        print(f'{w} in the {k}: {int(t.sum())} px, {len(big)} pieces of 2 px or more; largest', big[:10])
json.dump(found, open(Z / 'faults.json', 'w'))
