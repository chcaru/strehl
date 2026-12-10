"""Census lane: a glint in the master against the single highlight-tier frame (short exposure, unclipped) and
the base frame of the same plane, on the master's lattice, one transform.

  python hlview.py <tag> <stack> <x> <y> [size=120] [zoom=4] [white=8] [plane=auto]

Panels: master | base plane (its clipped pixels painted mid-grey) | highlight plane scaled by the shutter
ratio. The colour fit comes from the base plane's unclipped pixels against the master; the highlight plane uses
the same fit times the shutter ratio. Display: value / (tone white x white) -> sRGB, nearest zoom.
The plane is the nearest plane to the depth map's median at the crop that has a highlight group.
"""
import os, pathlib, sys
import numpy as np, tifffile
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import frames, look
from stackview import show
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag, stack, x, y = pos[0], pos[1], int(pos[2]), int(pos[3])
size, zoom, wh = int(kv.get('size', 120)), int(kv.get('zoom', 4)), float(kv.get('white', 8))
P = frames.Placer(tag, stack)
import common
hl = {g['plane']: g for g in common.groups(stack) if g['tier'] != 'base' and g['members'] == 4 and g['plane'] is not None}
d = tifffile.imread(str(frames.SCR / 'out' / tag / 'result.depth.tif'))
k0 = float(np.median(d[0, y // 16:(y + size) // 16 + 1, x // 16:(x + size) // 16 + 1]))
cands = sorted(hl, key=lambda p: abs((p - 1) - k0))
k = int(kv['plane']) if 'plane' in kv else cands[0] - 1
base, clip, wb = P.plane_crop(k, x, y, size, size)
ratio = P.groups[k + 1]['shutter'] / hl[k + 1]['shutter']
keep = P.groups[k + 1]
P.groups[k + 1] = hl[k + 1]
high, clip_h, _ = P.plane_crop(k, x, y, size, size)
P.groups[k + 1] = keep
m = np.asarray(look.master(tag)[y:y + size, x:x + size, :3], np.float64)
white, _ = look.master_white(tag)
M = frames.fit_colour(base[~clip].astype(np.float64), m[~clip])
b = (base @ M.T) / (white * wh); b[clip] = 0.2
h = (high @ M.T) * ratio / (white * wh)
f = look.SH / ('%s-glint-master-base-highlight-plane%d-x%d-y%d-s%d-x%dview-white%g.png' % (tag, k, x, y, size, zoom, wh))
Image.fromarray(show([m / (white * wh), b, h], zoom)).save(f)
print('depth median %.1f, plane %d, shutter ratio %.0f, base clipped share %.3f, highlight clipped share %.4f' % (k0, k, ratio, clip.mean(), clip_h.mean()))
L = np.array([0.2126, 0.7152, 0.0722])
mm, hh = (m @ L) / white, ((high @ M.T) * ratio @ L) / white
print('master luminance p50 / p99 / max %.2f / %.2f / %.2f tone whites; highlight frame %.2f / %.2f / %.2f' % (np.median(mm), np.percentile(mm, 99), mm.max(), np.median(hh), np.percentile(hh, 99), hh.max()))
print(f)
