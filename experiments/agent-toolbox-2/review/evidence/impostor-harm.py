"""What is wrong with the two impostors that pass, and does a softer veil pass?   python -B impostor-harm.py <out png>

seams: mean step across the borders of the 16 px blocks over the mean step elsewhere (1 = no blocks to see). grain: rms of fine detail on blocks without texture over today's.
soft veil: haze (the mean of all planes) only on bare blocks two blocks away from texture, feathered over 8 px; added after the first run, in which hard seams gave the veil away."""
import sys

import cv2
import numpy as np
from scipy.ndimage import binary_erosion

O, L = 'G:/strehl-work/tb2-review-evidence/out/', 'G:/strehl-work/tb2-lab/'
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts')
from st import S  # noqa: E402

band = lambda a: S.U.band(a)[:a.shape[0], :a.shape[1]]  # noqa: E731
for t in ('st0', 'st1', 'jav0', 'jav1'):
    A, Z = np.load(O + 'impostors-%s.npz' % t), np.load(L + 'arms-%s.npz' % t)
    h, w = Z['k'].shape
    m_ = lambda v: v.reshape(h, 16, w, 16).mean((1, 3))  # noqa: E731
    bare, use = ~Z['tex'] & Z['inner'], Z['tex'] & Z['inner']
    P = {q: A[q] for q in ('default', 'rule', 'copy', 'top3', 'hedge')}
    far = binary_erosion(~Z['tex'], np.ones((3, 3)))
    f = cv2.GaussianBlur(np.repeat(np.repeat(far.astype(np.float32), 16, 0), 16, 1), (0, 0), 6)
    f = np.where(np.repeat(np.repeat(Z['tex'], 16, 0), 16, 1), 0, f)
    P['veil'] = (1 - f) * A['default'] + f * Z['g mean']
    cb = Z['cb']
    e = lambda g: np.sqrt(m_((band(g).astype(np.float64) - cb) ** 2)) / np.sqrt(m_(cb.astype(np.float64) ** 2))  # noqa: E731
    e0 = e(A['default'])
    held = use & (e0 < .15)
    line = []
    for q, g in P.items():
        s = np.abs(np.diff(np.sqrt(np.maximum(g, 1)), axis=1))
        b = np.arange(s.shape[1]) % 16 == 15
        gr = np.median(np.sqrt(m_(band(g.astype(np.float32)) ** 2))[bare] / np.sqrt(m_(band(A['default']) ** 2))[bare])
        mv = (np.abs(m_(g) - m_(A['default'])) > np.maximum(10, .1 * m_(A['default'])))
        line.append('%s seams %.2f, grain %.2f, detail on right-today blocks %.3f, bare blocks moved %d' % (q, s[:, b].mean() / s[:, ~b].mean(), gr, e(g.astype(np.float32))[held].mean() / e0[held].mean(), (mv & bare).sum()))
    print(t, '|', '\n     | '.join(line))
    if t == 'st0':
        y, x = 1248 - 640, 2215 - 1792 + 200
        view = lambda g: (np.clip(g[y:y + 200, x:x + 200] / 600, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)  # noqa: E731
        cv2.imwrite(sys.argv[1], np.hstack([np.pad(cv2.resize(view(P[q]), (400, 400), interpolation=cv2.INTER_NEAREST), ((0, 0), (0, 6)), constant_values=255) for q in ('default', 'rule', 'top3', 'hedge')]))
