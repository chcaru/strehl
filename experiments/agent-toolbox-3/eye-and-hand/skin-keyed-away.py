"""How much of the animal does a finished picture hold at exact black, where the focus evidence says animal?

    python skin-keyed-away.py STACK PICTURE16.png OUT.png     (PICTURE as captured, full size, 16 bit; not turned)

Counts px at 0 in all channels inside the outline by focus, more than 24 px from its rim, and shows the places that hold
most of them: the picture with shadows lifted by five stops, and the same with the lost skin in red."""
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit3'))
import hand                                                                                             # noqa: E402

p = hand.open_stack(sys.argv[1])
W, H = p.stack.size
a = cv2.imread(sys.argv[2], cv2.IMREAD_UNCHANGED)[..., 2::-1]
assert a.shape[:2] == (H, W), a.shape
body = (p.body.whole(4)[..., 0] > .5).astype(np.uint8)
deep = cv2.erode(body, np.ones((13, 13), np.uint8)) > 0
black = (a.max(-1) == 0).reshape(H // 4, 4, W // 4, 4).mean((1, 3))
lost = black * deep
print('exact black: %.2f %% of the ground, %.3f %% of the animal more than 24 px inside its outline' % (
    100 * black[body == 0].mean(), 100 * lost.sum() / deep.sum()))
B = 100
m = lost[:H // 4 // B * B, :W // 4 // B * B].reshape(H // 4 // B, B, -1, B).mean((1, 3))
tiles = []
for i in np.argsort(-m.ravel())[:3]:
    y, x = np.unravel_index(i, m.shape)
    y, x = y * B * 4, x * B * 4
    print('  box %d, %d, 400 x 400 as captured: %.1f %% lost' % (x, y, 100 * m.ravel()[i]))
    c = a[y:y + 400, x:x + 400].astype(np.float32) / 65535
    raw = np.maximum(p.rgb.at(hand.Win(x, y, 400, 400, 1)), 0)
    lift = np.clip(c * 6, 0, 1) * 255
    r = lift.copy()
    r[c.max(-1) == 0] = r[c.max(-1) == 0] * .3 + np.array([200, 0, 0])
    tiles.append(np.hstack([np.clip(raw * 32, 0, 1) ** (1 / 2.2) * 255, lift, r]))
Image.fromarray(np.vstack(tiles).astype(np.uint8)).save(sys.argv[3])
