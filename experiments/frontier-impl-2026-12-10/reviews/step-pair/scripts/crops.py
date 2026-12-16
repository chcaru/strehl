"""Review step-pair: native strips F1 | C1 | F2 | P at places the review's measure names, one display transform.

    python -I crops.py <places.json> <out dir>

places.json: [{"name", "x", "y" (centre, F1 master px), "rule", "gain_rule": "subject" | "peak"}, ...]
- Each arm is placed on F1 by phase correlation of a 256 px green window at the place (the lane's an.phase_shift),
  rounded to whole pixels: no resampling.
- Display: linear master RGB times ONE gain per place, the same for every arm; sRGB curve; 8 bits; nothing else
  (no look, no sharpening, no tone curve). gain "subject": F1's subject 99.5th-percentile luminance maps to 0.9
  (the rig lane's texture rule); "peak": F1's brightest luminance in the crop maps to 1.0 (its glint rule).
- Windows of N = 256 px (native, 1:1), labels in a band above each panel; and the centre 96 px enlarged 3x by
  pixel repetition. Origins, shifts and gains are written to <out dir>/crops.json.
"""
import json
import os
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ['STEP_PAIR_RENDER'] = 'C:/strehl-scratch/impl/review-step-pair/m'
import an  # noqa: E402

READ = pathlib.Path('C:/strehl-scratch/impl/review-step-pair/m')
ARMS = ['F1', 'C1', 'F2', 'P']
LABEL = {'F1': 'F1 step 8', 'C1': 'C1 step 12', 'F2': 'F2 step 8 (repeat)', 'P': 'P product, step 12'}
N = 256
Z = 96
GAP = 4
BAND = 16


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def main(pj, outd):
    places = json.loads(pathlib.Path(pj).read_text())
    outd = pathlib.Path(outd)
    outd.mkdir(parents=True, exist_ok=True)
    mm = {a: tifffile.memmap(str(READ / a / 'master.tiff')) for a in ARMS}
    H, W = mm['F1'].shape[:2]
    rec = []
    lum_w = np.array([0.2126, 0.7152, 0.0722], np.float32)
    big = np.nan_to_num(np.array(mm['F1'][::8, ::8], np.float32))
    ylum = big @ lum_w
    subj = np.percentile(ylum[ylum > 0.05 * np.percentile(ylum, 99)], 99.5)
    for p in places:
        cx, cy = p['x'], p['y']
        x0, y0 = int(np.clip(cx - N // 2, 0, W - N)), int(np.clip(cy - N // 2, 0, H - N))
        ref = np.nan_to_num(np.array(mm['F1'][y0:y0 + N, x0:x0 + N], np.float32))
        gain = 0.9 / subj if p['gain_rule'] == 'subject' else 1.0 / float((ref @ lum_w).max())
        gx0, gy0 = int(np.clip(cx - 128, 0, W - 256)), int(np.clip(cy - 128, 0, H - 256))
        a = np.nan_to_num(np.array(mm['F1'][gy0:gy0 + 256, gx0:gx0 + 256, 1], np.float64))
        panels, zooms, shifts = [], [], {}
        for arm in ARMS:
            if arm == 'F1':
                dy = dx = 0
                pk = 1.0
            else:
                b = np.nan_to_num(np.array(mm[arm][gy0:gy0 + 256, gx0:gx0 + 256, 1], np.float64))
                sy, sx, pk = an.phase_shift(a, b)
                dy, dx = int(round(sy)), int(round(sx))
            yy, xx = int(np.clip(y0 + dy, 0, H - N)), int(np.clip(x0 + dx, 0, W - N))
            img = np.nan_to_num(np.array(mm[arm][yy:yy + N, xx:xx + N], np.float32))
            u8 = (srgb(img * gain) * 255 + 0.5).astype(np.uint8)
            panels.append(u8)
            c = (N - Z) // 2
            zooms.append(np.repeat(np.repeat(u8[c:c + Z, c:c + Z], 3, 0), 3, 1))
            shifts[arm] = dict(dy=dy, dx=dx, origin=[xx, yy], peak=float(pk))
        for kind, tiles, size in (('native', panels, N), ('zoom3x', zooms, Z * 3)):
            strip = Image.new('RGB', (len(ARMS) * size + (len(ARMS) - 1) * GAP, size + BAND), (40, 40, 40))
            dr = ImageDraw.Draw(strip)
            for i, (arm, t) in enumerate(zip(ARMS, tiles)):
                strip.paste(Image.fromarray(t), (i * (size + GAP), BAND))
                dr.text((i * (size + GAP) + 3, 2), LABEL[arm], fill=(230, 230, 230))
            name = '%s-%s-x%d-y%d-%dpx.png' % (p['name'], kind, x0, y0, N if kind == 'native' else Z)
            strip.save(outd / name)
        rec.append(dict(p, origin_F1=[x0, y0], size=N, zoom_centre=Z, gain=float(gain), subject_p995=float(subj),
                        shifts=shifts))
        print(p['name'], x0, y0, shifts, flush=True)
    (outd / 'crops.json').write_text(json.dumps(rec, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
