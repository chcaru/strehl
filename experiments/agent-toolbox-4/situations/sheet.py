"""Six places at full size, 400 px each: what two animals that are not beetles ask of the design."""
import cv2
import numpy as np
import tifffile
from scipy import ndimage as ndi
from view import srgb, OUT, M
W = np.array([.2126, .7152, .0722])
d = np.rot90(tifffile.memmap(M["dragonfly"], mode="r"))
b = np.rot90(tifffile.memmap(M["butterfly"], mode="r"))


def cut(m, x, y, n=400):
    return np.asarray(m[y - n // 2:y + n // 2, x - n // 2:x + n // 2]).astype(np.float32)


hole = cut(d, 3480, 4960, 520)
l = ndi.gaussian_filter(hole @ W, 3)
lab, k = ndi.label(l < .0024)
h = lab == 1 + np.argmax(ndi.sum(l > 0, lab, range(1, k + 1)))
soft = ndi.gaussian_filter(1 - ndi.binary_dilation(h, iterations=3).astype(np.float32), 2)[..., None]
hole2 = (hole * soft)[60:-60, 60:-60]
hole = hole[60:-60, 60:-60]
print("in the hole after the cut", float((hole2 @ W)[260, 220] * 1e3), "before", float((hole @ W)[260, 220] * 1e3))
D, B = 7.08 * 4, .539 * 3
tiles = [(cut(d, 3130, 3300) * D / 1.6, "1 two wings, one address"), (hole * D, "2 torn hole, as merged"),
         (hole2 * D, "3 the ground made black"),
         (cut(b, 2600, 7300) * B, "4 every scale a bright thing"), (cut(b, 5480, 6900) * B * 4, "5 fur: no line for an edge"),
         (cut(b, 200, 8300) * B, "6 the frame cuts the wing")]
out = []
for t, name in tiles:
    im = (srgb(t)[..., ::-1] * 255 + .5).astype(np.uint8).copy()
    bar = np.zeros((26, 400, 3), np.uint8)
    cv2.putText(bar, name, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (230, 230, 230), 1, cv2.LINE_AA)
    out.append(np.concatenate([im, bar], 0))
cv2.imwrite(OUT + "not-beetles.jpg", np.concatenate([np.concatenate(out[:3], 1), np.concatenate(out[3:], 1)], 0),
            [cv2.IMWRITE_JPEG_QUALITY, 90])
