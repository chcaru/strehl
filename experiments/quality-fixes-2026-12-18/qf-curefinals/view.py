"""python view.py OUT.png beetle|scarab N ZOOM [x,y+x,y...|LIST.json[:a:b]] COLUMNS : native crops, N px, a row a place.
COLUMNS of: mo mn (the merges, old and new, one display) po pn (the finished pictures) s (the sharp shot through the same finish) f (the new merge with the fills drawn on). LIFT stops lifts all."""
from common import *
def dec(v): return np.where(v < .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def enc(v): return np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
_c = {}
def pic(s, c):
    if (s, c) not in _c:
        f = CHOSEN[s] if c == 'old' else str(Z / 'pic' / (next((Z / 'pic').glob('*-b-deep.tiff')).name if s == 'beetle' else 'green-scarab-a2.tif'))
        if s == 'scarab':
            q = Z / ('pic/scarab-%s.npy' % c)
            if not q.exists() or q.stat().st_mtime < os.path.getmtime(f): np.save(q, tifffile.imread(f))
            _c[s, c] = np.load(q, mmap_mode='r')
        else: _c[s, c] = tifffile.memmap(f, mode='r')
    return _c[s, c]
def cut(a, x, y, n, off=(0, 0)):
    x, y = x + off[0], y + off[1]; o = np.zeros((n, n) + a.shape[2:], a.dtype); X, Y = x - n // 2, y - n // 2; c = a[max(Y, 0):max(Y + n, 0), max(X, 0):max(X + n, 0)]; i, j = max(-Y, 0), max(-X, 0); o[i:i + c.shape[0], j:j + c.shape[1]] = c; return o
class Laid:
    """a master with one patch laid in, for the finishing scripts' windows"""
    def __init__(s, a, x, y, p): s.a, s.x, s.y, s.p, s.shape = a, x, y, p, a.shape
    def __getitem__(s, k):
        v = np.array(s.a[k]); Y0, X0 = k[0].start, k[1].start; h, w = s.p.shape[:2]; a, b, c, d = max(s.y, Y0), min(s.y + h, Y0 + v.shape[0]), max(s.x, X0), min(s.x + w, X0 + v.shape[1])
        if a < b and c < d: v[a - Y0:b - Y0, c - X0:d - X0] = s.p[a - s.y:b - s.y, c - s.x:d - s.x]
        return v
_f = {}
def shot(s, x, y, n):
    """the sharp shot at the place through the picture's own finish (matte, wide levels and hand's light of the new picture), 16 bit; None without one"""
    q = Z / ('shots-%s.npz' % s); k = '%d,%d' % (x, y)
    if 'z' not in _f and q.exists(): _f['z'] = np.load(q)
    if not q.exists() or k not in _f['z'].files: return None
    p = _f['z'][k]; os.environ['CURE'] = 'new'; h = len(p) // 2
    if s == 'beetle':
        if 'F' not in _f:
            sys.path.insert(0, str(Z / 'code/beetle')); import deep, grade; _f['p'] = deep.p; F = grade.wide(deep.p); D = grade.W; F['cut'] = np.load(D + 'cut-deep.npy', mmap_mode='r'); F['alpha'] = np.load(D + 'alpha-deep.npy', mmap_mode='r'); F['same'] = np.load(D + 'alpha-same.npy', mmap_mode='r'); deep.p['fields'](F); _f['F'], _f['g'], _f['M'] = F, grade, np.load(D + 'clean-deep.npy', mmap_mode='r')
        o = _f['g'].window(Laid(_f['M'], x - h, y - h, p), _f['F'], _f['p'], x - n // 2, y - n // 2, n, n)[0]; return (_f['g'].enc(o) * 65535 + .5).astype(np.uint16)
    if 'M' not in _f:
        sys.path.insert(0, str(Z / 'code/scarab')); from light import Master; import finals; _f['M'] = Master(light='up-clean.npy'); _f['v'] = _f['M'].v; _f['p'] = finals.A; _f['M'].coarse(finals.A['wide'])
    M = _f['M']; M.v = Laid(_f['v'], x - h, y - h, p); return (M.window(y - n // 2, y - n // 2 + n, x - n // 2, x - n // 2 + n, _f['p']) * 65535 + .5).astype(np.uint16)
def tile(s, c, x, y, n, k=0.):
    if c[0] == 'm' or c == 'f': v = enc(np.clip(cut(up(s, 'base' if c == 'mo' else 'new'), x, y, n).astype(np.float32) * 2 ** (2 + k), 0, 1))
    else:
        v = shot(s, x, y, n) if c == 's' else cut(pic(s, dict(po='old', pn='new')[c]), x, y, n, OFF[s])
        if v is None: return np.full((n, n, 3), 40, np.uint8)
        v = v / np.float32(65535)
        if k: v = enc(np.clip(dec(v) * 2 ** k, 0, 1))
    return np.ascontiguousarray((v * 255 + .5).astype(np.uint8))
if __name__ == '__main__':
    out, s, n, z, P, C = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6].split(','); k = float(os.environ.get('LIFT', 0)); R = []
    if '.json' in P: f, *i = P.split('.json'); L = json.loads(pathlib.Path(f + '.json').read_text()); a = i[0].strip(':').split(':') if i[0] else (0, 999); P = [(p[0], p[1]) for p in L[int(a[0]):int(a[1])]]
    else: P = [tuple(map(int, p.split(','))) for p in P.split('+')]
    names = dict(mo='merge old', mn='merge new', po='chosen', pn='new', s='shot', f='fills')
    if 'f' in C: fill = cv2.imread(str(Z / 'data/beetle-new/fill-deep.png'), 0) if s == 'beetle' else np.load(Z / 'data/scarab-new/drawn.npy') * 255
    for x, y in P:
        r = []
        for c in C:
            t = tile(s, c, x, y, n, k)[..., ::-1].repeat(z, 0).repeat(z, 1); t = np.ascontiguousarray(t)
            if c == 'f': q, _ = cv2.findContours((cut(fill, x, y, n) > 0).astype(np.uint8).repeat(z, 0).repeat(z, 1), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(t, q, -1, (255, 255, 0), 1)
            t = np.pad(t, ((16, 3), (0, 4), (0, 0)), constant_values=60); cv2.putText(t, '%s %d,%d' % (names[c], x, y), (3, 12), 0, .4, (255, 255, 255), 1, cv2.LINE_AA); r.append(t)
        R.append(np.hstack(r))
    cols = int(os.environ.get('SIDE', 1)); R += [np.zeros_like(R[0])] * (-len(R) % cols); cv2.imwrite(out, np.vstack([np.hstack(R[i:i + cols]) for i in range(0, len(R), cols)]))
