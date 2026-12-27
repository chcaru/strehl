"""The same two folds carried on to the finished picture (glint layer, restoration, colour) by the bench's finish.     python finished.py <program> <window> <before> <after> <file.jpg> <stops> x,y,shot ..."""
from common import *
from bench import finish, render
from report import got

if __name__ == '__main__':
    program, name, before, after, to, st = sys.argv[1:7]; w = Window(STORE / KEPT[name], program=program, store=OUT / 'store', turn=1); x0, y0, wide, high = w._rect
    w = Window(STORE / KEPT[name], program=program, store=OUT / 'store', turn=1, place=[x0 + 256, y0 + 256, wide - 512, high - 512]); X, Y = w.where(0, 0); f = {}    # finish asks for 256 px from a cut edge
    for n in (before, after):
        p = OUT / 'folds' / f'finished-{name}-{n}.npy'
        if not p.exists():
            with render.held('glintnet finish', need=14): v = finish(w, light=np.array(got(name, n)), filled_by=w.build).light
            np.save(p, np.ascontiguousarray(v))
        f[n] = np.load(p, mmap_mode='r')
        r = net.score(net.codes(np.array(f[n]), 2.), 2)
        print(said('finished ' + n, *r), flush=True)
    d = np.abs(net.codes(np.array(f[before])) - net.codes(np.array(f[after]))).max(-1); print('codes moved as shown plainly: over 2 at %.2f %%, over 8 at %.2f %%, over 32 at %.3f %% of the px' % tuple(100 * (d > t).mean() for t in (2, 8, 32)))
    rows, h = [], 40
    for s in sys.argv[7:]:
        x, y, k = (int(q) for q in s.split(',')); c = np.s_[y - Y - h:y - Y + h, x - X - h:x - X + h]
        rows.append(net.mat.row([net.mat.show(linear(w.planes[w.numbers.index(k)][c], name), float(st))] + [net.mat.show(np.array(f[n][c]), float(st)) for n in (before, after)], ['shot %d' % k, '%d, %d finished, before' % (x, y), 'after'], 4))
    q = (len(rows) + 1) // 2; out = np.hstack([np.vstack(rows[:q]), np.vstack(rows[q:] + [np.zeros_like(rows[0])] * (2 * q - len(rows)))]) if len(rows) > 3 else np.vstack(rows)
    cv2.imwrite(to, out[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]); print(to, out.shape)
