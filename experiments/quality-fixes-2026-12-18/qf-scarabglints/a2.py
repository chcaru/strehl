"""A place of the scarab through the owner's finish A2, by the finish's own arithmetic on a cut of the upright master. python -B a2.py <out.png> x,y ...
Checked against the finished file of the cure. Columns: single shot, cure, the mix as the rule gives it, the mix with the places held back by hand, mask's edge."""
from base import *
import mask as M, hand                                                          # noqa: E401
import tempfile                                                       # noqa: E401
SIDE, WORK = 1600, pathlib.Path(tempfile.mkdtemp(dir=G / 'tmp')); os.environ['REMAKE_WORK'] = str(WORK)
sys.path.insert(0, str(HERE.parents[2] / 'finishes/green-scarab-a2'))
import light as LI, finals as FI                                                # noqa: E401,E402
LINE = cv2.imread(str(HERE.parents[2] / 'finishes/green-scarab-a2/chosen/outline.png'), 0)
DONE = cv2.imread('G:/strehl-work/qf-review-scarabglints/final/cure.jpg')[..., ::-1]          # `remake` of the cure's whole master, by the reviewer; a JPG, so off by its packing


def a2(v, x0, y0, x, y, s):
    """s x s px at x, y of the upright master in 16 bits; v: SIDE x SIDE px of light whose corner x0, y0 lies on 8."""
    d = pathlib.Path(tempfile.mkdtemp(dir=WORK)); np.save(d / 'up.npy', v); np.save(d / 'alpha.npy', LINE[y0:y0 + v.shape[0], x0:x0 + v.shape[1]]); LI.D = str(d).replace('\\', '/') + '/'
    m = LI.Master(); return (m.window(y - y0, y - y0 + s, x - x0, x - x0 + s, FI.A) * 65535 + .5).astype(np.uint16)


if __name__ == '__main__':
    name, rows = 'scarab-3', []; w = arms.place(name, 256); X, Y = w.where(0, 0); h, wd = w.shape; on = np.load(G / 'out' / f'both2-{name}.npy', mmap_mode='r'); print('outline', LINE.shape, LINE.dtype, LINE.max())
    f = G / 'out' / 'shot-130-A2.npy'
    if not f.exists():
        np.save(f, arms.finished(name, w, np.array(w.planes[130], np.float32), arms.LAYER | {'STREHL_GLINT_LAYER_CONSERVE': '3', 'STREHL_GLINT_LAYER': 'off'}))
    shot = np.load(f, mmap_mode='r')
    for p in sys.argv[2:]:
        x, y = map(int, p.split(',')); s = 80; x0, y0 = (x - SIDE // 2) // 8 * 8, (y - SIDE // 2) // 8 * 8; C = strip(MASTER['cure'], y0, x0, SIDE, SIDE)
        a, b, c, e = max(X, x0), max(Y, y0), min(X + wd, x0 + SIDE), min(Y + h, y0 + SIDE); in_, of = np.s_[b - y0:e - y0, a - x0:c - x0], np.s_[b - Y:e - Y, a - X:c - X]
        O = np.array(on[of]); m = M.rule(O, C[in_]); yy, xx = np.mgrid[b:e, a:c]; m2 = hand.less(m, xx, yy); arm = {}
        for k, v in (('shot 130', np.array(shot[of])), ('cure', C[in_]), ('mix', M.mix(O, C[in_], m)), ('mix, held by hand', M.mix(O, C[in_], m2)), ('out whole', M.mix(O, C[in_], hand.less(m, xx, yy, [(a_, b_, r_, 0., z_) for a_, b_, r_, _, z_ in hand.HELD])))):
            z = C.copy(); z[in_] = v; arm[k] = a2(z, x0, y0, x - s // 2, y - s // 2, s)
        t = np.asarray(DONE[y - s // 2 - 181:y + s // 2 - 181, x - s // 2 + 44:x + s // 2 + 44]); print(f'{p}: the cure by this way against the finished file: codes of 255, middle {np.median(np.abs(t.astype(float) * 257 - arm["cure"])) / 257:.3f}, most {np.abs(t.astype(float) * 257 - arm["cure"]).max() / 257:.2f}')
        i, j = np.mgrid[:s, :s] - s // 2; q = np.hypot(i, j) < 6; print('   red less green in the spot, codes of 255: ' + ', '.join(f'{k} {(v[q][:, 0].astype(float) - v[q][:, 1]).mean() / 257:+.0f}' for k, v in arm.items()))
        t = [cv2.resize((v >> 8).astype(np.uint8)[..., ::-1], None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST) for v in [*list(arm.values())[:4], arm['mix, held by hand']]]
        k = m2[y - s // 2 - b:y + s // 2 - b, x - s // 2 - a:x + s // 2 - a] > .5
        e4 = t[4].copy(); cv2.drawContours(e4, cv2.findContours(cv2.resize(k.astype(np.uint8), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1); t[4] = e4
        row = np.hstack([np.pad(v, ((0, 4), (0, 4), (0, 0))) for v in t]); bar = np.zeros((18, row.shape[1], 3), np.uint8)
        for n, l in enumerate([f'{p} shot 130', 'cure', 'mix by the rule', 'mix, held by hand', "mask's edge"]):
            cv2.putText(bar, l, (4 + n * (4 * s + 4), 13), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
        rows += [bar, row]
    cv2.imwrite(sys.argv[1], np.vstack(rows))
    import shutil; shutil.rmtree(WORK)
