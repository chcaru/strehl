"""The unreviewed tool "ground-outside" on whole masters, by its zeros alone, with no develop. Not one of the three cures; the brief asks for a verdict.

    python stranger.py FOLDER-OF-THE-TOOL [SUBJECT ...]       tables/stranger.txt

A px counts as black where no channel of its answer is over 1e-6 of full scale (under half a 16 bit step after the sRGB curve at exposure 0).
given back   px at 0 in today's picture, over 15 px outside the outline, that are not black with the tool
"""
import importlib.util
import os
import pathlib
import sys
import threading
import time

import cv2
import numpy as np
import psutil

import common as K
from measure import T, inside, squares


def guard():
    p = psutil.Process()
    while True:
        if p.memory_info().private > 5.9 * 2 ** 30:
            print('over the memory allowed: stopped by its own guard', flush=True)
            os._exit(3)
        time.sleep(.05)


threading.Thread(target=guard, daemon=True).start()
spec = importlib.util.spec_from_file_location('stranger_tool', pathlib.Path(sys.argv[1]) / 'ground-outside.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
text = []
for s in sys.argv[2:] or K.SUBJ:
    out = tool.ground_outside(K.master(s))
    black = np.empty(out.shape[:2], bool)
    for y in range(0, K.HT, 528):
        black[y:y + 528] = out[y:y + 528].max(-1) <= 1e-6
    del out
    zero = K.top(s, 'on') == 0
    lit = (K.code(K.top(s, 'off')) >= K.LIT) & inside(s)
    far = cv2.distanceTransform((~inside(s, 0)).astype(np.uint8), cv2.DIST_L2, 5) > 15
    l = lit & black
    n = zero & far
    text.append('%-11s black %.1f %% of the frame, today %.1f ; given back %d of %d (%.2f %%) ; lost %.4f %%, worst square %d ; peak %.1f GB'
                % (s, 100 * black.mean(), 100 * zero.mean(), (n & ~black).sum(), n.sum(), 100 * (n & ~black).sum() / n.sum(),
                   100 * l.sum() / lit.sum(), squares(l).max(), psutil.Process().memory_info().peak_pagefile / 2 ** 30))
    print(text[-1], flush=True)
    del black, zero, lit, far, l, n
(T / 'stranger.txt').write_text('\n'.join(text) + '\n', 'utf-8', newline='\n')
