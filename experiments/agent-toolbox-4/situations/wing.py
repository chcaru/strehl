"""The dragonfly's wings: how much of them is exactly black in the published picture, and what light the
panes hold beside the ground. The outline is a polygon typed by eye on the upright picture, 950 x 1426."""
import cv2
import numpy as np
import pillow_avif  # noqa: F401  (lets Pillow open AVIF)
import tifffile
from PIL import Image
from view import M, R

EDGE = [(250, 0), (170, 170), (147, 250), (107, 420), (102, 560), (122, 700), (162, 850), (217, 980), (282, 1068),
        (340, 1102), (398, 1082), (446, 1022), (486, 870), (503, 745), (508, 815), (562, 930), (642, 1060),
        (702, 1138), (750, 1165), (798, 1147), (856, 1060), (882, 930), (877, 820), (856, 700), (806, 480),
        (767, 380), (722, 305), (697, 150), (650, 0)]
HOLE = [(508, 748), (555, 732), (535, 785), (510, 803)]
W = np.array([.2126, .7152, .0722])

mask = np.zeros((1426, 950), np.uint8)
cv2.fillPoly(mask, [np.array(EDGE)], 1)
cv2.fillPoly(mask, [np.array(HOLE)], 0)
web = np.rot90(np.asarray(Image.open(R + "published-backup/dragonfly/dragonfly-result-Web.avif").convert("RGB")))
wing = cv2.resize(mask, (web.shape[1], web.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
black = web.max(2) == 0
print("wing, share of the frame", mask.mean())
print("exactly black in the published picture: wing", black[wing].mean(), "ground", black[~wing].mean())

m = np.rot90(tifffile.memmap(M["dragonfly"], mode="r"))
for name, (x, y) in {"ground beside": (400, 7600), "ground below": (3000, 8600), "torn hole": (3480, 4960),
                     "panes, right wing": (5000, 4200), "panes, left wing, low": (2200, 6300),
                     "panes, left wing, high": (2300, 1900)}.items():
    light = np.asarray(m[y - 150:y + 150, x - 150:x + 150]) @ W
    print(f"{name:24s} darkest quarter ends at {np.percentile(light, 25) * 1e3:.2f} thousandths of white")
