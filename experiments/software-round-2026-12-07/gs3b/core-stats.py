# python core-stats.py <glint dump prefix> [radius 4] [name=x,y,w,h (master px) ...]
"""The glint layer's core candidates, from a dump (plane grid): where the election (e) or the layer
(g) is at least 4 x the body level, the distribution of e/body, g/body, e/white and of the light
ratio q = box(g)/box(e) over (radius + 2) plane px, as the code's conservation test reads it."""
import json, sys
import numpy as np
from scipy import ndimage

P = sys.argv[1]
r = int(sys.argv[2]) if len(sys.argv) > 2 and '=' not in sys.argv[2] else 4
meta = json.loads(open(P + '.json').read())
h, w = meta['h'], meta['w']
ld = lambda s: np.fromfile(f'{P}-{s}.f32', np.float32).reshape(h, w)
e, g, body, core, mask = ld('e'), ld('g'), ld('body'), ld('core'), ld('mask')
k = 2 * (r + 2) + 1
be, bg = ndimage.uniform_filter(e, k), ndimage.uniform_filter(g, k)
regions = [a.split('=') for a in sys.argv[2:] if '=' in a] or [['frame', f'0,0,{2 * w},{2 * h}']]
q = lambda v, p: float(np.percentile(v, p)) if v.size else None
out = {}
for name, xywh in regions:
    x, y, ww, hh = (int(v) // 2 for v in xywh.split(','))
    s = (slice(y, y + hh), slice(x, x + ww))
    E, G, B = e[s], g[s], body[s]
    cand = (np.maximum(E, G) >= 4 * B) & (B > 0)
    ratio = bg[s][cand] / np.maximum(be[s][cand], 1e-6)
    out[name] = {
        'candidates': int(cand.sum()),
        'e_over_body_p10_50_90': [q(E[cand] / B[cand], p) for p in (10, 50, 90)],
        'g_over_body_p10_50_90': [q(G[cand] / B[cand], p) for p in (10, 50, 90)],
        'e_over_white_p10_50_90': [q(E[cand] / meta['white'], p) for p in (10, 50, 90)],
        'q_p10_50_90': [q(ratio, p) for p in (10, 50, 90)],
        'q_over_1.2': float((ratio > 1.2).mean()) if ratio.size else None,
        'core_full': int((core[s] >= 1).sum()), 'core_any': int((core[s] > 0).sum()),
        'mask_share': float((mask[s] > 0).mean()),
    }
print(json.dumps(out, indent=1))
