"""The second jewel beetle's pass A in the haze review's replay (its stageb.py, prep.py, rule.py; the slots are the lane's). Imported, not run.

The dump lies on G:, not where stageb.py looks, so its folders are set here. Rectangles are x, y, w, h in level-0 px. Upright place (x, y) of the lane's
record = picture px (9503 - y, x) here."""
import pathlib
import sys

sys.dont_write_bytecode = True
HAZE = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-haze/experiments/quality-fixes-2026-12-18/reviews/qf-haze/scripts')
sys.path.insert(0, str(HAZE))
import stageb as S  # noqa: E402

G = pathlib.Path('G:/strehl-work/qf-review-hazerule')
DUMP, PREP = G / 'dump-sternocera', G / 'prep'
PREP.mkdir(parents=True, exist_ok=True)
S.RECTS['st'] = [(1792, 640, 1792, 1408)]          # the patches; the second one is added when the reference scan has chosen it
f = PREP / 'rect1.txt'
if f.exists():
    S.RECTS['st'].append(tuple(map(int, f.read_text().split(','))))
_folder = S.folder
S.folder = lambda tag: DUMP if tag == 'st' else _folder(tag)


def path(tag, r):
    return PREP / ('%s%d.npz' % (tag, r))


def load(tag, r):
    import numpy as np
    import torch
    z = np.load(path(tag, r))
    return {k: torch.from_numpy(z[k]) for k in z.files}


class Judge(S.Judge):
    """stageb's, with the sharp planes of `st` kept on G:"""

    def __init__(s, tag, r, margin=192):
        old = S.B
        if tag == 'st':
            (G / 'judge' / 'prep').mkdir(parents=True, exist_ok=True)
            S.B = G / 'judge'
        try:
            super().__init__(tag, r, margin)
        finally:
            S.B = old


def light(P):
    """Every plane's own light, green, DN, at levels 2 to the base."""
    pick = (lambda v: v[:, S.G4[0]]) if 'lifted' in P else (lambda v: v[:, S.G4].mean(1))
    L = {7: pick(P['L7'])}
    for q in range(6, 1, -1):
        L[q] = S.Q.up(L[q + 1], *P['L%d' % q].shape[2:]) + pick(P['L%d' % q])
    return L


def contrast(P, tag, r):
    """Every plane's finest detail over its own light (rms, a share), noise taken off, at levels 2 to the base. The replay keeps the evidence in noise units only, so the
    noise is put back by a line fitted here on the dumped frames: variance = a light + b."""
    import numpy as np
    import torch
    fr, last, _ = S.notes(tag)
    X, Y = [], []
    for j in range(0, len(fr), max(len(fr) // 8, 1)):
        v = S.frame(tag, r, j, last)
        X.append(v[1:3].mean(0)[::16, ::16].ravel())
        Y.append(v[12][::16, ::16].ravel())
    X, Y = np.concatenate(X), np.concatenate(Y)
    k = (X > 3) & (X < 3000)
    w = 1 / np.maximum(Y[k], 1)
    a, b = np.linalg.lstsq(np.stack([X[k], np.ones(k.sum())], 1) * w[:, None], Y[k] * w, rcond=None)[0]
    o = {}
    beta = torch.tensor([f[0][0] for f in fr]).view(-1, 1, 1)
    for q, L in light(P).items():
        L = L.clamp(min=1.)
        o[q] = ((P['e0_%d' % q] - 1).clamp(min=0) * (beta * (a * L + b)).clamp(min=1.)).sqrt() / L
    return o, (float(a), float(b))
