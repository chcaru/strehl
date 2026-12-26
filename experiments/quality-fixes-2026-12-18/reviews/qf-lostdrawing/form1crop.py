"""E, by eye: MERGES through Develop, not finished: one plane / today / two reads (haze from size 2) / two reads on size 1 (my replay, no engine).  2 stops brighter.  python -B form1crop.py <out> x,y,index ..."""
from lib import *
n, H, Z = 'beetle', 60, 3; S = photograph(n); x0, y0, *_ = frame(n); M = matrix(n); rows = []
for x, y, k in [map(int, q.split(',')) for q in sys.argv[2:]]:
    c = [np.ascontiguousarray(plane(n, k)[y - y0 - 80:y - y0 + 80, x - x0 - 80:x - x0 + 80])] + [np.array(arm(n, a)[y - y0 - OFF - 80:y - y0 - OFF + 80, x - x0 - OFF - 80:x - x0 - OFF + 80]) for a in ('today', 'pits', 'form1')]
    r = np.hstack([np.pad(drawn(S, x - 80, y - 80, (v @ M.T).astype('f4'), (x - H, y - H, 2 * H, 2 * H), 2.).repeat(Z, 0).repeat(Z, 1), ((20, 2), (0, 4), (0, 0))) for v in c]).copy()
    for j, t in enumerate(('%d,%d one shot (plane %d)' % (x, y, numbers(n)[k]), 'today, merge', 'two reads, haze from size 2', 'two reads, haze from size 1 (copy)')): cv2.putText(r, t, (4 + j * 364, 14), 0, .45, (255, 255, 0), 1, 16)
    rows.append(r)
im = np.vstack(rows); cv2.imwrite(sys.argv[1], im[..., ::-1], [16, 9]); print(im.shape, os.path.getsize(sys.argv[1]) // 1000)
