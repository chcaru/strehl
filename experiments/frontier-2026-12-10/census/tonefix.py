"""Census lane: what a subject-anchored default tone would look like (an illustration for the owner's
decision, not a proposal of exact constants).

  python tonefix.py <tag> overview [reduce=8]
  python tonefix.py <tag> crop <x> <y> [size=400]

Left: the current finish emulated (placement to the 99.9th-percentile white, shoulder with 0.2 of room,
display contrast 0.55; the black-hole norm fixed so holes do not distract). Right: the alternative:
  1. exposure: the subject's median luminance (pixels the left picture does not render black) is placed at
     display-linear `mid` (default 0.10, code 89), never darker than the current placement, at most +5 stops;
  2. a long shoulder on luminance: Y' = Y (1 + Y / W^2) / (1 + Y) with W = the picture's 99.99th-percentile
     placed luminance (extended Reinhard: W lands on 1), applied above a toe-preserving blend so values under
     `mid` keep their exposure;
  3. path to white: the colour is c' = Y' ((c / Y)^s) renormalised, with s falling from 1 to 0.45 as the
     luminance compression Y / Y' rises from 1 to 16, so a strongly compressed glint goes toward white instead
     of staying a flat saturated patch;
  4. the same sRGB coding; display contrast 0.25.
The numbers printed: subject median code and share below code 32, both arms; share of subject pixels with a
channel >= 250, both arms.
"""
import json, pathlib, sys
import numpy as np, tifffile
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import look
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag, mode = pos[0], pos[1]
p = look.SCR / 'out' / tag / 'master.tiff'
with tifffile.TiffFile(str(p)) as t:
    desc = t.pages[0].description
i = desc.index('{', desc.index('DisplayBaseline')); b = json.loads(desc[i:desc.index('}', i) + 1])
m = look.master(tag)
LW = np.array([0.2126, 0.7152, 0.0722])
s0 = 1.0 / (b['white'] - b['black'])
def encode(o, contrast):
    o = np.clip(o, 0, 1)
    e = np.where(o <= 0.0031308, 12.92 * o, 1.055 * o ** (1 / 2.4) - 0.055)
    return np.clip((e + (e * e * (3 - 2 * e) - e) * contrast) * 255 + 0.5, 0, 255).astype(np.uint8)
def place(v):
    l = v @ LW; n = np.maximum(l, 0.0722 * v.max(axis=-1))
    yv = (n - b['black']) * s0
    soft = 0.5 * (yv + np.sqrt(yv * yv + 0.004 ** 2))
    return v * np.where(n > 0, np.minimum(soft / np.maximum(n, 1e-30), s0), 0.0)[..., None]
def knee_clip(o):
    mx = o.max(axis=-1); mn = o.min(axis=-1)
    d = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-30), 0)
    t, pw, limit = 0.8, 1.2, 1.6
    scale = (limit - t) / (((1 - t) / (limit - t)) ** (-pw) - 1) ** (1 / pw)
    comp = np.where(d > t, t + (d - t) / (1 + (np.maximum(d - t, 0) / scale) ** pw) ** (1 / pw), d)
    return np.clip(mx[..., None] - (mx[..., None] - o) * np.where(d > t, comp / np.maximum(d, 1e-30), 1.0)[..., None], 0, 1)
def current(v):
    o = place(v); mx = o.max(axis=-1); k = b.get('shoulder')
    if k is None:
        return encode(knee_clip(o), b['contrast'])
    rolled = np.where(mx > k, k + (1 - k) * (1 - np.exp(-(mx - k) / (1 - k))), mx)
    return encode(knee_clip(o * np.where(mx > k, rolled / np.maximum(mx, 1e-30), 1.0)[..., None]), b['contrast'])
# picture statistics on a lattice
lat = np.asarray(m[::12, ::12, :3], np.float64)
pl = place(lat); Yl = np.maximum(pl @ LW, 0)
subj = np.asarray(look.cache8(tag, 'dev')[::12, ::12]).max(axis=-1) > 0     # the default export's kept pixels (ground key)
mid = float(kv.get('mid', 0.10))
gain = float(np.clip(mid / max(np.median(Yl[subj]), 1e-9), 1.0, 32.0))
W = float(np.percentile(Yl[subj] * gain, 99.99))
def proposed(v):
    o = place(v) * gain
    Y = np.maximum(o @ LW, 1e-9)
    Yr = Y * (1 + Y / (W * W)) / (1 + Y)
    # keep the exposure of everything under mid: blend the curve in between mid and 4 mid
    w = np.clip((Y - mid) / (3 * mid), 0, 1); w = w * w * (3 - 2 * w)
    Yt = Y * (1 - w) + Yr * w
    comp = Y / np.maximum(Yt, 1e-9)
    s = 1 - 0.55 * np.clip(np.log2(np.maximum(comp, 1)) / 4, 0, 1)
    c = np.maximum(o, 0) / Y[..., None]
    c = c ** s[..., None]
    c = c / np.maximum(c @ LW, 1e-9)[..., None]
    return encode(knee_clip(c * Yt[..., None]), 0.25)
def stats(name, img):
    y = img @ LW; z = subj
    print('  %-9s subject median luma code %.0f, below code 32: %.3f, with a channel >= 250: %.4f' % (name, np.median(y[z]), (y[z] < 32).mean(), (img.max(axis=-1)[z] >= 250).mean()))
print('%s: exposure x%.2f (%.1f stops) over the current placement; white point W %.1f placed units' % (tag, gain, np.log2(gain), W))
stats('current', current(lat)); stats('proposed', proposed(lat))
if mode == 'overview':
    r = int(kv.get('reduce', 8))
    H, Wd = (m.shape[0] // r) * r, (m.shape[1] // r) * r
    red = np.zeros((H // r, Wd // r, 3))
    for ys in range(0, H, r * 64):
        blk = np.asarray(m[ys:min(H, ys + r * 64), :Wd, :3], np.float64)
        red[ys // r:ys // r + blk.shape[0] // r] = blk.reshape(blk.shape[0] // r, r, Wd // r, r, 3).mean(axis=(1, 3))
    a, c2 = current(red), proposed(red)
    f = look.SH / ('%s-tone-current-vs-subject-anchored-overview-reduced%d.jpg' % (tag, r))
    Image.fromarray(np.concatenate([a, np.full((a.shape[0], 6, 3), 255, np.uint8), c2], axis=1)).save(f, quality=92)
else:
    x, y = int(pos[2]), int(pos[3]); size = int(kv.get('size', 400))
    v = np.asarray(m[y:y + size, x:x + size, :3], np.float64)
    a, c2 = current(v), proposed(v)
    f = look.SH / ('%s-tone-current-vs-subject-anchored-x%d-y%d-s%d.png' % (tag, x, y, size))
    Image.fromarray(np.concatenate([a, np.full((size, 4, 3), 255, np.uint8), c2], axis=1)).save(f)
print(f)
