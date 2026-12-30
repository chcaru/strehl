"""What `referee` says of one merge and of the same one blurred, in the camera's own colours and in those that a run writes.

    python referee.py SIGNED WINDOW ...        folders of kept windows, which are only read
"""
import importlib, os, pathlib, sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(pathlib.Path(sys.argv[1]) / 'scripts'))
import cv2
import numpy as np
bench = importlib.import_module('bench'); S, C = (importlib.import_module(f'bench.{n}') for n in ('shelf', 'cardrun'))
r = S.use('referee', quiet=True)
for k, where in enumerate(sys.argv[2:]):
    w = bench.window(where); a = np.asarray(w.whole, np.float32); said = {}
    for s in (0, .6, 1, 2):
        b = cv2.GaussianBlur(a, (0, 0), s) if s else a
        said[s] = (r(w, b).get('held'), r(w, C.seen(w, b)[0]).get('held'))
    print(f'window {k + 1}: blur in px: (held, camera colours; held, the colours of before.npy)', said)
