"""Camera <-> linear BT.709 matrix from the render log's decoder characterisation (dcraw convention).

  python decoder_matrix.py <render log.txt> <out .npy>

XYZ->cam rows from the log's "colour" block; cam_rgb = cam_xyz @ xyz_rgb(sRGB, D65), rows normalised to
sum 1; rgb_cam = inv(cam_rgb). Saved [rgb_cam, cam_rgb]: fold_rawref.py takes row 1 of the second
(white-balanced camera green from master R, G, B). Cross-check: a direct least-squares fit of the
camera-linear output against the master (fit_matrix.py without low-pass) gave camera green
= 0.071 R + 0.713 G + 0.216 B (normalised), this convention 0.078 / 0.689 / 0.233.
"""
import re
import sys

import numpy as np

log = open(sys.argv[1], encoding='utf-8', errors='replace').read()
rows = re.search(r'XYZ->cam rows: \[([^\]]+)\] \[([^\]]+)\] \[([^\]]+)\]', log).groups()
cam_xyz = np.array([[float(v) for v in r.split()] for r in rows])
xyz_rgb = np.array([[0.412453, 0.357580, 0.180423], [0.212671, 0.715160, 0.072169], [0.019334, 0.119193, 0.950227]])
cam_rgb = cam_xyz @ xyz_rgb
cam_rgb /= cam_rgb.sum(1, keepdims=True)
np.save(sys.argv[2], np.stack([np.linalg.inv(cam_rgb), cam_rgb]))
print('camera green from master RGB:', cam_rgb[1].round(4))
