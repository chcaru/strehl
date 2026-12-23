"""Overview of a boolean cell mask over the lifted picture.  view(s, masks, path): masks = list of (cells, bgr)"""
import cv2
import numpy as np

import common as K


def view(s, masks, path, tint=True):
    im = cv2.imread(str(K.S / 'pic' / (s + '-lift.png')))
    red = (im[..., 2] == 255) & (im[..., 0] == 0)
    im[red] = 60
    im = im // 2
    for m, c in masks:
        m = np.asarray(m, bool)
        if tint:
            im[m] = im[m] // 2 + np.array(c, np.uint8) // 2
        im[cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0] = c
    cv2.imwrite(str(path), im)
