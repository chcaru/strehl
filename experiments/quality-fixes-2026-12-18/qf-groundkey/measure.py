"""How much of the animal the key turns black.

    python measure.py [ARM ...]        every subject, developed pictures dev/SUBJECT-ARM.tiff against dev/SUBJECT-off.tiff ; tables/measure-ARM.txt

lit     the brightest channel of the picture without the key is 8 of 255 or more
lost    lit without the key, exactly 0 in all three channels (16 bit) with it
inside  the outline drawn in by 12 px, since the outline stands 5 to 10 px off the animal (outline.py). "as drawn" stands beside it.
square  the most lost pixels in any 64 px square, at any place, not on a grid
"""
import json
import pathlib
import sys

import cv2
import numpy as np

import common as K
from common import W

T = pathlib.Path(__file__).parent / 'tables'
DEEP = 3                                 # cells of 4 px


def inside(s, deep=DEEP):
    a = np.load(W / 'prep' / (s + '-animal.npy')).astype(np.uint8)
    if deep:
        a = cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * deep + 1,) * 2), borderValue=1)
    return K.up(a, 4) > 0


def squares(b, n=64):
    """Count of b in the n px square whose top left corner is at each place."""
    c = cv2.boxFilter(b.astype(np.float32), -1, (n, n), anchor=(0, 0), normalize=False, borderType=cv2.BORDER_CONSTANT)
    return c[:b.shape[0] - n + 1, :b.shape[1] - n + 1]


def worst(b, k=6, n=64, apart=300):
    c = squares(b, n).copy()
    out = []
    for _ in range(k):
        y, x = np.unravel_index(np.argmax(c), c.shape)
        if c[y, x] < 1:
            break
        out.append((int(x), int(y), int(round(float(c[y, x])))))
        c[max(y - apart, 0):y + apart, max(x - apart, 0):x + apart] = 0
    return out


def count(s, off, on, a, drawn):
    lit = K.code(off) >= K.LIT
    lost = lit & (on == 0)
    la = lit & a
    q = K.code(on)
    r = dict(animal_share=100 * float(a.mean()), lit_share=100 * float(la.sum() / a.sum()), lost_pct=100 * float((lost & a).sum() / la.sum()),
             lost_px=int((lost & a).sum()), lost_drawn_pct=100 * float((lost & drawn).sum() / (lit & drawn).sum()),
             dimmed_pct=100 * float((la & (on > 0) & (q < K.LIT)).sum() / la.sum()), to2_pct=100 * float((la & (q <= 2)).sum() / la.sum()),
             worst=worst(lost & a))
    return r


if __name__ == '__main__':
    T.mkdir(exist_ok=True)
    for arm in sys.argv[1:] or ['on']:
        res, lines = {}, []
        for s in K.SUBJ:
            if not (W / 'dev' / ('%s-%s.tiff' % (s, arm))).exists():
                continue
            r = res[s] = count(s, K.top(s, 'off'), K.top(s, arm), inside(s), inside(s, 0))
            w = r['worst'][0] if r['worst'] else (0, 0, 0)
            lines.append('%-11s lost %.4f %% of the lit animal (%d px; as drawn %.4f %%), left under 8 but not black %.3f %%, to 2 or less %.3f %%; '
                         'worst 64 px square %d px at %d,%d; animal %.1f %% of the frame, lit %.1f %% of it'
                         % (s, r['lost_pct'], r['lost_px'], r['lost_drawn_pct'], r['dimmed_pct'], r['to2_pct'], w[2], w[0], w[1], r['animal_share'], r['lit_share']))
            print(lines[-1], flush=True)
        (T / ('measure-%s.txt' % arm)).write_text('\n'.join(lines) + '\n', 'utf-8', newline='\n')
        (T / ('measure-%s.json' % arm)).write_text(json.dumps(res, indent=1) + '\n', 'utf-8', newline='\n')
