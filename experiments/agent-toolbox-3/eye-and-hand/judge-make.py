"""Pictures for blind judges: every picture of one subject in the same frame and size, under neutral names, in another order
for every judge, and one of them twice (a judge that parts the two equal ones shows its own noise).

    python judge-make.py STACK TURN OUT JUDGES TWICE SEED NAME=PICTURE [NAME=PICTURE ...]"""
import json
import os
import random
import sys

import cv2
import numpy as np
from PIL import Image

import compare
from compare import hand

stack, turn, out, judges, twice, seed, *pics = sys.argv[1:]
p = hand.open_stack(stack, int(turn))
W, H = p.stack.size
z = 1650 / H
ref = p.develop(exposure=2.).shown.at(hand.Win(0, 0, W, H, 8)).astype(np.uint8)
made = {}
for a in pics:
    n, f = a.split('=', 1)
    im = np.asarray(Image.open(f).convert('RGB'))
    M, _ = compare.locate(ref, 8, im)
    M[:, :2] /= z                                                       # px of the judge's picture to px of the finished one
    s = np.hypot(M[0, 0], M[1, 0])
    im = cv2.GaussianBlur(im, (0, 0), max(.45 * s, .3))
    made[n] = Image.fromarray(cv2.warpAffine(im, M, (round(W * z), 1650), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP))
key = {}
for j in range(int(judges)):
    names = list(made) + [twice]
    random.Random(int(seed) + j).shuffle(names)
    os.makedirs('%s/judge%d' % (out, j + 1), exist_ok=True)
    for i, n in enumerate(names):
        made[n].save('%s/judge%d/%d.png' % (out, j + 1, i + 1))
    key['judge%d' % (j + 1)] = names
json.dump(key, open(out + '/key.json', 'w'), indent=1)
