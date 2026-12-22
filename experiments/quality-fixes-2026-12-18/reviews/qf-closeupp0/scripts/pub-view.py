"""Review of qf-closeupp0: the published weevil alone, turned to the close-up's frame at Web size, with a grid of
close-up coordinates, so that places are chosen before either close-up is seen.
python -I pub-view.py <published HDR avif> <reg json survey -> published> <out png>"""
import json, sys
import cv2, numpy as np
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import pairs as P
a = P.load(sys.argv[1])
M = np.array(json.load(open(sys.argv[2]))['M_close_to_wide'])
W, H, w = 9504, 6336, 1900
h = w * H // W
S = np.array([[W / w, 0, W / w / 2 - .5], [0, H / h, H / h / 2 - .5], [0, 0, 1.0]])
v = np.maximum(cv2.warpAffine(a, M @ S, (w, h), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP), 0)
im = np.array(P.show(v))[..., ::-1].copy()
for x in range(0, W, 1000):
    cv2.line(im, (x * w // W, 0), (x * w // W, h), (90, 90, 90), 1); cv2.putText(im, str(x), (x * w // W + 2, 10), 0, .35, (255, 255, 255), 1)
for y in range(0, H, 1000):
    cv2.line(im, (0, y * h // H), (w, y * h // H), (90, 90, 90), 1); cv2.putText(im, str(y), (2, y * h // H + 11), 0, .35, (255, 255, 255), 1)
cv2.imwrite(sys.argv[3], im)
