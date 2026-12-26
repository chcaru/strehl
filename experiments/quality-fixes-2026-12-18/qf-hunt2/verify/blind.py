"""Step 1: one row for each blind place: the single sharp shot (inside a window), the merge, the picture as chosen or developed.

One framing and one display for shot and merge (the same stops for both, set from the merge); the picture is shown as it is.
The box asked for is marked by ticks at the edge of the frame, outside the picture.
"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import csv
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import numpy as np
import cv2

OUT = pathlib.Path('G:/strehl-work/qf-hunt2/verify/blind')


def cells(s, pic, x, y, box):
    """x, y: the middle, in upright master px."""
    n = int(max(box * 1.3, 150)) // 2 * 2
    a, b = x - n // 2, y - n // 2
    M = mat.linear(s, max(a, 0), max(b, 0), n, n)
    st = float(np.clip(np.log2(.6 / max(np.percentile(M, 99), 1e-4)), 0, 3))
    X, Y = mat.corner(s) if s in mat.SUBJECTS else (0, 0)
    H, W = mat.shape(s) if s in mat.SUBJECTS else (0, 0)
    inside = a >= X and b >= Y and a + n <= X + W and b + n <= Y + H
    out, t = [], []
    if inside:
        k = mat.sharp(s, x, y)
        out.append(mat.show(mat.shot(s, k, a, b, n, n), st)); t.append(f'shot {k}')
    out.append(mat.show(M, st)); t.append(f'merge +{st:.1f}')
    if s in mat.FINAL:
        fx, fy = mat.frame(s)
        f = mat.final(s, max(a - fx, 0), max(b - fy, 0), n, n)
        out.append((f >> 8).astype(np.uint8)); t.append('chosen')
    elif inside:
        q = mat.seen(s)[b - Y:b - Y + n, a - X:a - X + n]
        out.append(np.array(q)); t.append('developed')
    if pic == 'seen' and s in mat.FINAL and inside:
        out.append(np.array(mat.seen(s)[b - Y:b - Y + n, a - X:a - X + n])); t.append('developed')
    return out, t, n


if __name__ == '__main__':
    mat.guard()
    OUT.mkdir(exist_ok=True)
    rows = list(csv.DictReader(open(mat.SHARED / 'blind.csv')))
    a, b = int(sys.argv[1]), int(sys.argv[2])
    for r in rows[a - 1:b]:
        s, x, y, box = r['subject'], int(r['x']), int(r['y']), int(r['box'])
        c, t, n = cells(s, r['picture'], x, y, box)
        z = max(2, round(450 / n))
        t[0] = f"#{r['number']} {s} {r['picture']} box {box} n{n} | " + t[0]
        try:
            im = mat.row(c, t, z)
        except Exception as e:
            print(r['number'], [q.shape for q in c], e); continue
        cv2.imwrite(str(OUT / f"{int(r['number']):02d}.png"), im[..., ::-1])
        print(r['number'], s, n, z, im.shape, flush=True)
