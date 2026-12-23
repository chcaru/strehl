"""The figure of the note: light and alibi, default and rule, Sternocera, rectangle 0.   python -B show-alibi.py <out.jpg>"""
import sys

import cv2
import numpy as np

import panel as N

Z, V = np.load(N.O + 'arms-st0.npz'), np.load(N.O + 'votes-st0.npz')
names = [str(q) for q in V['names']]
r0, o = N.S.RECTS['st'][0], []
for a in ('default', 'rule'):
    g = np.maximum(Z['g ' + a], 0) * 8 / 15872
    g = (255 * np.clip(g / (1 + g) * 1.25, 0, 1) ** (1 / 2.2)).astype(np.uint8)
    g = cv2.cvtColor(cv2.resize(g, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.COLOR_GRAY2BGR)
    m = cv2.resize((255 * np.clip(N.alibi(V, names.index(a))[0] / 1.5, 0, 1)).astype(np.uint8), g.shape[1::-1], interpolation=cv2.INTER_NEAREST)
    m = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)
    for X, Y in ((4431, 3248), (5775, 2576), (4239, 3088), (4655, 1776), (6559, 3552)):
        c = int((X / 2 - r0[0]) / 2), int((Y / 2 - r0[1]) / 2)
        for q in (g, m):
            cv2.rectangle(q, (c[0] - 16, c[1] - 16), (c[0] + 16, c[1] + 16), (60, 140, 255), 2)
    for q, t in ((g, a + ', green light'), (m, a + ', no single plane explains it = white')):
        cv2.rectangle(q, (0, 0), (470, 24), (0, 0, 0), -1)
        cv2.putText(q, t, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1, cv2.LINE_AA)
    o.append(np.concatenate([g, m], 1))
cv2.imwrite(sys.argv[1], np.concatenate(o), [1, 85])
