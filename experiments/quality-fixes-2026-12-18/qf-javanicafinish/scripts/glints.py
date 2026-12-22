"""The glints of two masters of one capture (with and without the highlight groups, or the roll-off on and off).

    python glints.py top    <master A> <n> <out json>           the n brightest glints of A (peaks of luminance blurred by 1 px)
    python glints.py burnt  <master A> <master B> <level> <out json>   spots of B at or over `level` in luminance, against A

A spot is a connected set of pixels (8 neighbours) of B whose luminance is at or over the level. For each: its area, the
brightest pixel's colour in B and the same pixel in A, and the luminance of A over B summed over the spot.
Neutral means a saturation (largest less smallest channel over the largest) under 0.05.
"""
import json
import sys

import cv2
import numpy as np
import tifffile

LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def sat(p):
    p = np.maximum(p, 0)
    return float((p.max() - p.min()) / max(p.max(), 1e-9))


if __name__ == '__main__':
    A = np.asarray(tifffile.memmap(sys.argv[2]))
    ya = A @ LUM
    if sys.argv[1] == 'top':
        b = cv2.GaussianBlur(ya, (0, 0), 1.0)
        q = np.argwhere(cv2.dilate(b, np.ones((41, 41), np.uint8)) == b)
        q = q[np.argsort(-b[q[:, 0], q[:, 1]])][:int(sys.argv[3])]
        out = [dict(x=int(x), y=int(y), level=round(float(b[y, x]), 3), peak=[round(float(v), 3) for v in A[y, x]]) for y, x in q]
        json.dump(out, open(sys.argv[4], 'w', newline='\n'), indent=0)
        for r in out:
            print(r)
    else:
        B = np.asarray(tifffile.memmap(sys.argv[3]))
        yb, lv = B @ LUM, float(sys.argv[4])
        n, lab, st, _ = cv2.connectedComponentsWithStats((yb >= lv).astype(np.uint8), connectivity=8)
        out = []
        for i in range(1, n):
            x, y, w, h, area = st[i]
            k = lab[y:y + h, x:x + w] == i
            t = np.where(k, yb[y:y + h, x:x + w], -1)
            j = np.unravel_index(t.argmax(), t.shape)
            pb, pa = B[y + j[0], x + j[1]], A[y + j[0], x + j[1]]
            out.append(dict(x=int(x + j[1]), y=int(y + j[0]), area=int(area), b=[round(float(v), 3) for v in pb],
                            a=[round(float(v), 3) for v in pa], sat_b=round(sat(pb), 3), sat_a=round(sat(pa), 3),
                            light=round(float(ya[y:y + h, x:x + w][k].sum() / t[k].sum()), 3)))
        json.dump(out, open(sys.argv[5], 'w', newline='\n'), indent=0)
        s = np.array([[r['sat_b'], r['sat_a'], r['area'], r['light']] for r in out])
        print('spots of B at or over %.2f: %d, %d px; neutral at the brightest pixel: B %d, A %d; median saturation B %.2f, A %.2f; '
              'light of A over B, median %.2f, 90 %% %.2f, largest %.2f' % (
                  lv, len(out), s[:, 2].sum(), (s[:, 0] < .05).sum(), (s[:, 1] < .05).sum(), np.median(s[:, 0]), np.median(s[:, 1]),
                  np.median(s[:, 3]), np.percentile(s[:, 3], 90), s[:, 3].max()))
