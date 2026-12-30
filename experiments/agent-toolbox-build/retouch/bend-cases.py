"""The bend of `retouch` on the 12 made cases of even-bend.py: forth and back, beside the stiff turn of the same skin at the same px. Run: python -B experiments/agent-toolbox-build/retouch/bend-cases.py
Printed for each case: detail in px, degrees, half width; then rms and 99th hundredth over the stiff turn's, within 1.5 half widths of the joint, and over the whole arm. The skin is read by even-bend.py, Lanczos with 4 lobes."""
import importlib.util
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'scripts'))
import bench                                                                    # noqa: E402,F401

J = sys.modules['bench.joints']
spec = importlib.util.spec_from_file_location('even_bend', HERE / 'even-bend.py')
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)
lot = np.random.default_rng(4)
lot.uniform(-60, 60, (2, 4000))                                                 # as even-bend.py draws them, so that the skin is the same
Y, X = np.mgrid[0:700, 0:700].astype(float)
worst = [0, 0]
for fine in (.8, 1.5):
    a = V.skin(lot, fine)
    for degrees in (5, 15, 25):
        for half in (18, 35):
            j, along, angle = np.array([350., 350.]), np.radians(30), np.radians(degrees)
            u, v = (np.array([np.cos(t), np.sin(t)]) for t in (along, along + angle))
            bend = J.Bend([j - 200 * u, j, j + 200 * u], [j - 200 * u, j, j + 200 * v], [half])
            beside, on = np.abs(-u[1] * (X - 350) + u[0] * (Y - 350)) < half - 3, np.abs((X - 350) * u[0] + (Y - 350) * u[1]) < 200
            off = np.abs(V.read(V.read(a, *bend.back(X, Y)), *bend.there(X, Y)) - a) / 257
            said = []
            for k, px in enumerate((beside & (np.hypot(X - 350, Y - 350) < 1.5 * half), beside & on)):
                _, (rms, most) = V.figures(a, (350., 350.), along, angle, half, px)
                here = float(np.sqrt((off[px] ** 2).mean()) / rms), float(np.percentile(off[px], 99) / most)
                worst[k] = max(worst[k], *here)
                said.append('%.2f %.2f' % here)
            print(fine, degrees, half, '| joint', said[0], '| arm', said[1], flush=True)
print('the most: joint %.2f, arm %.2f; 1.25 is allowed' % tuple(worst))
