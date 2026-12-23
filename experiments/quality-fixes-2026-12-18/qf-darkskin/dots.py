"""The dots on the empty ground against the darkest skin, in the key's own light (over the pedestal, Gaussian 3 px).

    python dots.py       per subject: dots per megapixel over each level, their peaks, the share of skin under the same level

A dot is a local maximum of that light over 17 px on ground 96 px clear of the animal, over the ground's own 99 % level. Skin is the hand
outline drawn in by 48 px (stern, jav) or the focus outline (the rest); its light is taken after the key's 8 px maximum, as the key reads it.
"""
import json

import cv2
import numpy as np

import arms as A
import common as K
import outline as O

for s in K.SUBJ:
    d = json.loads((K.S / 'prep' / (s + '-key.json')).read_text())
    f = O.from_contrast(K.depthmap(s)[1])
    hp = K.S / 'prep' / (s + '-hand.npy')
    t = np.load(hp).reshape(396, 2, 594, 2).mean((1, 3)) >= .5 if hp.exists() else f
    skin = A.px(cv2.erode(t.astype(np.uint8), O.round_(3), borderValue=1)) > .5
    ground = A.px(cv2.dilate((t | f).astype(np.uint8), O.round_(6))) < .5
    b = K.blurred(K.luminance(s), d['pedestal'])
    k = cv2.dilate(b, K.disc(8))
    top = (b >= cv2.dilate(b, np.ones((17, 17), np.uint8))) & ground
    g = np.percentile(b[ground][::7], (50, 99))
    p = np.sort(b[top & (b > g[1])])[::-1] / d['threshold']
    mp = ground.sum() / 1e6
    q = np.sort(k[skin][::11]) / d['threshold']
    print('%-5s ground %.1f Mpx; light in units of the threshold: ground 50 %% %.2f 99 %% %.2f; dots %.0f per Mpx, peaks 50/90/99 %% %.2f %.2f %.2f; '
          'skin 0.5/1/2/5 %% %.2f %.2f %.2f %.2f' % (s, mp, *(g / d['threshold']), len(p) / mp, *np.percentile(p, (50, 90, 99)), *np.percentile(q, (.5, 1, 2, 5))))
    print('      level: dots over it per Mpx / skin under it %:', '  '.join('%.2f: %.1f / %.2f' % (l, (p > l).sum() / mp, 100 * (q <= l).mean())
                                                                       for l in (.1, .2, .3, .5, .7, 1, 2, 4)), flush=True)
