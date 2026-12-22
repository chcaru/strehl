"""Finding B, which step makes the neutral cores: python findb.py name=master ...
At the lane's 8 single-shot places: pixels in the box (1 px wider) whose three channels agree within 2 % and are over 0.05, the darkest
luminance inside against the rim's, camera blue inside against its ceiling. And over the frame, the same neutral test at every place over 8 x body."""
import json, sys
import numpy as np
from rl import CAM_FROM_OUT, LANE, master
L = json.load(open(LANE / 'counts/n11-svpf.json'))['list']
for a in sys.argv[1:]:
    n, p = a.split('=', 1); m = master(p); print('==', n); tot = 0
    for d in L:
        x, y, w, h = d['box']; c = np.asarray(m[y - 1:y + h + 1, x - 1:x + w + 1], np.float64); cam = c @ CAM_FROM_OUT.T
        q = (np.ptp(c, axis=-1) < .02 * c.max(-1)) & (c.max(-1) > .05); tot += q.any()
        lum = c @ [.2126, .7152, .0722]; i = np.unravel_index(cam[..., 2].argmax(), q.shape)
        print(d['x'], d['y'], 'neutral px', int(q.sum()), '| largest camera blue %.3f, there RGB %s' % (cam[i][2], np.round(c[i], 2)), '| neutral px at', np.round(c[q][:3, 1], 2), '| largest BT.709 blue %.2f, luminance %.2f' % (c[..., 2].max(), lum.max()))
    print('places with a neutral core', tot, 'of', len(L))
