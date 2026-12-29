"""Where would the next kept window gain the most? Asked without shots, and first tried where shots are kept: python -B rank.py truth NAME | signs ANIMAL | try | rank ANIMAL OUT.png

truth: the lost cells that `lost` names in a kept window (scarab, 300be..., 0d51e..., beetle), as signs shall foretell them.
signs: over the whole picture, a number for each 16 x 16 px: the rim of glints, how disordered the render's depth map is, the fine drawing, the cells of the fine grid.
try: how well each sign foretells the lost cells, in squares of 256 px inside the windows, and with each window left out in turn.
rank: the squares that a new window of 2,592 px could search, 1,592 px wide, by the lost cells that the rim of the glints foretells outside what is searched already."""
from mends import *                                                             # noqa: F403
from bench import stripes
from bench.photograph import opened as bench_open

LAB, STORE = pathlib.Path(G + '/rank'), 'G:/strehl-work/tb3-window/store3/'
LAB.mkdir(exist_ok=True)
A = {'beetle': (MASTER, 'G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff', (0, 0), 'black-jewel-beetle-b-deep/chosen/shown.png'),
     'scarab': ('G:/strehl-work/qf-pitcard/whole/scarab-unset/master.tiff', 'G:/strehl-work/finals-2026-12-28/green-scarab-a2-no-grid-mended.tif', (44, -181), 'green-scarab-a2/chosen/outline.png')}
WINDOWS = {'beetle': ['beetle'], 'scarab': ['scarab', '300be2a2eb35247acef07706', '0d51e8906c6fe35784abf9c0']}
BASES = {'scarab': 'one', '300be2a2eb35247acef07706': 'two', '0d51e8906c6fe35784abf9c0': 'three'}
SQUARE, STEP, SEARCHED = 256, 16, 1592
NAMES = 'rim', 'disorder', 'fine', 'grid'


def light_of(name):
    w = window(STORE + name).wide
    if name in BASES:                                                           # the merge of the finished picture there, made and checked by the first lane, 256 px off the cut edges
        x, y, a, b = w._rect
        W, H = w._size
        l, t, r, u = (256 * bool(x), 256 * bool(y), 256 * (x + a < W), 256 * (y + b < H))
        w._place = [x + l, y + t, a - l - r, b - t - u]
        return w, np.load(f'G:/strehl-work/qf-mends/out/base-{BASES[name]}.npy')
    return opened(STORE + name), pickle.loads(pathlib.Path(G + '/trial/fold-base.pkl').read_bytes())['light']     # that mends.py folded


def truth(name):
    w, base = light_of(name)
    found = lost(w, at='grid', master=base, most=None)
    x0, y0 = w.where(0, 0)
    sure = [p for p in found.places if not p.doubt]
    np.savez(LAB / f'truth-{name}.npz', cells=np.array([c[:5] for c in found.cells], np.float64), places=np.array([(p.x, p.y, p.r, p.strength) for p in sure]), rect=[x0, y0, w.shape[1], w.shape[0]])
    print(name, 'places', len(found.places), 'without a doubt', len(sure), 'cells', len(found.cells), 'asked', found.asked)


def signs(animal):
    master, final, (dx, dy), mask = A[animal]
    S = stack(master)
    W, H = S.size
    h, wide = H // STEP, W // STEP
    down = lambda m: m[:m.shape[0] // STEP * STEP, :wide * STEP].reshape(-1, STEP, wide, STEP).mean((1, 3))
    rim, fine = (np.zeros((h, wide), np.float32) for _ in range(2))
    white = float(np.percentile(np.asarray(S.light[::16, ::16]).max(-1), 99.9)) * .5
    for y in range(0, h * STEP, 512):
        lo, hi = max(y - 16, 0), min(y + 528, H)
        v = np.maximum(np.asarray(S.light[lo:hi], np.float32), 0)
        g = (v.max(-1) > white).astype(np.uint8)
        r = cv2.dilate(g, np.ones((13, 13), np.uint8)) - cv2.dilate(g, np.ones((3, 3), np.uint8))
        q = np.sqrt(v[..., 1])
        f = np.abs(cv2.GaussianBlur(q, (0, 0), .5) - cv2.GaussianBlur(q, (0, 0), 1.5)) / (cv2.GaussianBlur(q, (0, 0), 3) + .01)
        c = np.s_[y - lo:min(y + 512, h * STEP) - lo]
        rim[y // STEP:(y + 512) // STEP], fine[y // STEP:(y + 512) // STEP] = down(np.float32(r)[c]), down(f[c])
    import tifffile
    f = pathlib.Path(master).with_name('result.depth.tif')
    focus, strong = (np.rot90(tifffile.imread(f, key=k), S.turn).astype(np.float32) for k in (0, 1))
    off = np.abs(focus - cv2.medianBlur(focus, 5))
    disorder = cv2.resize(((off > 6) & (strong > 0)).astype(np.float32), (wide, h), interpolation=cv2.INTER_AREA)
    s = stripes(final)
    grid = np.zeros((h, wide), np.float32)
    for c in s.cells:
        i, j = int(c['y'] - dy) // STEP, int(c['x'] - dx) // STEP
        if 0 <= i < h and 0 <= j < wide:
            grid[i, j] += 1
    m = cv2.imread(str(HERE.parents[2] / 'finishes' / mask), 0)
    on = cv2.resize((m > 127).astype(np.float32), (wide, h), interpolation=cv2.INTER_AREA)
    np.savez(LAB / f'signs-{animal}.npz', rim=rim, disorder=disorder, fine=fine, grid=grid, on=on)
    print(animal, S.size, 'mask', m.shape, 'grid cells', len(s.cells), {k: round(float(v[on > .5].mean()), 4) for k, v in (('rim', rim), ('disorder', disorder), ('fine', fine))})


def squares(animal, name):
    """The squares of the part that `lost` searched: rows of signs, and the strength that is lost in each."""
    s, z = np.load(LAB / f'signs-{animal}.npz'), np.load(LAB / f'truth-{name}.npz')
    x0, y0, wide, h = z['rect']
    c = z['cells']
    left, top, right, low = c[:, 0].min(), c[:, 1].min(), c[:, 0].max(), c[:, 1].max()     # what was searched, as far as it named anything
    rows, lost_ = [], []
    for y in np.arange(top, low - SQUARE / 2, SQUARE / 2):
        for x in np.arange(left, right - SQUARE / 2, SQUARE / 2):
            a = np.s_[int(y) // STEP:int(y + SQUARE) // STEP, int(x) // STEP:int(x + SQUARE) // STEP]
            if s['on'][a].mean() < .9:
                continue
            here = (c[:, 0] >= x) & (c[:, 0] < x + SQUARE) & (c[:, 1] >= y) & (c[:, 1] < y + SQUARE)
            rows.append([float(s[k][a].mean()) for k in NAMES])
            lost_.append(float(here.sum()))
    return np.array(rows), np.array(lost_)


def order(v):
    return np.argsort(np.argsort(v)).astype(float)


def agree(a, b):
    return float(np.corrcoef(order(a), order(b))[0, 1]) if np.ptp(a) and np.ptp(b) else float('nan')


def attempt():
    some = {(a, n): squares(a, n) for a in WINDOWS for n in WINDOWS[a] if (LAB / f'truth-{n}.npz').exists()}
    for (a, n), (x, y) in some.items():
        print(f'{a} {n[:8]}: {len(y)} squares, lost cells a square {np.median(y):.0f}, most {y.max():.0f}; rank agreement', {k: round(agree(x[:, j], y), 2) for j, k in enumerate(NAMES)}, flush=True)
    for left in some:
        v = [q for k, q in some.items() if k != left]
        by_rim = some[left][0][:, 0] * sum(q[1].sum() for q in v) / sum(q[0][:, 0].sum() for q in v)
        print('left out', left[1][:8], 'by the rim alone: foretold', round(float(by_rim.sum())), 'found', round(float(some[left][1].sum())))
        x = np.concatenate([v[0] for k, v in some.items() if k != left]); y = np.concatenate([v[1] for k, v in some.items() if k != left])
        fit = np.linalg.lstsq(np.c_[x / x.mean(0).clip(1e-9), np.ones(len(x))], y, rcond=None)[0]
        told = np.c_[some[left][0] / x.mean(0).clip(1e-9), np.ones(len(some[left][0]))] @ fit
        print('left out', left[1][:8], 'agreement of all signs together', round(agree(told, some[left][1]), 2), 'foretold', round(float(told.sum())), 'found', round(float(some[left][1].sum())))



def rank(animal, out, many=8):
    # by the rim of the glints alone: all signs together foretold the beetle's window the wrong way round, the rim alone holds in all four
    some = [squares(animal, n) for n in WINDOWS[animal]]
    slope = sum(v[1].sum() for v in some) / sum(v[0][:, 0].sum() for v in some)
    s = np.load(LAB / f'signs-{animal}.npz')
    want = s['rim'] * slope * (STEP / SQUARE) ** 2 * s['on']                    # the slope is for a square of 256 px; a cell of 16 px has so much of it
    done = np.zeros_like(want)
    for n in WINDOWS[animal]:
        w = window(STORE + n).wide                                              # where() is upright; w._rect is as the picture lies, and was wrong here at first
        (l, t), (W, H) = w.where(0, 0), stack(A[animal][0]).size
        r, b = l + w.shape[1], t + w.shape[0]
        l, t, r, b = (l + 500 * bool(l), t + 500 * bool(t), r - 500 * (r < W), b - 500 * (b < H))
        done[t // STEP:b // STEP, l // STEP:r // STEP] = 1
    print(animal, 'cells of the fine grid that stripes names', int(s['grid'].sum()), 'slope', round(slope), 'foretold in the whole animal', round(float(want.sum())), 'of it searched already', round(float((want * done).sum())))
    want[done > 0] = 0
    q, rows = SEARCHED // STEP, []
    final = np.asarray(bench_open(A[animal][1]))
    dx, dy = A[animal][2]
    for turn in range(many):
        sums = cv2.boxFilter(want, -1, (q, q), normalize=False, borderType=cv2.BORDER_CONSTANT)
        i, j = np.unravel_index(sums.argmax(), sums.shape)
        a = np.s_[max(i - q // 2, 0):i + q // 2 + 1, max(j - q // 2, 0):j + q // 2 + 1]
        on = s['on'][a] > .5
        cx, cy = int(j * STEP + 8), int(i * STEP + 8)
        rows.append({'x': cx, 'y': cy, 'searched already': round(float(done[a].mean()), 2), 'foretold lost cells': round(float(sums[i, j])), 'animal': round(float(on.mean()), 2)} | {k: round(float(s[k][a][on].mean() / max(s[k][s['on'] > .5].mean(), 1e-9)), 2) for k in NAMES})
        print(turn + 1, rows[-1], flush=True)
        want[a] = 0
    tiles = []
    for one in rows:
        t, l = max(one['y'] + dy - SEARCHED // 2, 0), max(one['x'] + dx - SEARCHED // 2, 0)
        v = final[t:t + SEARCHED, l:l + SEARCHED]
        v = np.uint8(v >> 8 if v.dtype == np.uint16 else v)
        v = cv2.resize(v, (v.shape[1] // 4, v.shape[0] // 4), interpolation=cv2.INTER_AREA)
        tiles.append(np.pad(v, ((0, 400 - v.shape[0]), (0, 400 - v.shape[1]), (0, 0))))
        cv2.putText(tiles[-1], f"{len(tiles)}: {one['x']},{one['y']}  {one['foretold lost cells']}", (6, 16), 0, .5, (255, 255, 0), 1, cv2.LINE_AA)
    cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)])[..., ::-1])
    json.dump(rows, open(LAB / f'rank-{animal}.json', 'w'), indent=1)


if __name__ == '__main__':
    {'truth': lambda: truth(sys.argv[2]), 'signs': lambda: signs(sys.argv[2]), 'try': attempt, 'rank': lambda: rank(*sys.argv[2:4])}[sys.argv[1]]()
