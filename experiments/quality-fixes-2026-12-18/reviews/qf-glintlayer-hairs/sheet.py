"""Crops, one framing and one tone a row: the line's own plane, the glint's own plane, the master with the layer off, on, on with the ring switch.  python sheet.py <window> <out.png> <half> <zoom> <mark 0|1> i i i ... (numbers in the told list)
The mask's edge and the line are drawn in a last column when mark is 1."""
import sys, json, pathlib, numpy as np, cv2, bench; from orient import AT
def crops(W, T, idx, H, Z, mark, cols=None):
    O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); X, Y = AT[W]; w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; V = {n: np.load(O / f'{W}-m-{n}.npy', mmap_mode='r') for n in ('off', 'on', 'ring')}; m = np.load(O / f'{W}-mask.npy', mmap_mode='r'); R = []
    for i in idx:
        o = T[i]; y, x = o['at'][1] - Y, o['at'][0] - X; s = np.s_[y - H:y + H, x - H:x + H]; C = [('hair plane %d' % o['plane'], w.planes[o['plane']][s]), ('glint plane %d' % o['glint'], w.planes[o['glint']][s]), ('layer off %.2f' % o['in']['off'], V['off'][s]), ('layer on %.2f' % o['in']['on'], V['on'][s]), ('ring %.2f' % o['in']['ring'], V['ring'][s])]; C = [(n, np.asarray(c).astype(float)) for n, c in C]
        r = C[2][1]; k = .3 / max(np.median(r[..., 1]), 5); md = np.median(r.reshape(-1, 3), 0); wb = .5 + .5 * md.mean() / np.maximum(md, 1); f = lambda c: (255 * np.minimum((lambda q: q / (1 + q) * 1.25)(np.maximum(c * wb, 0) * k), 1) ** (1 / 1.8)).astype(np.uint8); ims = []
        if mark: C.append(('line, mask', r))
        for n, c in C:
            a = f(c).repeat(Z, 0).repeat(Z, 1).copy()
            if n == 'line, mask':
                e = (np.asarray(m[s]) > .5).astype(np.uint8).repeat(Z, 0).repeat(Z, 1); a[(e > 0) & (cv2.erode(e, np.ones((3, 3))) == 0)] = (255, 60, 255)
                for p in o['px']: cv2.circle(a, ((p[1] - x + H) * Z + Z // 2, (p[0] - y + H) * Z + Z // 2), 1, (255, 0, 0), -1)
            a = np.pad(a, ((16, 2), (0, 3), (0, 0))); cv2.putText(a, n if n != C[0][0] else '%d %s' % (i, n), (2, 12), 0, .4, (255, 255, 255), 1); ims.append(a)
        R.append(np.hstack(ims))
    return np.vstack(R)
if __name__ == '__main__':
    W, out, H, Z, mark = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); T = json.load(open(f'G:/strehl-work/qf-review-pitfit/out/{W}-told.json')); cv2.imwrite(out, crops(W, T, list(map(int, sys.argv[6:])), H, Z, mark)[..., ::-1])
