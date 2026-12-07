# python witness-pair.py <scratch E> <master.tiff> <warpmap.txt> <first plane> <name> <x> <y> [size 400] [ratio] [cy0,sy,cx0,sx]
#   with GS3_ARM=<label>=<arm master.tiff>: a second render panel, on the FIRST master's display transform
# (a copy of glints/witness.py with that one addition; writes E/witness-<name>.png and .json)
"""One-frame witness for one crop: is the render's glint softer than, or different from, the single
short frame at the glint's own focus?

Crop (x, y, size) is in master pixels. Each frame's matching window comes from the engine's own warp
sidecar (reference -> frame, warpmap.py), with the global correction fitted by fit-placement.py when
given, plus one offset, measured by phase correlation
(twin-register.py's tile estimator, glints compressed above the 97th percentile) between the master
and the long frame where the crop's texture is sharpest. Through focus, on 2x2-binned luma:
  * texture energy (long frames): fine band (Gaussian 0.7 minus 1.6) squared over mean squared, on
    the crop with values capped at 8 x its median and capped pixels dilated 3 px excluded;
  * glint energy (short frames): the same band, on the crop's brightest 3 % (from the short frame at
    the texture's focus, eroded 1 px), over their mean squared.
Panels, one display transform: scene-linear luminance; the long frame is put on the master's scale
by matching the crop's median (its body), the short frames by that factor times the measured
exposure ratio (from the render log, given as `ratio`), so a glint is shown at its true brightness
relative to the body in every panel; the master's own 99.5th percentile maps to white, then the
sRGB curve. Native pixels; RAW panels are 2x2-binned and replicated (2x2 blocks), so they show the
single frame at the sampling of one colour quad. Writes E/witness-<name>.png and .json.
"""
import importlib.util, json, pathlib, sys
import numpy as np, tifffile
from PIL import Image, ImageDraw
from scipy import ndimage
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'glints'))
import warpmap as wm
AN = pathlib.Path(__file__).resolve().parents[2] / 'improvement-opportunities-2026-12-05' / 'analysis'
spec = importlib.util.spec_from_file_location('twin', AN / 'twin-register.py')
sys.path.insert(0, str(AN))
twin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(twin)

E = pathlib.Path(sys.argv[1])
M = tifffile.memmap(sys.argv[2])
warp = wm.load(sys.argv[3])
P0 = int(sys.argv[4])
name, X, Y = sys.argv[5], int(sys.argv[6]), int(sys.argv[7])
S = int(sys.argv[8]) if len(sys.argv) > 8 else 400
RATIO = float(sys.argv[9]) if len(sys.argv) > 9 else None
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)
bm = json.loads((E / 'base/meta.json').read_text())
hm = json.loads((E / 'hl/meta.json').read_text())
bc = np.load(E / 'base/cube.npy', mmap_mode='r')
hc = np.load(E / 'hl/cube.npy', mmap_mode='r')
black = bm['black'][0]
(PW, PH), rows = warp
K = np.array([1, 2, 1], np.float32) / 4


GLOB = tuple(float(v) for v in sys.argv[10].split(',')) if len(sys.argv) > 10 else None


def master_to_frame(my, mx, idx):
    return wm.master_to_frame(my, mx, warp, idx, GLOB)


def frame_crop(cube, j, plane, off, size=S, pad=0):
    fy, fx = master_to_frame(Y + size / 2, X + size / 2, plane - P0)
    y0 = int(round(fy + off[0] - size / 2)) - pad
    x0 = int(round(fx + off[1] - size / 2)) - pad
    y0 -= y0 % 2
    x0 -= x0 % 2
    return np.asarray(cube[j, y0:y0 + size + 2 * pad, x0:x0 + size + 2 * pad]).astype(np.float32) - black, (y0, x0)


def bin2(f):
    h, w = f.shape
    return f[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2).mean((1, 3))


def band(f):
    return ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)


mlum = np.asarray(M[Y:Y + S, X:X + S, :3]).astype(np.float32) @ LW
# texture through focus on the long frames, with a provisional zero offset (the window moves < 1 px
# for a few-px offset error; the offset is measured next and the curve recomputed)
def texture_curve(off):
    e = []
    for b, f in enumerate(bm['frames']):
        c, _ = frame_crop(bc, b, f['plane'], off)
        c = bin2(c)
        cap = 8 * max(float(np.median(c)), 1.0)
        keep = ~ndimage.binary_dilation(c >= cap, iterations=3)
        c = np.minimum(c, cap)
        bb = band(c)
        e.append(float((bb[keep] ** 2).mean() / max(c[keep].mean(), 1) ** 2) if keep.sum() > 100 else np.nan)
    return np.array(e)


e_tex = texture_curve((0, 0))
bt = int(np.nanargmax(e_tex))
# offset: phase correlation of the long frame at the texture's focus against the master (512 px tile)
T = twin.T
pad = (T - S) // 2 if S < T else 0
c, (fy0, fx0) = frame_crop(bc, bt, bm['frames'][bt]['plane'], (0, 0), size=S, pad=pad)
cl = ndimage.convolve1d(ndimage.convolve1d(c, K, axis=0, mode='nearest'), K, axis=1, mode='nearest')
my0, mx0 = Y - pad, X - pad
mt = np.asarray(M[my0:my0 + T, mx0:mx0 + T, :3]).astype(np.float32) @ LW


def squash(a):
    cap = max(float(np.percentile(a, 97)), 1e-9)
    return np.where(a > cap, cap * (1 + np.log(np.maximum(a, cap) / cap)), a)


# tile_shift(a=frame, b=master): a(x) ~ b(x - d), the frame window shows the master's content displaced
# by +d, so the window moves by +d. Check: re-measured after the move it must read about zero.
dy, dx = twin.tile_shift(squash(cl[:T, :T]), squash(mt))
off = (dy, dx)
c2, _ = frame_crop(bc, bt, bm['frames'][bt]['plane'], off, size=S, pad=pad)
c2 = ndimage.convolve1d(ndimage.convolve1d(c2, K, axis=0, mode='nearest'), K, axis=1, mode='nearest')
check = twin.tile_shift(squash(c2[:T, :T]), squash(mt))
e_tex = texture_curve(off)
bt = int(np.nanargmax(e_tex))
# glint mask from the short frame nearest the texture's focus
hfocus = np.array([f['focus'] for f in hm['frames']], np.float64)
jt = int(np.argmin(np.abs(hfocus - bm['frames'][bt]['focus'])))
c, _ = frame_crop(hc, jt, hm['frames'][jt]['plane'], off)
c = bin2(c)
sheen = ndimage.binary_erosion(c > np.percentile(c, 97), iterations=1)
e_gl = []
for j, f in enumerate(hm['frames']):
    c, _ = frame_crop(hc, j, f['plane'], off)
    c = bin2(c)
    bb = band(c)
    e_gl.append(float((bb[sheen] ** 2).mean() / max(c[sheen].mean(), 1) ** 2))
e_gl = np.array(e_gl)
jg = int(np.argmax(e_gl))
res = {'name': name, 'crop_xywh': [X, Y, S, S], 'offset_px': [round(off[0], 2), round(off[1], 2)],
       'offset_check_after_move_px': [round(float(check[0]), 2), round(float(check[1]), 2)],
       'texture_peak': {'plane': bm['frames'][bt]['plane'], 'focus': bm['frames'][bt]['focus']},
       'glint_peak': {'plane': hm['frames'][jg]['plane'], 'focus': hm['frames'][jg]['focus']},
       'glint_minus_texture_planes': round((hm['frames'][jg]['focus'] - bm['frames'][bt]['focus'])
                                           / float(np.median(np.diff([f['focus'] for f in bm['frames']]))), 2),
       'sheen_sites_binned': int(sheen.sum())}
# panels
lb, _ = frame_crop(bc, bt, bm['frames'][bt]['plane'], off)
lb = bin2(lb)
k_long = float(np.median(mlum)) / max(float(np.median(lb)), 1e-9)
ratio = RATIO if RATIO else 1.0
scale = 1.0 / float(np.percentile(mlum, 99.5))


def disp(a):
    v = np.clip(a * scale, 0, 1)
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


def up(a):
    return np.repeat(np.repeat(a, 2, 0), 2, 1)


import os
arm = os.environ.get('GS3_ARM')
panels = [('render', disp(mlum))]
if arm:
    alab, apath = arm.rsplit('=', 1)
    am = tifffile.memmap(apath)
    panels.append((alab, disp(np.asarray(am[Y:Y + S, X:X + S, :3]).astype(np.float32) @ LW)))
panels += [(f'long plane {bm["frames"][bt]["plane"]} (texture)', disp(up(lb) * k_long))]
for tag, j in (('short at glint focus', jg), ('short at texture focus', jt)):
    c, _ = frame_crop(hc, j, hm['frames'][j]['plane'], off)
    panels.append((f'{tag}, plane {hm["frames"][j]["plane"]}', disp(up(bin2(c)) * k_long * ratio)))
Wd = S * len(panels) + 4 * (len(panels) - 1)
img = Image.new('L', (Wd, S + 14), 0)
for i, (label, p) in enumerate(panels):
    img.paste(Image.fromarray(p), (i * (S + 4), 14))
    ImageDraw.Draw(img).text((i * (S + 4) + 2, 1), label, fill=255)
img.save(E / f'witness-{name}.png')
res['display'] = {'white_linear': round(1 / scale, 5), 'long_to_master': k_long, 'short_ratio': ratio}
res['texture_curve_top'] = sorted([(round(float(v), 5), bm['frames'][i]['plane']) for i, v in enumerate(e_tex)
                                   if np.isfinite(v)], reverse=True)[:5]
res['glint_curve_top'] = sorted([(round(float(v), 5), hm['frames'][i]['plane']) for i, v in enumerate(e_gl)],
                                reverse=True)[:5]
(E / f'witness-{name}.json').write_text(json.dumps(res, indent=1))
print(json.dumps(res))
