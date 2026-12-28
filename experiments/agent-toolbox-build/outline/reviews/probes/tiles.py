from base import *
import json
# every piece: left the merge brightened, right the same with the chosen outline (yellow) and the call's (red); the piece's middle in the middle
n, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); fin = {'scarab': 'green-scarab-a2', 'beetle': 'black-jewel-beetle-b-deep'}[n]
m = up({'scarab': M0, 'beetle': G + 'qf-c27/masters/black-jewel-beetle/ring-floor-hits/master.tiff'}[n]); ch = cv2.imread(f'C:/strehl-scratch/impl/wt/tb-review-outline/finishes/{fin}/chosen/outline.png', -1); b = np.load(f'body-{n}-master.npy', mmap_mode='r')
R = sorted(json.load(open(f'line1-{n}-master.json')), key=lambda r: -r['px'])[first:last]; T = []; r = 45
def cut(a, x, y, r):
    o = np.zeros((2*r, 2*r, *a.shape[2:]), np.float32); y0, x0 = max(y-r, 0), max(x-r, 0); c = np.asarray(a[y0:y+r, x0:x+r]); o[y0-y+r:y0-y+r+c.shape[0], x0-x+r:x0-x+r+c.shape[1]] = c; return o
for i, q in enumerate(R):
    x, y = q['x'], q['y']; big_ = max(q['box'][2:]) > 110; rr = 90 if big_ else r; k = 1 if big_ else 2
    v = big(soft(cut(m, x, y, rr), 14848/60), k)[..., ::-1].copy(); u = v.copy()
    for a, col in ((cut(ch, x, y, rr) > 8, (0, 255, 255)), (cut(b, x, y, rr) > 0, (40, 40, 255))): cs, _ = cv2.findContours(big(a.astype(np.uint8), k), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(u, cs, -1, col, 1)
    cv2.putText(v, f"{first+i}{q['kind'][0]}{'' if q['named'] else '*'} {q['px']}", (3, 12), 0, .42, (255, 255, 255), 1); T.append(np.pad(np.hstack([v, u]), ((1, 1), (1, 3), (0, 0)), constant_values=110))
while len(T) % 5: T.append(np.zeros_like(T[0]))
cv2.imwrite(f'tiles-{n}-{first}.png', np.vstack([np.hstack(T[j:j+5]) for j in range(0, len(T), 5)]))
