"""Crops for the owner: python owner.py <form> -> owner/glint-N.png. Left the sharp shot (one plane), middle today's merge, right the form; true pixels above, doubled below; one tone for the three. Before the glint layer."""
import sys, json, numpy as np, cv2, see
from common import OUT, REF, window
n = sys.argv[1]; w = window('scarab'); X, Y = w.where(0, 0); P = json.load(open(OUT / 'ref/thirteen.json')); F = OUT / 'owner'; F.mkdir(exist_ok=True); A, V = np.load(OUT / 'scarab/today.npy', mmap_mode='r'), np.load(OUT / f'scarab/v-{n}.npy', mmap_mode='r'); h = 64
for i, q in enumerate((0, 1, 2, 4), 1):
    p = P[q]; a = [see.cut(v, p['x'], p['y'], h, X, Y) for v in (w.planes[p['plane']], A, V)]; im = [t.astype(np.uint8) for t in see.tone(*a)]; row = lambda k: np.hstack([np.pad(t.repeat(k, 0).repeat(k, 1), ((26, 4), (0, 6), (0, 0))) for t in im]); R1, R2 = row(1), row(2); R1 = np.pad(R1, ((0, 0), (0, R2.shape[1] - R1.shape[1]), (0, 0))); S = np.vstack([R1, R2]).copy()
    for c, t in enumerate(('sharp shot', 'today', 'new')): cv2.putText(S, t, (4 + c * (4 * h + 6), R1.shape[0] + 18), 0, .55, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(str(F / f'glint-{i}.png'), S[..., ::-1]); print(i, p['x'], p['y'], p['plane'])
