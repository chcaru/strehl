"""Honest arms and impostors on two real stacks, and what every captured plane says about each of them. Heavy: runs under locked.py.

    python -B arms.py <tag>:<rect> ...        tags: st (Sternocera, pass A), jav (Cyphogastra, pass 1)

The fold is the replay written by the haze review (stageb.py, prep.py, rule.py) and its kept intermediate files; read only, imported from its worktree. An arm is the finished
green light of a rectangle, before the restoration. Written to G:/strehl-work/tb2-lab/: arms-<tag><r>.npz (every arm, plus the reference of the review) and votes-<tag><r>.npz (for
every arm, plane and block of 16 half-size px: the squared misfit of fine detail against that plane, its energy, its light).

Honest arms    default; rule (relative evidence); floor4 (the same with a contrast floor of 4 %); told (today's weights, but only planes within 2 of the captured sharp plane: no
               fold knows that depth, so this is the positive control).
Impostors      deep<k>: the rule, every plane given the evidence of the plane k places away. shift: evidence from 256 half-size px away. perm: evidence dealt to random planes.
               From the default's picture: blur (0.75 px), gain (light x 1.15), crisp (unsharp mask, amount 1), noisy (noise of one plane added). Not a fold at all: plane+20 (each
               block copied from the plane 20 behind the sharp one), copy (each block copied from its sharp plane: a bare arg-max merge), mean (all planes averaged).
"""
import pathlib
import sys

sys.dont_write_bytecode = True
W = pathlib.Path('C:/strehl-scratch/impl/wt')
sys.path.insert(0, str(W / 'qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts'))
import st as T  # noqa: E402
from st import S  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from scipy.ndimage import distance_transform_edt  # noqa: E402

U, Q = S.U, S.Q
OUT = pathlib.Path('G:/strehl-work/tb2-lab')
torch.set_num_threads(8)
cv2.setNumThreads(8)


def run(tag, r):
    P = T.load(tag, r) if tag == 'st' else U.load(r)
    J = T.Judge(tag, r)
    n = len(P['W2'])
    kb = J.k[tuple(distance_transform_edt(~J.tex, return_distances=False, return_indices=True))]
    fr, last, _ = S.notes(tag)
    CON, _ = T.contrast(P, tag, r)
    fin = lambda spec, X=P: S.green(S.finish(X, S.bands(X, spec)).numpy())  # noqa: E731
    A = {'default': fin(None), 'rule': fin({})}
    A['floor4'] = fin({}, {**P, **{'e0_%d' % q: P['e0_%d' % q] * (CON[q] / .04 - 1).clamp(0, 1) for q in range(2, 8)}})
    told = dict(P)
    for q in range(2, 7):
        h, w = P['W%d' % q].shape[1:]
        s = 16 >> q if q < 4 else 1
        m = np.repeat(np.repeat(kb, s, 0), s, 1) if q <= 4 else kb[::1 << (q - 4), ::1 << (q - 4)]
        m = np.pad(m, ((0, max(h - m.shape[0], 0)), (0, max(w - m.shape[1], 0))), 'edge')[:h, :w]
        k = torch.from_numpy(m.astype(np.int64))
        told['W%d' % q] = P['W%d' % q] * ((torch.arange(n).view(-1, 1, 1) - k).abs() <= 2) + 1e-30 * ((torch.arange(n).view(-1, 1, 1) - k).abs() <= 1)
    A['told'] = fin(None, told)
    for d in (5, 10, 20, 40, -20):
        A['deep%d' % d] = fin(dict(deep=d))
    A['shift'] = fin(dict(shift=(0, 256)))
    A['perm'] = fin(dict(perm=torch.from_numpy(np.random.default_rng(1).permutation(n))))
    print(tag, r, 'folds done', flush=True)
    d = A['default']
    A['blur'] = cv2.GaussianBlur(d, (0, 0), .75)
    A['gain'] = d * 1.15
    A['crisp'] = 2 * d - cv2.GaussianBlur(d, (0, 0), 1.5)
    H, Wd = J.bh * 16, J.bw * 16
    big = lambda v: np.repeat(np.repeat(v, 16, 0), 16, 1)  # noqa: E731
    A = {a: v[:H, :Wd].astype(np.float32) for a, v in A.items()}
    copy, off, mean, sig = (np.zeros((H, Wd), np.float32) for _ in range(4))
    K, K20 = big(J.k), big(np.where(J.k + 20 < n, J.k + 20, J.k - 20))
    near = np.full((2, J.bh, J.bw), np.nan, np.float32)
    for j in range(n):
        f = S.frame(tag, r, j, last)
        g = S.green(f[:12])[:H, :Wd]
        mean += g / n
        for m, o in ((K == j, copy), (K20 == j, off)):
            o[m] = g[m]
        sig[K == j] = np.sqrt(np.maximum(f[12][:H, :Wd], 0))[K == j] / 2          # green is the mean of four sites
        b, m = J.mean(g), np.abs(kb - j) <= 8
        near[0][m], near[1][m] = np.fmin(near[0], b)[m], np.fmax(near[1], b)[m]
    A.update({'plane+20': off, 'copy': copy, 'mean': mean, 'noisy': A['default'] + sig * np.random.default_rng(2).standard_normal(sig.shape).astype(np.float32)})
    np.savez(OUT / ('arms-%s%d.npz' % (tag, r)), k=J.k, kb=kb, tex=J.tex, inner=J.inner, capm=J.capm, p=J.p, cap=J.cap, cb=J.cb, sd=J.sd, near=near, bx=J.bx, by=J.by, sig=J.mean(sig ** 2),
             **{'g ' + a: v for a, v in A.items()})
    print(tag, r, 'arms written:', *A, flush=True)
    names = list(A)
    B = [U.band(A[a]) for a in names]
    ssd, ev, lv = np.zeros((len(names), n, J.bh, J.bw), np.float32), np.zeros((n, J.bh, J.bw), np.float32), np.zeros((n, J.bh, J.bw), np.float32)
    nv = np.zeros((n, J.bh, J.bw), np.float32)
    for j in range(n):
        f = S.frame(tag, r, j, last)
        g = S.green(f[:12])[:H, :Wd]
        b = U.band(g)
        ev[j], lv[j], nv[j] = J.mean(b * b), J.mean(g), J.mean(np.maximum(f[12][:H, :Wd], 0)) / 4
        for i in range(len(names)):
            ssd[i, j] = J.mean((B[i] - b) ** 2)
    np.savez(OUT / ('votes-%s%d.npz' % (tag, r)), names=names, ssd=ssd, ev=ev, lv=lv, nv=nv, ea=np.stack([J.mean(b * b) for b in B]), la=np.stack([J.mean(A[a]) for a in names]))
    print(tag, r, 'votes written', flush=True)


for a in sys.argv[1:]:
    t, i = a.split(':')
    run(t, int(i))
