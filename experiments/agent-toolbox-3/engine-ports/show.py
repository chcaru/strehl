"""Masters shown through one fixed transform, without Develop: exposure, a black, a shoulder on the largest channel
(the hue is kept), the sRGB curve.

    python -B show.py whole <out.jpg> <turn 0|1> <EV> <black> <long edge> <master> [<master> ...]
    python -B show.py crops <out.png> <turn 0|1> <EV> <black> <x,y,w,h;...> <master> [<master> ...]
`turn 1` turns the picture a quarter to the left (the beetle's head up). Crops are native pixels of the turned picture.
"""
import sys
import numpy as np
import tifffile
from PIL import Image


def curve(v, ev, black):
    v = np.maximum(v * 2.0 ** ev - black, 0)
    p = v.max(-1, keepdims=True)
    k = .6
    t = np.where(p > k, k + (1 - k) * (1 - np.exp(-(p - k) / (1 - k))), p)
    v = v * (t / np.maximum(p, 1e-9))
    v = np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
    return (np.clip(v, 0, 1) * 255 + .5).astype('u1')


def main(kind, out, turn, ev, black, how, *masters):
    turn, ev, black, gap = int(turn), float(ev), float(black), 10
    ms = [tifffile.memmap(p, mode='r') for p in masters]
    rows = []
    if kind == 'whole':
        row = []
        for m in ms:
            k = max(1, int(np.ceil(max(m.shape[:2]) / int(how))))
            h, w = m.shape[0] // k * k, m.shape[1] // k * k
            a = np.concatenate([np.asarray(m[i:i + k * 40, :w][:(min(i + k * 40, h) - i) // k * k], 'f4')
                                .reshape(-1, k, w // k, k, 3).mean((1, 3)) for i in range(0, h, k * 40)])
            im = np.rot90(curve(a, ev, black), turn)
            row += [im, np.full((im.shape[0], gap, 3), 70, 'u1')]
        Image.fromarray(np.hstack(row[:-1])).save(out, quality=93)
        return
    for s in how.split(';'):
        x, y, w, h = map(int, s.split(','))
        assert max(w, h) <= 400
        row = []
        for m in ms:
            W = m.shape[1]
            a = np.rot90(m[x:x + w, W - y - h:W - y]) if turn else m[y:y + h, x:x + w]
            row += [curve(np.asarray(a, 'f4'), ev, black), np.full((h, gap, 3), 70, 'u1')]
        rows += [np.hstack(row[:-1]), np.full((gap, sum(r.shape[1] for r in row[:-1]), 3), 70, 'u1')]
    Image.fromarray(np.vstack(rows[:-1])).save(out)


main(*sys.argv[1:])
