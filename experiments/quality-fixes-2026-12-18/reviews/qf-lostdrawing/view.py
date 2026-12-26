"""For my eye: shot (kept plane in the picture's colours), today, haze, two reads; as developed.  python -B view.py <subject> <out.png> <half> <zoom> x,y ..."""
from blind import *
n, out, half, zoom = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); at = [tuple(map(int, s.split(','))) for s in sys.argv[5:]]
S = photograph(n); T = os.environ.get('TONE', 'n'); sh, k = shots(n, S, at, half, T); x0, y0, *_ = frame(n); X, Y = x0 + OFF, y0 + OFF; rows = []
for (x, y), q in zip(at, k):
    c = [sh[x, y][T]] + [np.pad(np.asarray(seen(n, a, T)), ((0, 0), (0, 0), (0, 0)))[y - Y - half:y - Y + half, x - X - half:x - X + half] for a in (('today', 'haze', 'pits') if T == 'n' else ('today', 'pits'))]
    r = np.hstack([np.pad(v.repeat(zoom, 0).repeat(zoom, 1), ((18, 2), (0, 4), (0, 0))) for v in c]).copy(); cv2.putText(r, '%d,%d plane %d (index %d)' % (x, y, numbers(n)[q], q), (4, 13), 0, .45, (255, 255, 0), 1, 16); rows.append(r)
cv2.imwrite(out, np.vstack(rows)[..., ::-1]); print(out)
