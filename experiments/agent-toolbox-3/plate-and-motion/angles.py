"""How far a stack can be looked at from the side: python angles.py <out-dir>. Views at 0, the lens's own cone,
and three times past it, with native crops at two edges of depth; and the two ends of the cone as a stereo pair."""
import sys
import numpy as np
from PIL import Image
import films
from films import CONE, L, STEP, fold, r, encode8, np
from reel import P3_709
out = sys.argv[1] + '/'
def view(deg):
    v = L(fold(r, (STEP * np.tan(np.radians(deg)), 0), about=105, planes=range(26, 172)))
    return encode8(np.maximum(v @ P3_709.T, 0))
v = {d: view(d) for d in (-CONE, 0, CONE, 3 * CONE)}
Image.fromarray(np.concatenate([v[CONE], v[-CONE]], 1)[:, 150:-150]).save(out + 'pair-crossed.jpg', quality=90)
for name, x, y in (('head', 440, 190), ('knee', 240, 860), ('side', 640, 700)):
    Image.fromarray(np.concatenate([v[d][y:y + 300, x:x + 300] for d in (0, CONE, 3 * CONE)], 1)).save(out + f'angle-{name}-{x}-{y}.png')
