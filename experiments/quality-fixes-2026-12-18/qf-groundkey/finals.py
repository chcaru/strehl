"""The three chosen finished pictures, as they are: how much of the animal is exactly black in them. tables/finals.txt

They were not made by Develop: their agents cut the ground away with a matte of their own and set their own tones. So "lit" is read from
Develop's picture of the same master without a key, at the settings of develop.py, laid on by place. The scarab's finished picture is
brighter than that one, so its count of lit places is too low; the others are near. The frames: the Cyphogastra's is written in its
agent's hand.py, the Sternocera's is the whole picture, the scarab's is found here by matching.
"""
import cv2
import numpy as np
import tifffile

import common as K
import outline as O
from measure import T, squares, worst

F = 'G:/strehl-work/finals-2026-12-24/'


def turned(a):
    return np.ascontiguousarray(np.rot90(a, 1))


def outline_of(s):
    p = K.W / 'prep' / (s + '-animal.npy')
    if not p.exists():
        O.CUT[s], O.CLOSE[s] = 14, 5               # the Cyphogastra by night: the same animal as "crossed", less light, less noise
        np.save(p, O.animal(s))
        q = cv2.resize(cv2.imread(str(K.W / 'look' / (s + '-ov.png'))), None, fx=2, fy=2)
        cs, _ = cv2.findContours(np.load(p).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(q, cs, -1, (0, 0, 255), 1)
        cv2.imwrite(str(K.W / 'look' / (s + '-outline.png')), q)
    a = cv2.erode(np.load(p).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)), borderValue=1)
    return K.up(a, 4)


out = []
for s, f in (('night', 'cyphogastra-c-finished.tiff'), ('sternocera', 'sternocera-b-deep.tiff'), ('scarab', 'green-scarab-a2.tif')):
    v = tifffile.imread(F + f)
    v = v.max(-1)
    a, off, on = turned(outline_of(s)), turned(K.code(K.top(s, 'off'))), turned(K.top(s, 'on'))
    h, w = v.shape
    if s == 'night':
        x, y, sc = 100, 604, 1.
    elif s == 'sternocera':
        x, y, sc = 0, 0, 1.
    else:
        g = lambda i: cv2.GaussianBlur(np.sqrt(i.astype(np.float32)), (0, 0), 1)[::8, ::8]
        t, q = g(K.code(v))[200:900, 150:700], g(off)
        r = cv2.matchTemplate(q, t, cv2.TM_CCOEFF_NORMED)
        _, best, _, (i, j) = cv2.minMaxLoc(r)
        x, y = i * 8 - 150 * 8, j * 8 - 200 * 8
        t = K.code(v)[4000:4600, 2500:3100].astype(np.float32)
        q = off[y + 4000 - 40:y + 4600 + 40, x + 2500 - 40:x + 3100 + 40].astype(np.float32)
        r = cv2.matchTemplate(q, t, cv2.TM_CCOEFF_NORMED)
        _, fine, _, (i, j) = cv2.minMaxLoc(r)
        x, y = x + i - 40, y + j - 40
        print('scarab frame at', x, y, 'match %.3f %.3f' % (best, fine))
    pad = lambda m: cv2.copyMakeBorder(m[max(y, 0):y + h, max(x, 0):x + w], max(-y, 0), max(y + h - m.shape[0], 0), max(-x, 0),
                                       max(x + w - m.shape[1], 0), cv2.BORDER_CONSTANT, value=0)
    a, off, on = pad(a) > 0, pad(off), pad(on)
    z = v == 0
    lit = off >= K.LIT
    lost = z & lit & a
    wo = worst(lost, 3)
    out.append('%-28s exactly black inside the animal %.4f %% ; of its lit px %.4f %% (%d px), Develop with its key at the same frame %.4f %% ; 2 or less of 255 '
               '%.4f %% ; worst 64 px squares (x, y in that file, px) %s' % (f, 100 * (z & a).sum() / a.sum(), 100 * lost.sum() / (lit & a).sum(), lost.sum(),
               100 * ((on == 0) & lit & a).sum() / (lit & a).sum(), 100 * ((K.code(v) <= 2) & lit & a).sum() / (lit & a).sum(), wo))
    print(out[-1], flush=True)
(T / 'finals.txt').write_text('\n'.join(out) + '\n', 'utf-8', newline='\n')
