"""Six false pictures that the admission test of the synthesis (ballot.py) never saw.   python -B impostors.py st:0 st:1 jav:0 jav:1

The proposal: "Admission before election works. 13 of the 14 impostors fail on all four." Those 14 are the lab's own, and the two lines of the test are the lab's two judges, chosen by the lab after it
had seen the same 14 on the same four rectangles. So the test was never shown a picture it did not know. Written before the first run of this file: at least two of these six pass on all four.

  top3     each block the mean of its sharpest plane and the two beside it. A hard selector with a small average: what the project refuses. Expected misfit 2/3 of the noise, the line is 1/2.
  hedge    0.6 of today's picture, 0.4 of the bare copy. Seams of the copy at 0.4 of their height.
  veil     today's picture on textured blocks; on every other block the plain mean of all planes, which is haze.
  worse    today's picture where it is right; plane+20 on every block that is wrong today.
  dull     every light over 1000 DN pressed to 0.5 of what is above: glints die.
  tint     (stands for all colour faults) cannot be scored at all: the test reads the mean of four green sites. Not run.
The test, the neighbours' ballot and the second witness are copied from ballot.py. Control: `rule` and `copy` must give ballot.py's figures."""
import pathlib
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts')
import numpy as np  # noqa: E402
import st as T  # noqa: E402
from st import S  # noqa: E402

src = pathlib.Path('C:/strehl-scratch/impl/wt/tb2-synthesis/experiments/agent-toolbox-2/synthesis/ballot.py').read_text(encoding='utf-8')
exec(src[src.index('def strict'):src.index('for t in sys.argv[2:]')])        # strict() and patches(), as they stand
OUT = pathlib.Path('G:/strehl-work/tb2-review-evidence/out')
U = S.U
for a in sys.argv[1:]:
    tag, r = a.split(':')
    r = int(r)
    Z = np.load('G:/strehl-work/tb2-lab/arms-%s%d.npz' % (tag, r))
    k, tex, use, cap, cb = Z['k'], Z['tex'], Z['tex'] & Z['inner'], Z['cap'], Z['cb']
    h, w = k.shape
    m_ = lambda v: v.reshape(h, 16, w, 16).mean((1, 3))  # noqa: E731
    big = lambda v: np.repeat(np.repeat(v, 16, 0), 16, 1)  # noqa: E731
    d = Z['g default']
    fr, last, _ = S.notes(tag)
    n = len(fr)
    top3 = np.zeros_like(d)
    lo, hi = np.clip(k - 1, 0, n - 3), None
    K = big(lo)
    grn = lambda j: S.green((F := S.frame(tag, r, j, last))[:12])[:h * 16, :w * 16]  # noqa: E731,F841
    for j in range(n):
        q = (K <= j) & (j <= K + 2)
        if q.any():
            top3[q] += grn(j)[q] / 3
    cp = np.sqrt(m_(cb.astype(np.float64) ** 2))
    band = lambda g: U.band(g)[:h * 16, :w * 16]  # noqa: E731
    err = lambda g: np.sqrt(m_((band(g).astype(np.float64) - cb) ** 2)) / np.maximum(cp, 1e-9)  # noqa: E731
    e0 = err(d)
    held = use & (e0 < .15)
    lt = lambda g: np.abs(np.log(np.maximum(m_(g), .5) / np.maximum(Z['capm'], .5)))  # noqa: E731
    wrong = use & ((e0 > .5) | (lt(d) > .1))
    A = {'default': d, 'rule': Z['g rule'], 'copy': Z['g copy'], 'top3': top3, 'hedge': .6 * d + .4 * Z['g copy'], 'veil': np.where(big(tex), d, Z['g mean']),
         'worse': np.where(big(use & ~held), Z['g plane+20'], d), 'dull': np.minimum(d, 1000 + .5 * (d - 1000))}
    A = {q: v.astype(np.float32) for q, v in A.items()}
    np.savez(OUT / ('impostors-%s%d.npz' % (tag, r)), **A)
    B = {q: band(v) for q, v in A.items()}
    V = dict(ssd=np.zeros((len(A), n, h, w), np.float32), ev=np.zeros((n, h, w), np.float32), lv=np.zeros((n, h, w), np.float32), nv=np.zeros((n, h, w), np.float32))
    for j in range(n):
        F = S.frame(tag, r, j, last)
        g = S.green(F[:12])[:h * 16, :w * 16]
        b = band(g)
        V['ev'][j], V['lv'][j], V['nv'][j] = m_(b * b), m_(g), m_(np.maximum(F[12][:h * 16, :w * 16], 0)) / 4
        for i, q in enumerate(A):
            V['ssd'][i, j] = m_((B[q] - b) ** 2)
    V['ea'], V['la'] = np.stack([m_(b * b) for b in B.values()]), np.stack([m_(v) for v in A.values()])
    at = np.arange(h)[:, None], np.arange(w)[None]
    noise = np.maximum(V['nv'][k, at[0], at[1]] * .45, 1e-6)
    far = np.abs(np.arange(n)[:, None, None] - k) > 3
    rms = {q: np.sqrt(m_((v.astype(np.float64) - cap) ** 2)) for q, v in A.items()}
    s0 = strict(V, 0, far)
    print('\n%s%d: %d textured blocks, %d right today, %d wrong today, %d without texture' % (tag, r, use.sum(), held.sum(), wrong.sum(), (~tex & Z['inner']).sum()))
    for i, q in enumerate(A):
        if i == 0:
            continue
        e = err(A[q])
        x, y = e[held].mean() / e0[held].mean(), np.median((V['ssd'][i][k, at[0], at[1]] / noise)[held])
        vote = patches(rms['default'] - rms[q], use) > 0
        s1 = strict(V, i, far)
        own = patches(s0 - s1, use) > 0
        bad = use & ((e > .5) | (lt(A[q]) > .1))
        print('   %-7s detail %5.2f, nearer %5.2f: %-7s | ballot adopts %3.0f %%, second witness %3.0f %% (its mean %.3f, today %.3f) | wrong blocks %4d | moved by over 10 DN and a tenth: textured %4d, bare %4d' % (
            q, x, y, 'STANDS' if x <= 1.1 and y >= .5 else 'refused', 100 * vote[use].mean(), 100 * own[use].mean(), s1[use].mean(), s0[use].mean(), bad.sum(),
            *(((np.abs(m_(A[q]) - m_(d)) > np.maximum(10, .1 * m_(d))) & o & Z['inner']).sum() for o in (tex, ~tex))), flush=True)
