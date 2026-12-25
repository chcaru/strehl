"""Crops side by side at 3x: a plane, and pictures. All with one display: white of the green's 5x middle.   sheet(window, [(x,y,plane)], names, file)"""
import numpy as np, cv2, bench, pathlib, last5 as l; from orient import upright, AT
REF = 'G:/strehl-work/qf-pitdiscs/ref/'; T = np.array([2, 1, 1.6]); PIC = {'today': '-today', 'reviewed': '-q3', 'round 4': '-q3-r4'}
def show(v, top): x = np.clip(v * T / top, 0, 1); return (np.where(x < .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055) * 255).astype(np.uint8)
def cut(a, x, y, r, at): i, j = y - at[1], x - at[0]; o = np.zeros((2 * r, 2 * r, 3), np.float32); i0, j0 = max(i - r, 0), max(j - r, 0); c = np.asarray(a[i0:i + r, j0:j + r]); o[i0 - i + r:i0 - i + r + c.shape[0], j0 - j + r:j0 - j + r + c.shape[1]] = c; return o
def sheet(W, places, names, file, r=40, big=4, extra={}, top=None, label=True):
    w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; at = AT[W]; A = {n: np.load(REF + W + PIC[n] + '.npy', mmap_mode='r') for n in names if n in PIC} | extra; rows = []
    for x, y, k in places:
        c = [cut(A[n], x, y, r, at) for n in names]; p = [cut(w.planes[k], x, y, r, at)] if k is not None else []; t = top or float(np.clip(5 * np.median(cut(A[names[0]], x, y, r, at)[..., 1]), 150, 8000)); im = [np.pad(show(v, t).repeat(big, 0).repeat(big, 1), ((0, 4), (0, 4), (0, 0)), constant_values=90) for v in p + c]; row = np.concatenate(im, 1).copy()
        if label: cv2.putText(row, '%d,%d %s' % (x, y, 'plane %d | ' % k + ' | '.join(names) if k is not None else ''), (4, 12), 0, .42, (255, 255, 0), 1)
        rows.append(row)
    cv2.imwrite(file, np.concatenate(rows)[..., ::-1])
def plane_at(W, x, y): z = np.load(f'G:/strehl-work/qf-review-pitdiscs-3/run/{W}/out/blocks.npz')['s2']; at = AT[W]; return int(z[min((y - at[1]) // 24, z.shape[0] - 1), min((x - at[0]) // 24, z.shape[1] - 1)])
