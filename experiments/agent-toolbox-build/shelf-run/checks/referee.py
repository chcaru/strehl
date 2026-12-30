"""A true control of the shelf's `referee`: one merge as it is, and the same one blurred, both in the camera's own colours.

    python referee.py SIGNED WINDOW ...      a copy of the shelf in which `referee` is signed, and folders of kept windows, only read

It fails unless the merge handed in as it is gets the very number that the window's own merge gets, and each blur a lower one, 2 px under .8 of
it. The control that `places.py` had held a file of a run, `before.npy`, against the shots. That is in a screen's colours: it gave 0 blurred, and 0 too as
it was, so it could tell nothing.
"""
import importlib, os, pathlib, sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(pathlib.Path(sys.argv[1]) / 'scripts'))
import cv2
import numpy as np
bench = importlib.import_module('bench')
tool, wrong = importlib.import_module('bench.shelf').use('referee', quiet=True), 0
for n, folder in enumerate(sys.argv[2:], 1):
    w = bench.window(folder)
    light = np.asarray(w.whole, np.float32)
    own, same = tool(w)['held'], tool(w, light.copy())['held']
    less = [tool(w, cv2.GaussianBlur(light, (0, 0), s))['held'] for s in (.6, 1, 2)]
    good = same == own > 0 and own > less[0] > less[1] > less[2] and less[2] < .8 * own
    wrong += not good
    print(f'window {n}: its own merge {own}; handed in as it is {same}; blurred by .6, 1 and 2 px {less}: {"as it must be" if good else "WRONG"}')
sys.exit(1 if wrong else 0)
