"""Candidate 17, check C: the measured step's on states, cropped as the lane cropped them and compared with the lane's
pictures.

  python -I so-crops.py <shots.py out folder (lane only, --offer, sizes WxH)> <pictures folder>

For each fixture and size under <out>/lane/<fixture>/<size>/shot.png: the rightmost 350 columns (the inspector, as the
lane's `*-inspector.png`) saved to <pictures>/c17-<fixture>-<size>-inspector.png; at 1680 wide each is compared pixel for
pixel with the lane's after-review picture of the same state (offered, in use, hand marks; taken at 601fd798d, before
round 2's words). Prints one JSON line per picture.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.abspath(os.path.join(HERE, '..', '..', 'step-offer', 'shots'))
REF = {'plan-step-offer': 'after-review-offered-1680-inspector.png',
       'plan-step-offer-used': 'after-review-in-use-1680-inspector.png',
       'plan-step-offer-marked': 'after-review-hand-marks-1680-inspector.png'}

out, pics = sys.argv[1], sys.argv[2]
os.makedirs(pics, exist_ok=True)
for fixture in sorted(os.listdir(os.path.join(out, 'lane'))):
    for size in sorted(os.listdir(os.path.join(out, 'lane', fixture))):
        png = os.path.join(out, 'lane', fixture, size, 'shot.png')
        if not os.path.exists(png):
            print(json.dumps({'fixture': fixture, 'size': size, 'png': None}))
            continue
        a = np.asarray(Image.open(png).convert('RGBA'))
        crop = a[:, -350:]
        name = f'c17-{fixture}-{size}-inspector.png'
        Image.fromarray(crop).save(os.path.join(pics, name))
        row = {'fixture': fixture, 'size': size, 'crop': name}
        ref = REF.get(fixture)
        if size.startswith('1680x') and ref:
            b = np.asarray(Image.open(os.path.join(LANE, ref)).convert('RGBA'))
            if b.shape != crop.shape:
                row['vs_lane'] = {'shapes': [list(crop.shape), list(b.shape)]}
            else:
                d = np.any(crop != b, axis=2)
                ys, xs = np.nonzero(d)
                row['vs_lane'] = {'ref': ref, 'pixels_differing': int(d.sum()),
                                  'rows': [int(ys.min()), int(ys.max())] if len(ys) else None}
        print(json.dumps(row), flush=True)
