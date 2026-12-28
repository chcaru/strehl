"""Rule 57: does ONE restoration for both merges show in the finished picture? python -B finished-crops.py <out folder> [folder of proof.py's arrays]

The green scarab, two kept windows. The cure's master; over it, by the lane's mask, the merge of one exposure with whole differences: once with
the restoration that its own render designed (a cut of that whole master, which is there), once with the cure's (proof.py's finish under
STREHL_RESTORE_FROM). Both through the finish that the owner chose, A2, by its own arithmetic. Codes are of 255, in the finished picture."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(4)
import os, pathlib, tempfile                                                    # noqa: E401,E402
import cv2, numpy as np, tifffile                                               # noqa: E401,E402
HERE = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-engine-recipe/experiments/agent-toolbox-build/engine-recipe')
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
MINE = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else 'G:/strehl-work/tb-engine-recipe/out')
WORK = pathlib.Path(tempfile.mkdtemp(dir=OUT)); os.environ['REMAKE_WORK'] = str(WORK)
LANE, FINISH = HERE.parents[1] / 'quality-fixes-2026-12-18/qf-scarabglints', HERE.parents[2] / 'finishes/green-scarab-a2'
sys.path[:0] = [str(LANE), str(FINISH)]
import mask as M, hand, light as LI, finals as FI                               # noqa: E401,E402
CURE = pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-cure3/master.tiff')
NEW = next(pathlib.Path('G:/strehl-work/qf-scarabglints/whole/green-scarab').glob('hand-*')) / 'master.tiff'
LINE = cv2.imread(str(FINISH / 'chosen/outline.png'), 0)
RECT = {'scarab-3': (6144, 2560, 2816, 2650), 'scarab-2': (5120, 256, 2720, 2740)}      # lying, master px
ROUND, S, CROP = 288, 1024, 400


def cut(file, y, x, h, w):
    m = tifffile.memmap(file, mode='r'); W = m.shape[1]                         # upright[r, c] = m[c, W - 1 - r]
    return np.rot90(np.array(m[x:x + w, W - y - h:W - y]), 1).astype(np.float32)


def a2(v, x0, y0):
    """The finish on a cut of the upright master, less ROUND px on each side; 255 = white. The corner lies on 8."""
    np.save(WORK / 'up.npy', v); np.save(WORK / 'alpha.npy', LINE[y0:y0 + v.shape[0], x0:x0 + v.shape[1]]); LI.D = str(WORK).replace('\\', '/') + '/'
    m = LI.Master(); q = np.array(m.window(ROUND, v.shape[0] - ROUND, ROUND, v.shape[1] - ROUND, FI.A), np.float32) * 255; del m
    return q


for name, (lx, ly, lw, lh) in RECT.items():
    W = tifffile.memmap(CURE, mode='r').shape[1]
    shared = np.load(MINE / f'{name}-one.npy'); h, w = shared.shape[:2]
    x0, y0 = ly + (256 if ly else 0), W - (lx + lw) + 256                       # the upright corner of what proof.py kept
    assert (h, w) == (lw - 512, lh - 256 - (256 if ly else 0)), (shared.shape, name)
    cure, own = cut(CURE, y0, x0, h, w), cut(NEW, y0, x0, h, w)
    yy, xx = np.mgrid[y0:y0 + h, x0:x0 + w]; mixes, masks = [], []
    for v in (own, shared):
        m = hand.less(M.rule(v, cure), xx, yy); masks.append(m); mixes.append(M.mix(v, cure, m))
    step = S - 2 * ROUND; parts = [[], [], []]; done = [np.zeros((h, w, 3), np.float32) for _ in range(3)]; seen = np.zeros((h, w), bool)
    starts = lambda at, n: [*range(-at % 8, n - S, step), (at + n - S) // 8 * 8 - at]     # the last one reaches the far edge
    for j in starts(y0, h):
        for i in starts(x0, w):
            for k, v in enumerate((*mixes, cure)):
                done[k][j + ROUND:j + S - ROUND, i + ROUND:i + S - ROUND] = a2(v[j:j + S, i:i + S], x0 + i, y0 + j)
            seen[j + ROUND:j + S - ROUND, i + ROUND:i + S - ROUND] = True
    a, b, c = (np.round(d) for d in done); lit = seen & (np.maximum(a, b).max(2) > 0); under = lit & (np.maximum(*masks) > 0)
    d = np.abs(a - b).max(2); far = np.abs(a - c).max(2)
    np.savez(OUT / f'{name}-all.npz', a=a.astype(np.uint8), b=b.astype(np.uint8), c=c.astype(np.uint8), under=under, seen=seen, at=(x0, y0))
    say = lambda q, m: f'middle {np.median(q[m]):.0f}, 99 % {np.quantile(q[m], .99):.0f}, 99.9 % {np.quantile(q[m], .999):.0f}, most {q[m].max():.0f}, over 8 on {(q[m] > 8).mean():.3%}'
    print(f'{name}: finished, own against shared, under the mask ({under.sum()} px): {say(d, under)}'); print(f'   on all that is lit: {say(d, lit)}')
    print(f'   for scale, the mix with its own against the cure, under the mask: {say(far, under)}')
    box = lambda q: cv2.boxFilter(np.where(seen, q, 0).astype(np.float32), -1, (CROP, CROP), normalize=False, borderType=cv2.BORDER_CONSTANT)
    H = CROP // 2; inner = np.zeros_like(seen); ys, xs = np.where(seen); inner[ys.min() + H:ys.max() - H + 1, xs.min() + H:xs.max() - H + 1] = True
    q = np.where(inner, box(np.where(under, d, 0)), -1); j, i = np.unravel_index(q.argmax(), q.shape)      # where they part the most
    s = np.s_[j - H:j + H, i - H:i + H]; tiles = [v[s].astype(np.uint8) for v in (a, b)] + [np.clip(np.abs(a[s] - b[s]) * 8, 0, 255).astype(np.uint8), c[s].astype(np.uint8)]
    for t, what in zip(tiles, ('own', 'one', 'apart-x8', 'cure')): cv2.imwrite(str(OUT / f'{name}-{what}.png'), t[..., ::-1])
    cv2.imwrite(str(OUT / f'{name}.png'), np.hstack([np.pad(t, ((0, 0), (0, 6), (0, 0))) for t in tiles[:3]])[..., ::-1])
    print(f'   the crop where they part the most: {x0 + i - H},{y0 + j - H}, {CROP} px at 1:1; in it {say(d[s], np.ones((CROP, CROP), bool))}', flush=True)
for f in WORK.iterdir():
    try: f.unlink()
    except OSError: pass
