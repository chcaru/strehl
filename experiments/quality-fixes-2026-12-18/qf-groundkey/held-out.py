"""The rule "flat" on four subjects that no number of it was chosen on. The two close-ups of the weevil are those that broke the rule of lane
qf-darkskin, which asks for them as the first trial of any new rule. No outline exists for them: what a piece is, the eye says.

    python held-out.py [SUBJECT ...]       tables/held-out.txt ; look/SUBJECT-kept.png: red black that stays, green black that is given back
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile

import common as K
import cure
import develop
import outline as O
from measure import T

I = pathlib.Path('C:/strehl-scratch/impl')
NEW = {'closeup': I / 'qf-glintsquares/runs/n11-new-rim/master.tiff', 'tile': I / 'qf-closeupp0/runs/svpf/master.tiff',
       'butterfly': I / 'qf-glintsquares/runs/bfly-new-rim/master.tiff', 'weevil': I / 'qf-glintsquares/runs/gw-new-rim/master.tiff'}
develop.MASTER.update(NEW)

if __name__ == '__main__':
    text = []
    for s in sys.argv[1:] or NEW:
        y, k = K.lum(s), K.key_of(s)
        m = cure.share(s)
        g, cut = cure.flat_ground(s)
        dark = cure.any_cell(m >= 1)
        r = g.copy()
        for _ in range(cure.GO):
            r |= (cv2.dilate(r.astype(np.uint8), cure.E(1)) > 0) & dark
        new = m * cure.soft(r)
        old, kept = m >= 1, new >= 1
        lab, st = O.pieces(old, 4)[1:3]
        d = cv2.distanceTransform(np.pad(old, 1, constant_values=True).astype(np.uint8), cv2.DIST_L2, 5)[1:-1, 1:-1]
        text.append('%s: pedestal %.2f DN, level %.2f DN, cut %.1f ; black today %.2f %% of the frame, with "flat" %.2f %%'
                    % (s, k['pedestal'] * K.DN, k['threshold'] * K.DN, cut, 100 * old.mean(), 100 * kept.mean()))
        for i in np.argsort(-st[:, 4])[:26]:
            if i == 0 or st[i, 4] < 2000:
                continue
            x, yy, w, h, a = st[i]
            q = lab[yy:yy + h, x:x + w] == i
            e = np.where(q, d[yy:yy + h, x:x + w], 0)
            py, px = np.unravel_index(np.argmax(e), e.shape)
            text.append('  %9d px, disc %4.0f px at %d,%d ; stays black %.1f %%' % (a, e.max(), x + px, yy + py, 100 * kept[yy:yy + h, x:x + w][q].mean()))
        print('\n'.join(text), flush=True)
        v = np.stack([K.lum(s)] * 3, -1) if False else np.asarray(K.master(s)[::8, ::8]).copy()
        v = np.clip(v / (12 * (k['pedestal'] + k['threshold'])), 0, 1) ** (1 / 2.2)
        o = (v[..., ::-1] * 255).astype(np.uint8).copy()
        a, b = kept[::8, ::8], (old & ~kept)[::8, ::8]
        o[a] = o[a] // 2 + np.array((0, 0, 90), np.uint8)
        o[b] = o[b] // 3 + np.array((0, 160, 0), np.uint8)
        for i in range(0, 1188, 100):
            cv2.putText(o, str(i * 8), (i, 8), 0, .3, (0, 255, 255), 1)
        for i in range(0, 792, 50):
            cv2.putText(o, str(i * 8), (0, i + 8), 0, .3, (0, 255, 255), 1)
        cv2.imwrite(str(K.W / 'look' / (s + '-kept.png')), o)
    (T / 'held-out.txt').write_text('\n'.join(text) + '\n', 'utf-8', newline='\n')
