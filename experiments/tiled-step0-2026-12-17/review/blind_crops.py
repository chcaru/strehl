"""Review of lane step0-analysis: crop pairs at places drawn blind, with the lane's display transform; and one place
shown at several output sizes.

Places: SEED = 20261217, fixed before any crop was made or looked at. numpy default_rng(SEED).permutation over the
lane's 46 matched tile centres (both depth maps in focus inside their bands over half the cells, no clipped channel,
not dark: the lane's rule, results/detail-main.json `pair_list`); the first three that lie 800 px or more from every
place already taken. Each crop is the 384 px window centred on the tile centre.

Display (the lane's crops.py, imported, unchanged): `lin` = one gain on the 1x master so its median luma over the place
equals the close-up's, then the close-up place's 99.5th-percentile luma to 0.9, sRGB, 8 bits; `photo` = each picture's
own finished result.tiff. Close-up at native scale (a plain cut, no resampling); the 1x picture brought onto the
close-up's grid through the lane's similarity with Lanczos4.

Sizes: for one place, both finished pictures at an output scale s of the 1x picture's native size (s = 1 is the 1x
picture at 100 %; 0.268 is the owner's Web preset, 2 546 of 9 504 px; s = m is the close-up at 100 %). The 1x side is
rotated onto an axis-aligned grid at its own scale (one Lanczos4 resample, no change of scale), the close-up side is
cut at native scale; each is then reduced to s with PIL's Lanczos (area-correct). 384 px panels.

    python -I blind_crops.py <out dir>
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

LANE = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(LANE / 'scripts'))
import crops as K  # noqa: E402  (the lane's display transform and labels)

SEED = 20261217
R = 'C:/strehl-scratch/impl/step0-analysis/render/'
out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
main = json.loads((LANE / 'results' / 'detail-main.json').read_text())
M = np.asarray(main['M_close_to_wide'], np.float64)
m = main['registration']['m']
centres = [(cy, cx) for cy, cx, _, _ in main['pair_list']]
order = np.random.default_rng(SEED).permutation(len(centres))
places = []
for i in order:
    cy, cx = centres[i]
    if all(np.hypot(cy - q[0], cx - q[1]) >= 800 for q in places):
        places.append((cy, cx))
    if len(places) == 3:
        break
print('seed', SEED, 'places (cy, cx):', places, flush=True)

rm = tifffile.imread(R + 'T-full/master.tiff').astype(np.float32)
om = tifffile.imread(R + 'F1-full/master.tiff').astype(np.float32)
rp = tifffile.imread(R + 'T-full/result.tiff')
op = tifffile.imread(R + 'F1-full/result.tiff')
size = 384
record = dict(seed=SEED, rule=__doc__.split('\n\n')[1], places=[])
for cy, cx in places:
    y0, x0 = cy - size // 2, cx - size // 2
    rpan = rm[y0:y0 + size, x0:x0 + size]
    opan = K.bring(om, M, cy, cx, size)
    gain = float(np.median(K.luma(rpan)) / max(np.median(K.luma(opan)), 1e-12))
    k = 0.9 / max(float(np.percentile(K.luma(rpan), 99.5)), 1e-12)
    lin = [K.label((K.srgb(rpan * k) * 255 + 0.5).astype(np.uint8), 'close-up 2.85x f/8, native'),
           K.label((K.srgb(opan * gain * k) * 255 + 0.5).astype(np.uint8), '1x f/8 (F1), enlarged 2.85x Lanczos')]
    sc = 255.0 / 65535.0
    ph = [K.label(np.clip(rp[y0:y0 + size, x0:x0 + size].astype(np.float32) * sc + 0.5, 0, 255).astype(np.uint8),
                  'close-up 2.85x f/8, native'),
          K.label(np.clip(K.bring(op.astype(np.float32), M, cy, cx, size) * sc + 0.5, 0, 255).astype(np.uint8),
                  '1x f/8 (F1), enlarged 2.85x Lanczos')]
    names = {}
    for kind, panels in (('lin', lin), ('photo', ph)):
        sep = np.full((size, 4, 3), 255, np.uint8)
        name = 'review-blind-%s-x%d-y%d-384px.png' % (kind, x0, y0)
        Image.fromarray(np.concatenate([panels[0], sep, panels[1]], 1)).save(out / name)
        names[kind] = name
    record['places'].append(dict(cy=int(cy), cx=int(cx), origin_close=[int(x0), int(y0)], size=size, lin_gain_1x=gain,
                                 files=names))
    print('place', (cx, cy), 'origin', (x0, y0), 'gain', round(gain, 3), names, flush=True)


def reduce(img, n):
    chans = [np.asarray(Image.fromarray(np.ascontiguousarray(img[..., c]), mode='F').resize((n, n), Image.LANCZOS))
             for c in range(img.shape[2])]
    return np.stack(chans, -1)


def at_scale(cy, cx, s, P=384):
    """Both finished pictures around close-up point (cy, cx) at output scale s of the 1x picture."""
    n_close = int(round(P * m / s))  # close-up pixels covered
    a = rp[cy - n_close // 2:cy - n_close // 2 + n_close, cx - n_close // 2:cx - n_close // 2 + n_close]
    a = a.astype(np.float32)
    # the 1x side at its own scale: grid of n1 px, 1x px spacing, axis-aligned with the close-up, centred on M(c)
    n1 = int(round(n_close / m))
    rot = M[:, :2] * m  # rotation only (unit scale), close axes -> 1x axes
    cxw, cyw = M @ np.array([cx, cy, 1.0])
    Mo = np.c_[rot, np.array([cxw, cyw]) - rot @ np.array([n1 / 2, n1 / 2])]
    import cv2
    b = np.stack([cv2.warpAffine(np.ascontiguousarray(op[..., c].astype(np.float32)), Mo, (n1, n1),
                                 flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP) for c in range(3)], -1)
    ra = a if n_close == P else reduce(a, P)
    rb = b if n1 == P else reduce(b, P)
    q = [np.clip(x * (255.0 / 65535.0) + 0.5, 0, 255).astype(np.uint8) for x in (ra, rb)]
    return q, n_close, n1


cy, cx = 3392, 2112  # the lane's Web place (its crop 3)
rows = []
facts = []
for s, lab in ((0.268, 'Web 2546 px'), (0.5, '1x at 50 %'), (1.0, '1x at 100 %')):
    (qa, qb), nc, n1 = at_scale(cy, cx, s)
    sep = np.full((384, 4, 3), 255, np.uint8)
    rows.append(np.concatenate([K.label(qa, 'close-up, ' + lab), sep, K.label(qb, '1x (F1), ' + lab)], 1))
    facts.append(dict(scale_of_1x=s, label=lab, close_px=nc, onex_px=n1))
    print('size', lab, 'close-up px', nc, '1x px', n1, flush=True)
hsep = np.full((4, rows[0].shape[1], 3), 255, np.uint8)
grid = rows[0]
for r in rows[1:]:
    grid = np.concatenate([grid, hsep, r], 0)
Image.fromarray(grid).save(out / 'review-sizes-x2112-y3392.png')
record['sizes'] = dict(centre=[cx, cy], rows=facts, file='review-sizes-x2112-y3392.png')
(out / 'review-blind-crops.json').write_text(json.dumps(record, indent=1) + '\n')
