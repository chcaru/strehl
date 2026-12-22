"""Every small lit thing on the open ground of the finished full-size picture.

    python dotfind.py <master.tiff> <finished HDR avif> <out json>

The animal is found in the linear master (green over 0.0015 after a 2 px blur, pieces over 400 px; the review of
qf-closeupp0's rule), so the finish cannot hide anything. A thing is a connected set of px over 0.05 nits outside it.
Control: a 3 px dot of 0.2 nits planted at (9000, 300) must be found."""
import json, pathlib, sys
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import cv2, numpy as np, tifffile
import pairs as P
m = np.asarray(tifffile.memmap(sys.argv[1])[..., 1])
b = (cv2.GaussianBlur(m, (0, 0), 2) > .0015).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(b)
keep = np.zeros(n, bool); keep[1:] = st[1:, 4] > 400
A = keep[lab]
n, lab, st, _ = cv2.connectedComponentsWithStats((~A).astype(np.uint8)); big = np.zeros(n, bool); big[1:] = st[1:, 4] > 40000
A = ~big[lab]
d = cv2.distanceTransform((~A).astype(np.uint8), cv2.DIST_L2, 5)
f = P.load(sys.argv[2]); top = f.max(-1)
top[299:302, 8999:9002] = np.maximum(top[299:302, 8999:9002], .2)
lit = ((top >= .05) & (~A)).astype(np.uint8)
n, lab, st, c = cv2.connectedComponentsWithStats(cv2.dilate(lit, np.ones((3, 3), np.uint8)))
out = []
for i in range(1, n):
    x, y, w, h, _ = st[i]
    q = (lab[y:y + h, x:x + w] == i) & (lit[y:y + h, x:x + w] > 0)
    t = np.where(q, top[y:y + h, x:x + w], 0)
    j = np.unravel_index(np.argmax(t), t.shape)
    out.append(dict(x=int(x + j[1]), y=int(y + j[0]), px=int(q.sum()), peak=round(float(t.max()), 2),
                    away=round(float(d[y + j[0], x + j[1]]), 1), nearest=round(float(d[y:y + h, x:x + w][q].min()), 1)))
out.sort(key=lambda r: -r['peak'])
assert any(abs(r['x'] - 9000) < 3 and abs(r['y'] - 300) < 3 for r in out), 'control not found'
out = [r for r in out if not (abs(r['x'] - 9000) < 3 and abs(r['y'] - 300) < 3)]
free = [r for r in out if r['nearest'] > 6]
json.dump(free, open(sys.argv[3], 'w', newline='\n'), indent=0)
print('animal %.1f %% of the frame; lit things outside it %d, clear of its edge by over 6 px %d; planted dot found' % (100 * A.mean(), len(out), len(free)))
G = ~A
print('open ground exactly black %.4f, under 0.05 nits %.4f; over 60 px from the animal %.5f, %.5f' % ((top[G] <= 0).mean(), (top[G] < .05).mean(), (top[d > 60] <= 0).mean(), (top[d > 60] < .05).mean()))
for r in free[:70]:
    print(r)
