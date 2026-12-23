"""Who may stand for election, and who counts the votes?   python -B ballot.py <folder of tb2-lab> st0 st1 jav0 jav1

The kernels note lets the places with a sharp plane vote on a rule, each patch of 128 places by its four neighbours. The lab note shows that a bare arg-max copy is closer to that plane than
any honest merge. So: does the copy win the election? What stops it? And does an election still help when it is scored by a witness that did not vote? Input: arms-*.npz and votes-*.npz of the lab
note's arms.py (read only): the finished green light of a rectangle under honest arms and impostors, and every plane's misfit to each of them, by block of 16 half-size px.

Written before the first run.
  1. Expected: with closeness to the sharp plane as the only ballot, `copy` is adopted at nearly every patch. If it is not, the conflict between the two notes is smaller than they say.
  2. ADMISSION, two lines, both read on skin that is already right (textured blocks with a detail error under 0.15 today), both relative to today's picture so that no number is fitted here:
     the detail error does not rise by over a tenth of itself, and the picture does not lie nearer to one noisy plane than half that plane's own noise (an honest average cannot).
     The idea stands if every impostor fails one of the two on every rectangle and both honest arms (rule, floor4) pass on every rectangle.
  3. A SECOND WITNESS scores: `strict`, the best explanation of a block by ONE plane at least four away from the sharp one. The election stands if, by that score, the elected picture is no worse than
     the better of 'nowhere' and 'everywhere' on each rectangle, within 0.005."""
import sys

import numpy as np

O = sys.argv[1].rstrip('/') + '/'
HONEST = ('rule', 'floor4')
LIARS = ('deep5', 'deep10', 'deep20', 'deep40', 'deep-20', 'shift', 'perm', 'blur', 'gain', 'crisp', 'plane+20', 'copy', 'mean', 'noisy')


def strict(V, i, far):
    n = np.maximum(V['nv'], 0) * .45  # the share of a plane's noise that the detail band keeps, as in the lab's alibi
    ssd = np.where(far, V['ssd'][i], 1e12)
    e = np.sqrt(np.maximum(ssd - n, 0) / np.maximum(np.maximum(V['ev'] - n, V['ea'][i][None]), 1e-3))
    f = np.abs(np.log(np.maximum(V['la'][i], .5) / np.maximum(V['lv'], .5))) / .2
    return np.minimum(np.maximum(e, f).min(0), 3)


def patches(v, use):
    """Sum over patches of 8 x 8 blocks, and back again as the vote of the four neighbours."""
    h, w = v.shape
    H, W = -(-h // 8), -(-w // 8)
    P = np.zeros((H + 2, W + 2))
    for y in range(H):
        for x in range(W):
            s = np.s_[8 * y:8 * y + 8, 8 * x:8 * x + 8]
            P[y + 1, x + 1] = (v[s] * use[s]).sum()
    N = P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]
    return np.repeat(np.repeat(N, 8, 0), 8, 1)[:h, :w]


for t in sys.argv[2:]:
    Z, V = np.load(O + 'arms-%s.npz' % t), np.load(O + 'votes-%s.npz' % t)
    V = {q: V[q] for q in V.files}
    names = [str(q) for q in V['names']]
    k, use, cap = Z['k'], Z['tex'] & Z['inner'], Z['cap']
    h, w = k.shape
    m_ = lambda v: v.reshape(h, 16, w, 16).mean((1, 3))  # noqa: E731
    at = np.arange(h)[:, None], np.arange(w)[None]
    cp = np.sqrt(m_(Z['cb'].astype(np.float64) ** 2))
    noise = np.maximum(V['nv'][k, at[0], at[1]] * .45, 1e-6)
    far = np.abs(np.arange(len(V['ev']))[:, None, None] - k) > 3
    E = {a: np.sqrt(V['ssd'][i][k, at[0], at[1]]) / np.maximum(cp, 1e-9) for i, a in enumerate(names)}
    L = {a: np.abs(np.log(np.maximum(V['la'][i], .5) / np.maximum(Z['capm'], .5))) for i, a in enumerate(names)}
    rms = {a: np.sqrt(m_((Z['g ' + a].astype(np.float64) - cap) ** 2)) for a in names}
    held = use & (E['default'] < .15)
    bad = lambda a: (E[a] > .5) | (L[a] > .1)  # noqa: E731
    S = {a: strict(V, names.index(a), far) for a in ('default',) + HONEST + LIARS}
    e0 = E['default'][held].mean()
    print('\n%s: %d textured blocks, %d wrong today, %d right today; detail error there %.3f' % (t, use.sum(), (bad('default') & use).sum(), held.sum(), e0))
    print('   %-9s %9s %7s %7s | %8s %7s | wrong blocks: %5s %7s | second witness, mean: %7s %7s %7s' % ('arm', 'detail', 'nearer', 'stands', 'adopted', 'adopt.', 'all', 'elected', 'nowhere', 'all', 'elected'))
    for a in HONEST + LIARS:
        d = E[a][held].mean() / e0
        q = np.median((V['ssd'][names.index(a)][k, at[0], at[1]] / noise)[held])
        stands = d <= 1.1 and q >= .5
        vote = patches(rms['default'] - rms[a], use) > 0            # the ballot of the kernels note: nearer to the sharp plane
        own = patches(S['default'] - S[a], use) > 0                 # the same with the second witness as the ballot
        mix = np.where(vote, bad(a), bad('default'))
        s = np.where(vote, S[a], S['default'])
        print('   %-9s %9.2f %7.2f %7s | %7.0f%% %6.0f%% | %19d %7d | %29.3f %7.3f %7.3f%s' % (a, d, q, 'yes' if stands else 'NO', 100 * vote[use].mean(), 100 * own[use].mean(), (bad(a) & use).sum(), (mix & use).sum(), S['default'][use].mean(), S[a][use].mean(), s[use].mean(), '   honest' if a in HONEST else ''))
print("\n'detail': detail error on the blocks that are right today, over today's. 'nearer': squared misfit to the sharp plane over that plane's own noise. 'adopted': share of textured blocks whose neighbours")
print("elect the arm by closeness to the sharp plane; the next column by the second witness. 'elected': the arm where it was adopted, today's picture elsewhere.")
