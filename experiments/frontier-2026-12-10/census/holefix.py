"""Census lane: the black-hole fix, emulated. The finish chain in Python for a master crop:
placement (DisplayBaseline::place) -> highlight shoulder -> gamut step -> sRGB code + display contrast,
once as the source has it (`l = luma(v).max(0); if l <= 0 return 0`) and once with the placement norm
n = max(luma(v), 0.0722 max(v)) (equal to luma for every colour with no negative channel).

  python holefix.py <tag> <x> <y> <size> [zoom=4]

The gamut step here is a stand-in: the saturation knee toward the neutral of the largest channel with a fixed
limit of 1.6 and then a clamp (the source measures the limit per picture). Control printed: the emulation of
the *current* chain against the real export over the crop's pixels with no negative channel (rms difference in
8-bit codes), so the stand-in's error is known; and the count of exactly-black bright pixels in each arm.
Panels: the real export | emulated current | emulated with the new norm.
"""
import json, pathlib, sys
import numpy as np, tifffile
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import look
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag, x, y, size = pos[0], int(pos[1]), int(pos[2]), int(pos[3]); zoom = int(kv.get('zoom', 4))
p = look.SCR / 'out' / tag / 'master.tiff'
with tifffile.TiffFile(str(p)) as t:
    desc = t.pages[0].description
i = desc.index('{', desc.index('DisplayBaseline')); j = desc.index('}', i)
b = json.loads(desc[i:j + 1])
m = np.asarray(look.master(tag)[y:y + size, x:x + size, :3], np.float64)
LW = np.array([0.2126, 0.7152, 0.0722])
def chain(v, new):
    l = v @ LW
    n = np.maximum(l, 0.0722 * v.max(axis=-1)) if new else l
    s = 1.0 / (b['white'] - b['black'])
    yv = (n - b['black']) * s
    soft = 0.5 * (yv + np.sqrt(yv * yv + 0.004 ** 2))
    gain = np.where(n > 0, np.minimum(soft / np.maximum(n, 1e-30), s) * b['exposure_gain'], 0.0)
    o = v * gain[..., None]
    mx = o.max(axis=-1); k = b['shoulder']
    rolled = np.where(mx > k, k + (1 - k) * (1 - np.exp(-(mx - k) / (1 - k))), mx)
    o = o * np.where(mx > k, rolled / np.maximum(mx, 1e-30), 1.0)[..., None]
    mx = o.max(axis=-1); mn = o.min(axis=-1)
    d = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-30), 0)
    t, pw, limit = 0.8, 1.2, 1.6
    scale = (limit - t) / (((1 - t) / (limit - t)) ** (-pw) - 1) ** (1 / pw)
    comp = np.where(d > t, t + (d - t) / (1 + (np.maximum(d - t, 0) / scale) ** pw) ** (1 / pw), d)
    ratio = np.where(d > t, comp / np.maximum(d, 1e-30), 1.0)
    o = mx[..., None] - (mx[..., None] - o) * ratio[..., None]
    o = np.clip(o, 0, 1)
    e = np.where(o <= 0.0031308, 12.92 * o, 1.055 * o ** (1 / 2.4) - 0.055)
    e = e + (e * e * (3 - 2 * e) - e) * b['contrast']
    return np.clip(e * 255 + 0.5, 0, 255).astype(np.uint8)
real = np.asarray(look.cache8(tag, 'result')[y:y + size, x:x + size])
cur, new = chain(m, False), chain(m, True)
ing = m.min(axis=-1) >= 0
bright = m.max(axis=-1) > 0.05 * b['white']
print('%s (%d, %d, %d): emulated current chain against the engine photograph, in-gamut pixels: rms %.2f codes (n %d)' % (tag, x, y, size, np.sqrt(((cur[ing].astype(float) - real[ing]) ** 2).mean()), ing.sum()))
print('  bright pixels exactly black: engine photograph %d, emulated current %d, emulated with the new norm %d' % ((bright & (real.max(axis=-1) == 0)).sum(), (bright & (cur.max(axis=-1) == 0)).sum(), (bright & (new.max(axis=-1) == 0)).sum()))
print('  pixels the new norm changes among those with no negative channel: %d' % (ing & (cur != new).any(axis=-1)).sum())
tiles = []
for a in (real, cur, new):
    tiles += [np.repeat(np.repeat(a, zoom, axis=0), zoom, axis=1), np.full((size * zoom, 3, 3), 255, np.uint8)]
f = look.SH / ('%s-holefix-engine-vs-emulated-vs-newnorm-x%d-y%d-s%d-x%dview.png' % (tag, x, y, size, zoom))
Image.fromarray(np.concatenate(tiles[:-1], axis=1)).save(f)
print(f)
